import json, re, time, urllib.request, websocket
from pathlib import Path
from datetime import datetime, timezone

HOST, PORT = "127.0.0.1", 9222
ASSET, ACTIVE_ID = "EURUSD-OTC", 76
OUT = Path("capturas")
SENSITIVE = {"ssid","token","access_token","refresh_token","password","authorization",
             "cookie","set-cookie","session","session_id","auth","api_key","secret"}
PATTERN = re.compile(r"(?i)(ssid|access_token|refresh_token|authorization|password|cookie)([\"'=:\s]+)([^&,\s\"}]+)")
BEARER = re.compile(r"(?i)Bearer\s+[A-Za-z0-9._~+/=-]+")

def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

def clean(v):
    if isinstance(v, dict):
        return {k: ("[REDACTED]" if str(k).lower().replace("-","_") in SENSITIVE
                    else clean(x)) for k,x in v.items()}
    if isinstance(v, list): return [clean(x) for x in v]
    if isinstance(v, str):
        return BEARER.sub("Bearer [REDACTED]", PATTERN.sub(r"\1\2[REDACTED]", v))
    return v

def decode(payload):
    try:
        obj = clean(json.loads(payload))
        return obj, json.dumps(obj, ensure_ascii=False, separators=(",",":"))
    except Exception:
        return None, BEARER.sub("Bearer [REDACTED]", PATTERN.sub(r"\1\2[REDACTED]", payload))

def name_of(obj):
    if isinstance(obj, dict):
        for k in ("name","event","type","method"):
            if isinstance(obj.get(k), str): return obj[k]
        if isinstance(obj.get("msg"), dict):
            for k in ("name","event","type"):
                if isinstance(obj["msg"].get(k), str): return obj["msg"][k]
    return None

def relevant(obj, name):
    s = json.dumps(obj, ensure_ascii=False).lower() if obj is not None else ""
    if ASSET.lower() in s: return True
    if re.search(r'"(active_id|activeid|asset_id|instrument_id)"\s*:\s*"?76"?', s): return True
    return bool(name and re.search(r"tick|price|quote|candle|timesync", name, re.I))

class Capturer:
    def __init__(self):
        self.ws = None
        self.seq = 0
        self.sessions = {}
        self.urls = {}
        self.file = None
        self.count = 0
        self.last_refresh = 0

    def log(self, item):
        if self.file:
            self.file.write(json.dumps(item, ensure_ascii=False) + "\n")
            self.file.flush()
            self.count += 1

    def cmd(self, method, params=None, session=None, timeout=8):
        self.seq += 1
        ident = self.seq
        msg = {"id":ident, "method":method, "params":params or {}}
        if session: msg["sessionId"] = session
        self.ws.send(json.dumps(msg))
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            data = json.loads(self.ws.recv())
            if data.get("id") == ident:
                if "error" in data: raise RuntimeError(str(data["error"]))
                return data.get("result", {})
            if "method" in data: self.event(data)
        raise TimeoutError(method)

    def attach_pages(self):
        for t in self.cmd("Target.getTargets").get("targetInfos", []):
            tid = t.get("targetId")
            if t.get("type") != "page" or not tid or tid in self.sessions: continue
            try:
                sid = self.cmd("Target.attachToTarget", {"targetId":tid,"flatten":True}).get("sessionId")
                if sid:
                    self.sessions[tid] = sid
                    self.cmd("Network.enable", {}, sid)
                    self.log({"event":"page_attached","utc":utc(),"url":t.get("url",""),
                              "title":t.get("title","")})
            except Exception as e:
                self.log({"event":"attach_error","utc":utc(),"error":str(e)})

    def event(self, d):
        method, p, sid = d.get("method"), d.get("params",{}), d.get("sessionId","")
        if method == "Target.attachedToTarget":
            info, child = p.get("targetInfo",{}), p.get("sessionId")
            if info.get("type") == "page" and child:
                self.sessions[info.get("targetId","")] = child
                try: self.cmd("Network.enable", {}, child)
                except Exception as e: self.log({"event":"network_enable_error","utc":utc(),"error":str(e)})
                self.log({"event":"page_attached","utc":utc(),"url":info.get("url","")})
            return
        if method == "Network.webSocketCreated":
            url, rid = p.get("url",""), p.get("requestId","")
            if "iqoption" in url.lower():
                self.urls[(sid,rid)] = url
                self.log({"event":"websocket_created","utc":utc(),"url":url})
            return
        if method not in ("Network.webSocketFrameReceived","Network.webSocketFrameSent"): return
        rid = p.get("requestId","")
        url = self.urls.get((sid,rid),"")
        if "iqoption" not in url.lower(): return
        response = p.get("response",{})
        payload = response.get("payloadData","")
        obj, safe = decode(payload)
        name = name_of(obj)
        direction = "received" if method.endswith("Received") else "sent"
        if relevant(obj,name):
            self.log({"event":"websocket_frame","utc":utc(),"monotonic_ns":time.monotonic_ns(),
                      "direction":direction,"url":url,"request_id":rid,"opcode":response.get("opcode"),
                      "payload_length":len(payload),"message_name":name,"asset_match":
                      bool(obj is not None and (ASSET.lower() in json.dumps(obj).lower() or
                      re.search(r'"(active_id|activeid|asset_id|instrument_id)"\s*:\s*"?76"?',
                                json.dumps(obj).lower()))),
                      "payload":obj if obj is not None else safe})
        else:
            self.log({"event":"websocket_message_summary","utc":utc(),"direction":direction,
                      "url":url,"message_name":name,"payload_length":len(payload)})

    def run(self):
        with urllib.request.urlopen(f"http://{HOST}:{PORT}/json/version", timeout=5) as r:
            version = json.load(r)
        self.ws = websocket.create_connection(version["webSocketDebuggerUrl"], timeout=2,
                                               origin="http://localhost", enable_multithread=True)
        self.cmd("Target.setDiscoverTargets", {"discover":True})
        self.cmd("Target.setAutoAttach", {"autoAttach":True,"waitForDebuggerOnStart":False,"flatten":True})
        self.attach_pages()
        OUT.mkdir(exist_ok=True)
        path = OUT / f"eurusd_otc_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl"
        self.file = path.open("w",encoding="utf-8",buffering=1)
        self.log({"event":"capture_started","utc":utc(),"asset":ASSET,"active_id_reference":ACTIVE_ID,
                  "chrome_version":version.get("Browser"),
                  "note":"Payloads de precio/tick/vela/timeSync y mensajes que identifican active_id=76; otros mensajes solo resumen."})
        print(f"Capturando {ASSET}. Mantén el gráfico abierto. Ctrl+C para terminar.")
        try:
            while True:
                if time.monotonic()-self.last_refresh > 5:
                    self.last_refresh = time.monotonic()
                    self.attach_pages()
                try:
                    d = json.loads(self.ws.recv())
                    if "method" in d: self.event(d)
                except websocket.WebSocketTimeoutException: pass
        except KeyboardInterrupt: pass
        finally:
            self.log({"event":"capture_stopped","utc":utc(),"records_before_stop":self.count})
            self.file.close()
            self.ws.close()
            print(f"\nGuardado: {path}\nRegistros: {self.count}")

if __name__ == "__main__":
    try: Capturer().run()
    except urllib.error.URLError:
        print("Chrome no esta disponible. Ejecuta primero 1_ABRIR_CHROME.bat.")
        raise SystemExit(2)
    except Exception as e:
        print(f"ERROR {type(e).__name__}: {e}")
        raise SystemExit(1)
