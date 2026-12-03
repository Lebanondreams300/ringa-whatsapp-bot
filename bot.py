"""Ringa bot core: channel-agnostic. handle(session, user_input) -> list of outgoing msgs.
Outgoing msg: {"type":"text","text":..} | {"type":"list","body":..,"button":..,"rows":[(id,title,desc)]}
user_input: {"text": "..."} or {"reply_id": "..."} (interactive reply)."""
import json, os, re, time, urllib.request
KB = json.load(open(os.path.join(os.path.dirname(__file__), "kb.json"), encoding="utf-8"))
SESSIONS = {}

def detect_lang(t, prev="en"):
    if re.search(r"[\u0600-\u06FF]", t): return "ar"
    tl = t.lower()
    if re.search(r"\b(bonjour|salut|merci|problème|probleme|facture|mot de passe|connexion|je |ça|oui|non|aide|compte|internet est|lent)\b", tl) or re.search(r"[éèêàçùô]", tl): return "fr"
    # Arabizi (Lebanese Arabic in Latin letters)
    if re.search(r"\b(marhaba|kifak|kifik|shukran|baddi|mish|ma fi|ma fe|el internet|inte?rnet ma|bte3mal|3am)\b", tl): return "ar"
    if re.search(r"[a-z]", tl) and re.search(r"\b(hi|hello|my|the|is|not|help|slow|bill|password)\b", tl): return "en"
    return prev

def menu(lang):
    m = KB["menu"][lang]
    return {"type": "list", "body": m["body"], "button": m["button"], "rows": m["items"]}

def topic_from_text(t):
    tl = t.lower()
    for topic, words in KB["keywords"].items():
        if any(w in tl for w in words): return topic
    return None

def has(words, t):
    tl = t.lower()
    return any(re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", tl) for w in words)

def llm_answer(lang, topic, text):
    """Optional AI fallback for free-text. Env: LLM_API_KEY, LLM_BASE_URL (OpenAI-compatible), LLM_MODEL."""
    key = os.environ.get("LLM_API_KEY")
    if not key: return None
    base = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
    sys_p = ("You are Ringa, a concise WhatsApp support agent for a generic ISP/telecom client. Reply in the customer's language "
             f"(code: {lang}), max 60 words, ask ONE diagnostic question at a time, never invent account data. Knowledge base: "
             + json.dumps(KB["flows"], ensure_ascii=False)[:3500] + " If you cannot solve it, say you will hand over to a human.")
    body = json.dumps({"model": os.environ.get("LLM_MODEL", "gpt-4o-mini"), "messages": [{"role": "system", "content": sys_p}, {"role": "user", "content": text}]}).encode()
    req = urllib.request.Request(base + "/chat/completions", body, {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20))["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print("LLM error", e); return None

def handle(sid, inp):
    s = SESSIONS.setdefault(sid, {"lang": "en", "state": "new", "step": 0, "topic": None})
    text = inp.get("text", "") or ""
    if text: s["lang"] = detect_lang(text, s["lang"])
    L = s["lang"]; out = []
    rid = inp.get("reply_id")
    if s["state"] == "new" and not rid:
        out.append({"type": "text", "text": KB["intro"][L]})
        t = topic_from_text(text)
        if not t:
            s["state"] = "menu"; return out + [menu(L)]
        rid = t
    if not rid and text.strip().lower() in ("menu", "قائمة", "0"):
        s["state"] = "menu"; return [menu(L)]
    if rid in KB["flows"]:
        s["topic"], s["step"], s["state"] = rid, 0, "flow"
        return out + start_topic(s, rid, L)
    if s["state"] == "flow" and s["topic"] == "internet":
        if s["step"] >= 1 and has(KB["yes_words"], text) and not has(KB["no_words"], text):
            s["state"] = "menu"
            msg = {"en": "Glad it's fixed! Anything else?", "ar": "يسعدني أنها اشتغلت! هل من شيء آخر؟", "fr": "Ravi que ça marche ! Autre chose ?"}[L]
            return [{"type": "text", "text": msg}, menu(L)]
        steps = KB["flows"]["internet"]["steps"][L]
        s["step"] += 1
        if "red" in text.lower() or "أحمر" in text or "rouge" in text.lower() or s["step"] >= len(steps):
            s["state"] = "human"
            return [{"type": "text", "text": KB["flows"]["internet"]["escalate"][L]}] + start_topic(s, "human", L)
        return [{"type": "text", "text": steps[s["step"]]}]
    if s["state"] == "human":
        return [{"type": "text", "text": {"en": "A human agent has your ticket and will reply here.", "ar": "الموظف لديه تذكرتك وسيرد هنا.", "fr": "Un agent a votre ticket et répondra ici."}[L]}]
    t = topic_from_text(text)
    if t:
        s["topic"], s["step"], s["state"] = t, 0, "flow"; return out + start_topic(s, t, L)
    ai = llm_answer(L, s["topic"], text)
    if ai: return out + [{"type": "text", "text": ai}]
    return out + [menu(L)]

def start_topic(s, topic, L):
    f = KB["flows"][topic]
    if topic == "internet":
        return [{"type": "text", "text": f["steps"][L][0]}]
    if topic == "human":
        s["state"] = "human"
        return [{"type": "text", "text": f["answer"][L].format(ticket="RG-" + str(int(time.time()))[-5:])}]
    return [{"type": "text", "text": f["answer"][L]}]
