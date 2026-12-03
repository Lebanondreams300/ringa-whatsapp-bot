# Ringa WhatsApp bot

AI troubleshooting chatbot for WhatsApp Cloud API (interactive list menus, Arabic/English/French). Demo knowledge base is a generic ISP plus a Ringa intro.

## Local demo (no WhatsApp)

```bash
python3 simulate.py      # scripted sample conversation
python3 simulate.py -i   # interactive
```

## Webhook server

```bash
python3 server.py        # binds 0.0.0.0, port from $PORT or 8080
```

`GET /` and `GET /health` return 200. Meta webhook verification uses `hub.verify_token`. When `WA_APP_SECRET` is set, unsigned POSTs are rejected (401). When it is not set, the server logs a warning and accepts unsigned POSTs.

## Environment variables

Set these in the host (never commit values):

- `WA_ACCESS_TOKEN` — Cloud API access token
- `WA_PHONE_NUMBER_ID` — WhatsApp phone number ID
- `WA_VERIFY_TOKEN` — webhook verify token (also stored locally on the box in `.env-notes`, not in git)
- `WA_APP_SECRET` — Meta app secret (required in production so signatures are checked)
- `LLM_API_KEY` — optional; with `LLM_BASE_URL` / `LLM_MODEL` enables free-text AI answers
- `PORT` — set by Render automatically
- `DRY_RUN=1` — print outbound payloads instead of sending

## Deploy on Render (manual Web Service)

1. New Web Service → connect this private GitHub repo (`Lebanondreams300/ringa-whatsapp-bot`).
2. Form values:
   - Language: Python 3
   - Branch: `main`
   - Build Command: `echo ok`
   - Start Command: `python3 server.py`
   - Instance type: Free
3. Add the env vars listed above (`WA_PHONE_NUMBER_ID` for the Meta test number is `1560803973771468`).
4. After the first deploy, the public URL is `https://<service>.onrender.com`. Use that as the Meta webhook callback URL, with the same verify token.

Edit `kb.json` to change the client knowledge base.
