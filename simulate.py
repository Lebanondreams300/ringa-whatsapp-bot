"""Local simulator: python3 simulate.py (demo script)  |  python3 simulate.py -i (interactive). No network, no WhatsApp."""
import sys, bot
def show(msgs):
    for m in msgs:
        if m["type"] == "text": print("  RINGA:", m["text"])
        else:
            print("  RINGA:", m["body"], "[" + m["button"] + "]")
            for r in m["rows"]: print("     ▢ %s  (%s)" % (r[1], r[0]))
def user(sid, **k):
    print("%s USER: %s" % (sid, k.get("text") or "[tapped " + k["reply_id"] + "]")); show(bot.handle(sid, k))
if "-i" in sys.argv:
    while True: user("me", text=input("> "))
print("=== English: internet flow via menu ==="); 
user("en", text="Hi"); user("en", reply_id="internet"); user("en", text="yes it is on, LOS is off"); user("en", text="no, still nothing"); user("en", text="yes works now")
print("\n=== Arabic: free text -> billing ==="); user("ar", text="مرحبا عندي مشكلة بالفاتورة")
print("\n=== French: slow wifi, then human ==="); user("fr", text="Bonjour, mon internet est lent"); user("fr", text="le voyant LOS est rouge")
print("\n=== English: talk to a human ==="); user("h", text="hello"); user("h", reply_id="human")
