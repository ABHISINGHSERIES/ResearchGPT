import os
from typing import Any
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()
app = FastAPI(title="ResearchGPT API", version="0.1.0")
origins = [x.strip() for x in os.getenv("ALLOWED_ORIGINS", "*").split(",")]
app.add_middleware(CORSMiddleware, allow_origins=["*"] if origins == ["*"] else origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class ResearchRequest(BaseModel):
    question: str = Field(min_length=2, max_length=6000)
    language: str = "English"
    mode: str = "deep"
    history: list[dict[str, str]] = Field(default_factory=list)

async def search_web(query: str) -> list[dict[str, Any]]:
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        raise HTTPException(503, "Web research is not configured. Add TAVILY_API_KEY to the backend environment.")
    async with httpx.AsyncClient(timeout=35) as client:
        response = await client.post("https://api.tavily.com/search", json={"api_key": key, "query": query, "search_depth": "advanced", "max_results": 8, "include_answer": False, "include_raw_content": False})
        response.raise_for_status()
        return response.json().get("results", [])

async def ask_gemini(question: str, language: str, sources: list[dict[str, Any]], history: list[dict[str, str]]) -> str:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise HTTPException(503, "AI is not configured. Add GEMINI_API_KEY to the backend environment.")
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    source_text = "\n\n".join(f"[{i+1}] {s.get('title','Untitled')}\nURL: {s.get('url','')}\nExtract: {s.get('content','')[:3500]}" for i, s in enumerate(sources))
    prior = "\n".join(f"{m.get('role','user')}: {m.get('content','')[:1500]}" for m in history[-8:])
    prompt = f"""You are ResearchGPT, a careful internet research assistant. Answer in {language}. Use supplied web sources as evidence. Distinguish verified facts from inference, do not invent citations, and cite inline as [1], [2]. Explain source disagreements and note limitations.

Conversation context:
{prior}

User question:
{question}

Web research results:
{source_text}
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(url, params={"key": key}, json={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.25,"maxOutputTokens":5000}})
        if response.status_code >= 400:
            raise HTTPException(502, f"AI provider error ({response.status_code}). Check Gemini key and model configuration.")
        try:
            return response.json()["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError):
            raise HTTPException(502, "The AI provider returned an unexpected response.")

@app.get("/health")
async def health():
    return {"status":"ok","service":"researchgpt-api"}

@app.get("/api/config")
async def config():
    return {"research_ready":bool(os.getenv("TAVILY_API_KEY")),"ai_ready":bool(os.getenv("GEMINI_API_KEY")),"voice_mode":"browser"}

@app.post("/api/research")
async def research(req: ResearchRequest):
    try:
        results = await search_web(req.question)
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"Web search provider error: {str(exc)[:180]}")
    if not results:
        raise HTTPException(404, "No useful web results were found. Try a more specific question.")
    answer = await ask_gemini(req.question, req.language, results, req.history)
    sources = [{"title":x.get("title") or x.get("url") or "Source","url":x.get("url",""),"snippet":(x.get("content") or "")[:500]} for x in results if x.get("url")]
    return {"answer":answer,"sources":sources,"count":len(sources)}
