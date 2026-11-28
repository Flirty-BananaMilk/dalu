# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""블루투스(RFCOMM)로 폰이 가까이 있는지 확인하는 연결의 PC 쪽.

PC 가 'Dalu Link' 서비스(고유 UUID)를 블루투스로 광고하고, 윈도우와 이미 페어링된 폰이 접속해 오면 그 바이트 통로를
이 PC 의 TLS 서버(127.0.0.1)에 그대로 이어 준다(중계 서버 방식과 같다: TLS 는 폰과 서버 사이에서 끝나므로 블루투스 구간 위에서도
인증서 지문 확인과 기기 비밀이 똑같이 쓰인다). 다만 서버는 블루투스로 온 연결을 '폰이 가까이 있다'는 신호로만 쓴다: 알림·클립보드·파일은 블루투스로 주고받지 않는다(linkserver.py 의 presence).
- 보호 수준: '인증을 거친 페어링 기기만'(BLUETOOTH_ENCRYPTION_WITH_AUTHENTICATION). 페어링되지 않은 기기는 닿지 못한다.
- 광고는 Dalu 가 켜져 있는 동안만 있고(프로세스가 끝나면 사라진다) 윈도우 설정은 바꾸지 않는다.
"""
import asyncio

BT_UUID = "7b1d3a44-5e0b-4c8e-9a2f-6d1f0c4a2b01"          # 폰 앱(BtBridge.SERVICE)과 같아야 한다
MAX_PIPES = 2                                              # 동시에 이어지는 폰 수
CHUNK = 16384


def format_address(n):
    """블루투스 주소 정수 -> 'AA:BB:CC:DD:EE:FF'. 이상한 값이면 ''."""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return ""
    if n <= 0 or n >= 1 << 48:
        return ""
    h = "%012X" % n
    return ":".join(h[i:i + 2] for i in range(0, 12, 2))


class BtListener:
    """RFCOMM 서비스를 열고, 접속해 오는 폰을 TLS 서버로 이어 준다. 모든 메서드는 서버의 asyncio 루프에서 부른다."""

    def __init__(self, loop, tls_port, log=None):
        self._loop = loop
        self._tls_port = tls_port                  # 호출하면 TLS 서버 포트(int)를 돌려주는 함수
        self._log = log or (lambda m: None)
        self.state = "off"                         # off | on | unavailable | error
        self.address = ""
        self._prov = None
        self._listener = None
        self._pipes = 0
        self._tasks = set()

    async def start(self):
        if self.state == "on":
            return True
        try:
            from winrt.windows.devices.bluetooth import BluetoothAdapter
            from winrt.windows.devices.bluetooth.rfcomm import RfcommServiceId, RfcommServiceProvider
            from winrt.windows.networking.sockets import SocketProtectionLevel, StreamSocketListener
            import uuid
        except Exception as e:
            self.state = "unavailable"
            self._log(f"bt: unavailable (winrt: {type(e).__name__})")
            return False
        try:
            ad = await BluetoothAdapter.get_default_async()
            if ad is None:
                self.state = "unavailable"
                self._log("bt: no Bluetooth adapter")
                return False
            self.address = format_address(ad.bluetooth_address)
            sid = RfcommServiceId.from_uuid(uuid.UUID(BT_UUID))
            prov = await RfcommServiceProvider.create_async(sid)
            lst = StreamSocketListener()
            lst.add_connection_received(self._on_connection)
            await lst.bind_service_name_with_protection_level_async(sid.as_string(), SocketProtectionLevel.BLUETOOTH_ENCRYPTION_WITH_AUTHENTICATION)
            prov.start_advertising(lst)
            self._prov, self._listener = prov, lst
            self.state = "on"
            self._log("bt: listening for paired phones")
            return True
        except Exception as e:
            self.state = "error"
            self._log(f"bt: could not start ({type(e).__name__})")
            self.stop()
            self.state = "error"
            return False

    def stop(self):
        prov, lst = self._prov, self._listener
        self._prov = self._listener = None
        for t in list(self._tasks):
            t.cancel()
        try:
            if prov is not None:
                prov.stop_advertising()
        except Exception:
            pass
        try:
            if lst is not None:
                lst.close()
        except Exception:
            pass
        if self.state == "on":
            self.state = "off"

    # WinRT 의 다른 스레드에서 불린다
    def _on_connection(self, sender, args):
        try:
            sock = args.socket
            asyncio.run_coroutine_threadsafe(self._pipe(sock), self._loop)
        except Exception:
            pass

    async def _pipe(self, sock):
        """폰 한 대 분: 블루투스 통로와 이 PC 의 TLS 서버(127.0.0.1)를 바이트 그대로 이어 준다."""
        if self._pipes >= MAX_PIPES:
            try:
                sock.close()
            except Exception:
                pass
            return
        from winrt.windows.storage.streams import DataReader, DataWriter, InputStreamOptions
        self._pipes += 1
        task = asyncio.current_task()
        self._tasks.add(task)
        writer = None
        try:
            reader, writer = await asyncio.open_connection("127.0.0.1", int(self._tls_port()))
            rd = DataReader(sock.input_stream)
            rd.input_stream_options = InputStreamOptions.PARTIAL
            wr = DataWriter(sock.output_stream)

            async def up():                       # 블루투스 -> TLS 서버
                while True:
                    n = await rd.load_async(CHUNK)
                    if not n:
                        return
                    data = bytearray(n)
                    rd.read_bytes(data)
                    writer.write(bytes(data))
                    await writer.drain()

            async def down():                     # TLS 서버 -> 블루투스
                while True:
                    data = await reader.read(CHUNK)
                    if not data:
                        return
                    wr.write_bytes(data)
                    await wr.store_async()

            tasks = [asyncio.ensure_future(up()), asyncio.ensure_future(down())]
            try:
                await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            finally:
                for t in tasks:
                    t.cancel()
        except asyncio.CancelledError:
            raise
        except Exception as e:
            self._log(f"bt: pipe ended ({type(e).__name__})")
        finally:
            self._pipes -= 1
            self._tasks.discard(task)
            try:
                sock.close()
            except Exception:
                pass
            if writer is not None:
                try:
                    writer.close()
                except Exception:
                    pass
