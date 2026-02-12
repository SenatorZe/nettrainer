# NetTrainer

NetTrainer is a full stack training game for networking certifications. It generates adaptive questions, tracks performance, and drives review loops with a clean, minimal UI.

## Stack
- Frontend: React + Vite
- Backend: Node.js + Express
- AI: OpenRouter (Meta Llama 3.3 70B Instruct free tier with JSON responses)

## Local Setup

### 1) Install dependencies

```bash
cd server
npm install

cd ../client
npm install
```

### 2) Configure environment

Copy the example env file and add your AI key:

```bash
cd server
cp .env.example .env
```

You can also run without a key by enabling mock mode:

```
AI_MOCK=true
```

### 3) Run locally

Terminal 1:

```bash
cd server
npm run dev
```

Terminal 2:

```bash
cd client
npm run dev
```

The app will be available at `http://localhost:5173` and the API at `http://localhost:3001`.

## Environment Variables

The backend reads:

- `OPENROUTER_API_KEY` - your OpenRouter API key
- `OPENROUTER_MODEL` - model name (default `meta-llama/llama-3.3-70b-instruct:free`)
- `OPENROUTER_FALLBACK_MODELS` - comma-separated fallback model IDs
- `OPENROUTER_BASE_URL` - base URL for OpenRouter
- `OPENROUTER_REFERER` - optional HTTP referer header
- `OPENROUTER_TITLE` - optional app title header
- `AI_MOCK` - set to `true` for local mock data
- `PORT` - server port

If the API runs on a different host or port, set `VITE_API_BASE_URL` in `client/.env`.
