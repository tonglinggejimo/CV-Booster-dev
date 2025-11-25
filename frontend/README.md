# Frontend (React + Vite)

Minimal UI to exercise the backend flows: login/register, profile list, AI intake stub, template preview generation.

## Run
```bash
cd frontend
npm install
npm run dev
```
Vite dev server runs on `5173` with proxy to `http://127.0.0.1:8000` for `/api`.

Backend must be running (`uvicorn app.main:app --reload --port 8000`).

## Pages
- `/login` — email/password auth (register or login).
- `/profiles` — list/create profiles.
- `/intake` — paste raw text → stub intake → answer missing fields → commit to profile.
- `/profiles/:profileId` — view profile meta, pick template, generate preview (iframe), see doc history.
- `/templates` — view available templates.

## Env
- Optional `VITE_API_BASE` to override API base URL; default uses same origin with Vite proxy.
