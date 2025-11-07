import os
import json
import re
import requests

LITEMAAS_URL = os.getenv("LITEMAAS_URL")
LITEMAAS_API_KEY = os.getenv("LITEMAAS_API_KEY")

headers = {"Content-Type": "application/json"}
if LITEMAAS_API_KEY:
    headers["Authorization"] = f"Bearer {LITEMAAS_API_KEY}"

MODEL_CHAT = "Llama-4-Scout-17B-16E-W4A16"


def query_llm(prompt, context):
    """LLM-Abfrage über LiteMAAS Chatmodell"""
    payload = {
        "model": MODEL_CHAT,
        "messages": [
            {"role": "system", "content": "You are MentorBot. Be concise, factual, and clear."},
            {"role": "user", "content": f"Kontext:\n{context}\n\nFrage:\n{prompt}"}
        ],
    }

    r = requests.post(f"{LITEMAAS_URL}/v1/chat/completions", json=payload, headers=headers)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def _extract_json(text: str):
    """Hilfsfunktion: JSON-Block aus Antwort extrahieren"""
    m = re.search(r"\{[\s\S]*\}$", text.strip())
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            pass
    try:
        return json.loads(text)
    except Exception:
        return None


def generate_roadmap_from_text(text: str):
    """Erzeugt Meilensteine (Roadmap) aus Dokumenteninhalt"""
    prompt = f"""
Erzeuge eine kurze Lern-Roadmap als JSON mit Schlüssel "steps".
Kontext ist ein Dokument oder Code. Maximal 10 Schritte.
Jeder Schritt:
- title: sehr kurz
- description: 1 Satz
- icon: eines von ["🧩","📘","🧪","⌛","🔧","🚀","🧠","✅"]

Beziehe dich auf folgenden Inhalt:
{text[:4000]}

Antwortformat:
{{"steps":[{{"title":"Grundlagen","description":"...","icon":"📘"}}]}}
Nur JSON antworten.
"""
    payload = {"model": MODEL_CHAT, "messages": [{"role": "user", "content": prompt}]}
    r = requests.post(f"{LITEMAAS_URL}/v1/chat/completions", json=payload, headers=headers)
    r.raise_for_status()
    content = r.json()["choices"][0]["message"]["content"]

    data = _extract_json(content) or {"steps": []}
    steps = data.get("steps", [])
    normalized = []
    for s in steps[:10]:
        normalized.append({
            "title": str(s.get("title", "Schritt")).strip()[:80],
            "description": str(s.get("description", "")).strip()[:200],
            "icon": s.get("icon", "🧩"),
        })
    return normalized