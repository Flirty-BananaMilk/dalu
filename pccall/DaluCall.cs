// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
// Dalu "PC로 통화" 도우미: 폰의 블루투스 핸즈프리를 윈도우에 등록·연결하고, 통화를 받기·걸기·끊기·음소거·소리 전환으로 제어한다.
// 통화 '소리'는 이 프로그램이 다루지 않는다: 윈도우가 PC 스피커·마이크와 직접 이어 준다(우리는 지시만 한다). 통화 내용은 보지도 저장하지도 않는다.
//
// 이 exe 는 희소(sparse) 패키지 신원(Dalu.PcCall)으로 실행돼야 윈도우가 통화 API 를 열어 준다(DaluCall.msix 를 등록해 둔 상태에서 exe 를 직접 실행하면 exe 안의 선언으로 신원이 붙는다).
// 통신: 표준입력으로 명령(JSON 한 줄), 표준출력으로 이벤트(JSON 한 줄). 입력이 닫히면(Dalu 가 끝나면) 스스로 종료한다.
//   명령: {"cmd":"devices"} {"cmd":"start","id":"(선택)"} {"cmd":"answer"} {"cmd":"reject"} {"cmd":"end"} {"cmd":"dtmf","key":"5"} {"cmd":"mute","on":true} {"cmd":"route","to":"local|remote"}
//         {"cmd":"dial","number":"010..."} {"cmd":"unregister"} {"cmd":"quit"}    (모든 명령에 "rid" 를 붙이면 ack 에 그대로 돌려 준다)
//   이벤트: hello, ack, devices, state, call, call_end, error
// C# 5 문법만 쓴다(윈도우에 기본 포함된 csc 로 컴파일).
using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using Windows.ApplicationModel.Calls;
using Windows.Devices.Enumeration;

static class DaluCall {
  const int Version = 1;
  static readonly object outLock = new object();
  static readonly JavaScriptSerializer js = new JavaScriptSerializer();

  [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern int GetCurrentPackageFullName(ref int len, StringBuilder name);

  static void Emit(Dictionary<string, object> d) {
    string s = js.Serialize(d);
    lock (outLock) { Console.Out.WriteLine(s); Console.Out.Flush(); }
  }
  static Dictionary<string, object> Ev(string ev) { var d = new Dictionary<string, object>(); d["ev"] = ev; return d; }
  static void Err(string code, string detail) { var d = Ev("error"); d["code"] = code; d["detail"] = detail ?? ""; Emit(d); }
  static T W<T>(Windows.Foundation.IAsyncOperation<T> op) { return System.WindowsRuntimeSystemExtensions.AsTask(op).GetAwaiter().GetResult(); }

  // ---- 상태 ----
  static readonly object st = new object();
  static PhoneLineTransportDevice dev;
  static string devId = "", devName = "";
  static PhoneLineWatcher watcher;
  static readonly Dictionary<Guid, PhoneLine> lines = new Dictionary<Guid, PhoneLine>();
  static readonly Dictionary<string, string> callSig = new Dictionary<string, string>();   // 통화 id -> 마지막으로 알린 상태
  static readonly Dictionary<string, PhoneCall> calls = new Dictionary<string, PhoneCall>();
  static bool started = false, registered = false, connected = false;
  static string lastStateSig = "";
  static DateTime lastConnectTry = DateTime.MinValue;
  static bool routable = false;                       // 소리를 PC 로 돌릴 수 있었던 적이 있다
  static DateTime lostSince = DateTime.MinValue;      // 그 뒤 상태를 알 수 없게 된 때
  static volatile bool quit = false;

  static string Identity() {
    int len = 0; int rc = GetCurrentPackageFullName(ref len, null);
    if (rc == 15700) return "";       // APPMODEL_ERROR_NO_PACKAGE
    len = 512; var sb = new StringBuilder(len); GetCurrentPackageFullName(ref len, sb); return sb.ToString();
  }

  static List<DeviceInformation> Transports() {
    string sel = PhoneLineTransportDevice.GetDeviceSelector(PhoneLineTransport.Bluetooth);
    return W(DeviceInformation.FindAllAsync(sel)).ToList();
  }

  static string Routing() { try { return dev == null ? "" : dev.AudioRoutingStatus.ToString(); } catch (Exception) { return ""; } }

  static void EmitState(bool force) {
    string r = Routing();
    string sig = started + "|" + registered + "|" + connected + "|" + r + "|" + devId;
    if (!force && sig == lastStateSig) return;
    lastStateSig = sig;
    var d = Ev("state");
    d["started"] = started; d["registered"] = registered; d["connected"] = connected; d["routing"] = r; d["device"] = devName;
    Emit(d);
  }

  // ---- 명령 ----
  static string Start(string wantedId) {
    var list = Transports();
    if (list.Count == 0) return "no_device";
    DeviceInformation pick = null;
    if (!string.IsNullOrEmpty(wantedId)) pick = list.FirstOrDefault(x => x.Id == wantedId);
    if (pick == null) pick = list[0];
    lock (st) { devId = pick.Id; devName = pick.Name; dev = PhoneLineTransportDevice.FromId(pick.Id); }
    var acc = W(dev.RequestAccessAsync());
    if (acc != DeviceAccessStatus.Allowed) { Err("denied", acc.ToString()); return "denied"; }
    try { if (!dev.IsRegistered()) dev.RegisterApp(); } catch (Exception e) { Err("register_failed", e.GetType().Name + " 0x" + e.HResult.ToString("X8")); return "register_failed"; }
    registered = dev.IsRegistered();
    if (!registered) { Err("register_failed", "IsRegistered=false"); EmitState(true); return "register_failed"; }
    started = true;
    TryConnect(true);
    StartWatcher();
    EmitState(true);
    return connected ? "" : "connect_failed";
  }

  static void TryConnect(bool force) {
    if (dev == null || !registered) return;
    if (!force && (DateTime.Now - lastConnectTry).TotalSeconds < 8) return;
    lastConnectTry = DateTime.Now;
    try { connected = W(dev.ConnectAsync()); } catch (Exception e) { connected = false; Err("connect_exception", e.GetType().Name + " 0x" + e.HResult.ToString("X8")); }
  }

  static void StartWatcher() {
    if (watcher != null) return;
    var store = W(PhoneCallManager.RequestStoreAsync());
    watcher = store.RequestLineWatcher();
    watcher.LineAdded += (s, e) => AddLine(e.LineId);
    watcher.LineRemoved += (s, e) => { lock (lines) { lines.Remove(e.LineId); } };
    watcher.Start();
  }

  static void AddLine(Guid id) {
    lock (lines) { if (lines.ContainsKey(id)) return; }
    try {
      var line = W(PhoneLine.FromIdAsync(id));
      if (line == null) return;
      lock (lines) { lines[id] = line; }
    } catch (Exception e) { Err("line_failed", e.GetType().Name); }
  }

  static List<PhoneCall> ActiveCalls() {
    var res = new List<PhoneCall>();
    List<PhoneLine> snap; lock (lines) { snap = lines.Values.ToList(); }
    foreach (var l in snap) {
      try { foreach (var c in W(l.GetAllActivePhoneCallsAsync()).AllActivePhoneCalls) res.Add(c); } catch (Exception) { }
    }
    return res;
  }

  // 통화 상태를 훑어 달라진 것만 알린다. 번호·이름은 읽지 않는다(Dalu 는 그것을 폰 앱에서 받는다).
  static void PollCalls() {
    var now = new Dictionary<string, PhoneCall>();
    foreach (var c in ActiveCalls()) now[c.CallId.ToString()] = c;
    lock (st) {
      foreach (var kv in now) {
        string sig = kv.Value.Status + "|" + kv.Value.AudioDevice + "|" + kv.Value.IsMuted;
        string old; if (!callSig.TryGetValue(kv.Key, out old) || old != sig) {
          callSig[kv.Key] = sig;
          var d = Ev("call"); d["id"] = kv.Key; d["status"] = kv.Value.Status.ToString(); d["audio"] = kv.Value.AudioDevice.ToString(); d["muted"] = kv.Value.IsMuted; Emit(d);
        }
      }
      foreach (var key in callSig.Keys.ToList()) {
        if (!now.ContainsKey(key)) { callSig.Remove(key); var d = Ev("call_end"); d["id"] = key; Emit(d); }
      }
      calls.Clear(); foreach (var kv in now) calls[kv.Key] = kv.Value;
    }
  }

  static PhoneCall Pick(params PhoneCallStatus[] want) {
    lock (st) {
      foreach (var w in want) foreach (var c in calls.Values) if (c.Status == w) return c;
    }
    return null;
  }

  static string CleanNumber(string n) {
    if (n == null) return null;
    var sb = new StringBuilder(); int digits = 0;
    foreach (char ch in n.Trim()) { if (ch >= '0' && ch <= '9') { sb.Append(ch); digits++; } else if (ch == '+' && sb.Length == 0) sb.Append(ch); else if (ch == ' ' || ch == '-' || ch == '(' || ch == ')') continue; else return null; }
    return (digits >= 3 && digits <= 20) ? sb.ToString() : null;
  }

  // 명령 하나를 처리하고 오류 문자열("" 이면 성공)을 돌려준다
  static string Handle(Dictionary<string, object> m) {
    string cmd = m.ContainsKey("cmd") ? Convert.ToString(m["cmd"]) : "";
    switch (cmd) {
      case "devices": {
        var d = Ev("devices"); var items = new List<object>();
        foreach (var x in Transports()) {
          var it = new Dictionary<string, object>(); it["id"] = x.Id; it["name"] = x.Name;
          try { var t = PhoneLineTransportDevice.FromId(x.Id); it["registered"] = t.IsRegistered(); it["routing"] = t.AudioRoutingStatus.ToString(); } catch (Exception) { }
          items.Add(it);
        }
        d["items"] = items; Emit(d); return "";
      }
      case "start": return Start(m.ContainsKey("id") ? Convert.ToString(m["id"]) : null);
      case "answer": { var c = Pick(PhoneCallStatus.Incoming); if (c == null) return "no_call"; c.AcceptIncoming(); return ""; }
      case "reject": { var c = Pick(PhoneCallStatus.Incoming); if (c == null) return "no_call"; c.RejectIncoming(); return ""; }
      case "end": { var c = Pick(PhoneCallStatus.Talking, PhoneCallStatus.Dialing, PhoneCallStatus.Held, PhoneCallStatus.Incoming); if (c == null) return "no_call"; if (c.Status == PhoneCallStatus.Incoming) c.RejectIncoming(); else c.End(); return ""; }
      case "mute": {
        var c = Pick(PhoneCallStatus.Talking, PhoneCallStatus.Held); if (c == null) return "no_call";
        bool on = m.ContainsKey("on") && Convert.ToBoolean(m["on"]);
        if (on) c.Mute(); else c.Unmute(); return "";
      }
      case "dtmf": {          // 통화 중 키패드(ARS 번호 입력): 0-9 * #
        var c = Pick(PhoneCallStatus.Talking); if (c == null) return "no_call";
        string k = m.ContainsKey("key") ? Convert.ToString(m["key"]) : ""; DtmfKey key;
        if (k.Length == 1 && k[0] >= '0' && k[0] <= '9') key = (DtmfKey)(k[0] - '0'); else if (k == "*") key = DtmfKey.Star; else if (k == "#") key = DtmfKey.Pound; else return "bad_arg";
        var r = c.SendDtmfKey(key, DtmfToneAudioPlayback.Play); return r == PhoneCallOperationStatus.Succeeded ? "" : ("op_" + r);
      }
      case "route": {
        var c = Pick(PhoneCallStatus.Talking, PhoneCallStatus.Dialing, PhoneCallStatus.Held); if (c == null) return "no_call";
        string to = m.ContainsKey("to") ? Convert.ToString(m["to"]) : "";
        if (to == "local") c.ChangeAudioDevice(PhoneCallAudioDevice.LocalDevice); else if (to == "remote") c.ChangeAudioDevice(PhoneCallAudioDevice.RemoteDevice); else return "bad_arg";
        return "";
      }
      case "dial": {
        string n = CleanNumber(m.ContainsKey("number") ? Convert.ToString(m["number"]) : null); if (n == null) return "number";
        PhoneLine line = null; lock (lines) { line = lines.Values.FirstOrDefault(); }
        if (line == null) return "no_line";
        var r = W(line.DialWithResultAsync(n, ""));
        return r.DialCallStatus == PhoneCallOperationStatus.Succeeded ? "" : ("dial_" + r.DialCallStatus);
      }
      case "unregister": {
        if (dev == null) { var l = Transports(); if (l.Count == 0) return "no_device"; dev = PhoneLineTransportDevice.FromId(l[0].Id); }
        dev.UnregisterApp(); registered = dev.IsRegistered(); started = false; connected = false; routable = false; EmitState(true); return "";
      }
      case "quit": quit = true; return "";
      default: return "unknown_cmd";
    }
  }

  static void Monitor() {
    while (!quit) {
      try {
        if (started) {
          PollCalls();
          if (!connected || Routing() == "CannotRouteToLocalDevice") { if (Routing() != "CanRouteToLocalDevice") TryConnect(false); }
          string route = Routing();
          if (route == "CanRouteToLocalDevice") { connected = true; routable = true; lostSince = DateTime.MinValue; }
          else if (routable && route != "CannotRouteToLocalDevice") {          // 블루투스가 끊기면 'Unknown' 이 될 수 있는데 connected 가 남아 다시 잇지 않았다
            if (lostSince == DateTime.MinValue) lostSince = DateTime.Now;
            else if (calls.Count == 0 && (DateTime.Now - lostSince).TotalSeconds > 20 && (DateTime.Now - lastConnectTry).TotalSeconds > 30) TryConnect(false);
          }
          EmitState(false);
        }
      } catch (Exception e) { Err("monitor", e.GetType().Name); }
      Thread.Sleep(500);
    }
  }

  static string SafeReadLine() {
    try { return Console.In.ReadLine(); } catch (Exception) { return null; }          // 입력이 없거나 끊기면 끝낸다
  }

  static void Main(string[] args) {
    // 창 없는 프로그램이다. Dalu 가 파이프로 이어서 띄운 경우에만 일한다: 윈도우가 통화 활성화로 직접 띄운 경우(연결된 입력이 없다)는 아무 일도 하지 않고 바로 끝난다.
    bool piped = false;
    try { piped = Console.IsInputRedirected; } catch (Exception) { }
    if (!piped) return;
    try { Console.OutputEncoding = new UTF8Encoding(false); Console.InputEncoding = new UTF8Encoding(false); } catch (Exception) { }
    var h = Ev("hello"); h["version"] = Version; h["identity"] = Identity(); Emit(h);
    var th = new Thread(Monitor); th.IsBackground = true; th.Start();
    string line = null;
    while (!quit && (line = SafeReadLine()) != null) {
      line = line.Trim(); if (line.Length == 0) continue;
      Dictionary<string, object> m = null;
      try { m = js.DeserializeObject(line) as Dictionary<string, object>; } catch (Exception) { }
      if (m == null) { Err("bad_json", ""); continue; }
      string err;
      try { err = Handle(m); } catch (Exception e) { err = "exception:" + e.GetType().Name + ":0x" + e.HResult.ToString("X8"); }
      var a = Ev("ack"); a["cmd"] = m.ContainsKey("cmd") ? m["cmd"] : ""; a["ok"] = (err == ""); a["error"] = err;
      if (m.ContainsKey("rid")) a["rid"] = m["rid"];
      Emit(a);
    }
    quit = true;
  }
}
