"""WhatsApp Cloud API webhook. Env: WA_VERIFY_TOKEN, WA_ACCESS_TOKEN, WA_PHONE_NUMBER_ID, WA_APP_SECRET (optional, verifies signature),
LLM_API_KEY (optional). DRY_RUN=1 prints replies instead of sending. Run: python3 server.py (port PORT, default 8080)"""
import hashlib, hmac, json, os, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import bot
G = "https://graph.facebook.com/v21.0/"

def to_payload(to, m):
    p = {"messaging_product": "whatsapp", "to": to}
    if m["type"] == "text":
        p.update(type="text", text={"body": m["text"]})
    else:
        p.update(type="interactive", interactive={"type": "list", "body": {"text": m["body"]}, "action": {"button": m["button"][:20],
            "sections": [{"title": "Ringa", "rows": [{"id": r[0], "title": r[1][:24], "description": r[2][:72]} for r in m["rows"]]}]}})
    return p

def send(to, m):
    p = to_payload(to, m)
    if os.environ.get("DRY_RUN") == "1" or not os.environ.get("WA_ACCESS_TOKEN"):
        print("[DRY_RUN send]", json.dumps(p, ensure_ascii=False)); return
    req = urllib.request.Request(G + os.environ["WA_PHONE_NUMBER_ID"] + "/messages", json.dumps(p).encode(),
        {"Authorization": "Bearer " + os.environ["WA_ACCESS_TOKEN"], "Content-Type": "application/json"})
    try: urllib.request.urlopen(req, timeout=15)
    except Exception as e: print("send error", e, getattr(e, "read", lambda: b"")())

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        path = urlparse(self.path).path
        if q.get("hub.mode") == ["subscribe"] and q.get("hub.verify_token", [""])[0] == os.environ.get("WA_VERIFY_TOKEN", "-"):
            self.send_response(200); self.end_headers(); self.wfile.write(q["hub.challenge"][0].encode())
        elif path in ("/", "/health"):
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
        else:
            self.send_response(403); self.end_headers()
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        sec = os.environ.get("WA_APP_SECRET")
        if sec:
            sig = self.headers.get("X-Hub-Signature-256", "")
            if not hmac.compare_digest(sig, "sha256=" + hmac.new(sec.encode(), raw, hashlib.sha256).hexdigest()):
                self.send_response(401); self.end_headers(); return
        self.send_response(200); self.end_headers()
        try:
            for e in json.loads(raw).get("entry", []):
                for c in e.get("changes", []):
                    for m in c["value"].get("messages", []):
                        inp = {}
                        if m["type"] == "text": inp["text"] = m["text"]["body"]
                        elif m["type"] == "interactive":
                            r = m["interactive"].get("list_reply") or m["interactive"].get("button_reply")
                            inp = {"reply_id": r["id"], "text": ""}
                        else: continue
                        for out in bot.handle(m["from"], inp): send(m["from"], out)
        except Exception as ex: print("handler error", ex)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    if not os.environ.get("WA_APP_SECRET"):
        print("WARNING: WA_APP_SECRET is not set; unsigned webhook POSTs will be accepted")
    print("Ringa webhook on", port)
    HTTPServer(("0.0.0.0", port), H).serve_forever()
