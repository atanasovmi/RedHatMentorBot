from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams
import numpy as np
import hashlib
import os
import uuid


def fake_embedding(text: str):
    """Deterministisches lokales Embedding"""
    h = hashlib.sha256(text.encode("utf-8")).digest()
    np.random.seed(int.from_bytes(h[:4], "little"))
    return np.random.rand(1536).tolist()


QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", 6333))
qdrant = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
collection = "mentorbot_docs"


def init_collection():
    """Stellt sicher, dass die Qdrant-Collection existiert"""
    try:
        qdrant.get_collection(collection)
    except Exception:
        qdrant.recreate_collection(
            collection_name=collection,
            vectors_config=VectorParams(size=1536, distance="Cosine"),
        )


def insert_vector(embedding, metadata):
    """Speichert Embedding + Metadaten in Qdrant"""
    init_collection()
    point_id = str(uuid.uuid4())
    point = PointStruct(id=point_id, vector=embedding, payload=metadata)
    qdrant.upsert(collection_name=collection, points=[point])


def search_similar(prompt):
    """Sucht ähnliche Texte basierend auf lokalem Embedding"""
    emb = fake_embedding(prompt)
    hits = qdrant.search(collection_name=collection, query_vector=emb, limit=3)
    return " ".join([hit.payload.get("text", "") for hit in hits])