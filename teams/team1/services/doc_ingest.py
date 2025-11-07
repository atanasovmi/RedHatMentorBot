import fitz  # PyMuPDF
import numpy as np
import hashlib
from services.qdrant_client import insert_vector
from services.llm_api import generate_roadmap_from_text


def fake_embedding(text: str):
    """Lokales deterministisches Embedding"""
    h = hashlib.sha256(text.encode("utf-8")).digest()
    np.random.seed(int.from_bytes(h[:4], "little"))
    return np.random.rand(1536).tolist()


def extract_text(file):
    """Extrahiert Text aus PDF oder Textdatei"""
    if file.filename.lower().endswith(".pdf"):
        text = ""
        with fitz.open(stream=file.read(), filetype="pdf") as doc:
            for page in doc:
                text += page.get_text("text")
        return text
    return file.read().decode("utf-8", errors="ignore")


def extract_and_embed(file):
    """Liest Datei, erzeugt Embedding, speichert in Qdrant, generiert Roadmap"""
    text = extract_text(file)
    emb = fake_embedding(text)
    insert_vector(embedding=emb, metadata={"filename": file.filename, "text": text})
    roadmap = generate_roadmap_from_text(text)
    return {
        "status": "ok",
        "filename": file.filename,
        "chars": len(text),
        "roadmap": roadmap,
        "text_preview": text[:3000],
    }