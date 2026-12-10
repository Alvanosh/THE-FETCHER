# THE FETCHER — Organizer Package

**Difficulty:** Insane  
**Category:** SSRF, redirect validation, parser differential, CRLF/header injection

## Contents
- `app/server.py` — complete challenge service (Python standard library only)
- `render.yaml`, `Procfile` — Render deployment configuration
- `.env.example` — local environment example
- `WALKTHROUGH.md`, `HINTS.md` — private organizer material
- `solve.py` — reference solver
- `VALIDATION.txt` — checks performed

## Local run
```bash
python3 app/server.py
```
The local target is `http://127.0.0.1:5000`. The partner origin and internal admin service are bound only to loopback on ports 9001 and 9002.

In another terminal:
```bash
python3 solve.py http://127.0.0.1:5000
```

## Render deployment
1. Push the contents of this organizer directory to a private Git repository.
2. Create a Render Web Service from that repository.
3. Use the included `render.yaml` settings (or equivalent):
   - Build: `pip install -r requirements.txt`
   - Start: `python app/server.py`
4. Set `BIND_HOST=0.0.0.0`.
5. Set `CTF_FLAG` to a unique `OXCODE{...}` value.
6. Deploy and verify `/` returns the service status.
7. Put the final public URL in the PLAYER package's `CHALLENGE.md`.

Render provides `PORT` automatically. The public preview API binds to that port; the partner and admin services remain loopback-only inside the same instance.

**Important:** This is a deliberately vulnerable CTF service. Deploy an isolated instance, do not add credentials or sensitive data, and use a separate instance per team if teams need unique flags. Render's filesystem is not used for challenge state.


## Frontend
The root path (`/`) serves the Sentinel-themed analyst console. Static assets are served from
`/assets/style.css` and `/assets/app.js`. The `/preview?url=...` API and its intentionally
vulnerable challenge behavior are unchanged. The visual theme uses a red/white/blue shield
motif inspired by a comic-book super-soldier aesthetic; it does not change the exploit chain.
