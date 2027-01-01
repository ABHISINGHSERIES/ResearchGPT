# ResearchGPT

A self-hostable AI research assistant with web search, Gemini-grounded answers, source links, browser voice input/output, PDF export, local conversation history and a responsive dark/light interface.

## Requirements
- Node.js 20+
- Python 3.11+
- Gemini API key
- Tavily API key

## Local development
Backend: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload --port 8000`
Frontend: `cd frontend && npm install && npm run dev`

Set `GEMINI_API_KEY` and `TAVILY_API_KEY` in the backend environment. Set `VITE_API_BASE_URL` to the backend URL for frontend builds.

## Deployment
Render services can be created from this repository: backend root `backend`, command `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health `/health`; frontend root `frontend`, build `npm install && npm run build`, publish `dist`.

Never commit API keys. Generated research should be checked against original sources.