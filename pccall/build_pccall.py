# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Dalu "PC로 통화" 구성요소 빌드: DaluCall.cs -> DaluCall.exe, 희소 패키지 DaluCall.msix(서명), 공개 인증서 DaluPcCall.cer 를 pccall/build 에 만든다.

필요한 것은 모두 윈도우·윈도우 SDK 에 이미 있는 도구다(.NET Framework 의 csc.exe, Windows.winmd, makeappx.exe, signtool.exe). 따로 내려받는 것은 없다.
서명 키: C:\\Coding\\Dalu\\_keys\\DaluPcCall.pfx (비밀번호는 같은 폴더의 .password.txt). 개인 키는 저장소 밖에만 둔다. 설치 파일에는 공개 인증서(.cer)만 넣는다.
사용: python pccall/build_pccall.py
"""
import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "build")
KEYS = os.environ.get("DALU_KEYS", r"C:\Coding\Dalu\_keys")
FW = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319"


def find_sdk():
    kit = r"C:\Program Files (x86)\Windows Kits\10"
    winmds = sorted(glob.glob(os.path.join(kit, "UnionMetadata", "10.0.*", "Windows.winmd")))
    tools = sorted(glob.glob(os.path.join(kit, "bin", "10.0.*", "x64", "makeappx.exe")))
    if not winmds or not tools:
        sys.exit("Windows SDK(UnionMetadata/makeappx)를 찾지 못했습니다.")
    return winmds[-1], os.path.dirname(tools[-1])


def run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    out = (r.stdout or b"").decode("cp949", "replace") + (r.stderr or b"").decode("cp949", "replace")
    if r.returncode != 0:
        sys.exit("실패: " + " ".join(cmd[:2]) + "\n" + out[-1500:])
    return out


def main():
    winmd, tools = find_sdk()
    os.makedirs(OUT, exist_ok=True)
    exe = os.path.join(OUT, "DaluCall.exe")
    refs = [winmd] + [os.path.join(FW, n) for n in ("System.Runtime.WindowsRuntime.dll", "System.Runtime.dll", "mscorlib.dll", "System.dll", "System.Core.dll",
                                                     "System.Web.Extensions.dll", "System.Runtime.InteropServices.WindowsRuntime.dll")]
    cmd = [os.path.join(FW, "csc.exe"), "-nologo", "-target:winexe", "-platform:x64", "-optimize+", "-out:" + exe, "-win32manifest:" + os.path.join(HERE, "app.manifest")]
    cmd += ["-r:" + r for r in refs] + [os.path.join(HERE, "DaluCall.cs")]
    run(cmd)
    print("exe:", exe, os.path.getsize(exe), "bytes")

    pkg = os.path.join(HERE, "pkg")
    logo = os.path.join(pkg, "logo.png")
    if not os.path.exists(logo):
        from PIL import Image
        Image.new("RGBA", (150, 150), (20, 22, 34, 255)).save(logo)
    msix = os.path.join(OUT, "DaluCall.msix")
    if os.path.exists(msix):
        os.remove(msix)
    run([os.path.join(tools, "makeappx.exe"), "pack", "/d", pkg, "/p", msix, "/nv"])

    pfx = os.path.join(KEYS, "DaluPcCall.pfx")
    pw = open(pfx + ".password.txt", encoding="ascii").read().strip()
    run([os.path.join(tools, "signtool.exe"), "sign", "/fd", "SHA256", "/f", pfx, "/p", pw, msix])
    shutil.copyfile(os.path.join(KEYS, "DaluPcCall.cer"), os.path.join(OUT, "DaluPcCall.cer"))
    print("msix:", msix, os.path.getsize(msix), "bytes")
    print("cer:", os.path.join(OUT, "DaluPcCall.cer"))


if __name__ == "__main__":
    main()
