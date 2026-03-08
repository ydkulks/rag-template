from typing import List, Dict
from sentence_transformers import SentenceTransformer

from config import pipeline_config


_model = None


def get_embedder():
    global _model
    if _model is None:
        model_name = pipeline_config.EMBEDDING_MODEL
        _model = SentenceTransformer(model_name)
    return _model


def embed_texts(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []

    embedder = get_embedder()
    embeddings = embedder.encode(texts, show_progress_bar=True)

    return [embedding.tolist() for embedding in embeddings]


def embed_chunks(chunks: List[Dict]) -> List[Dict]:
    texts = [chunk["chunk_text"] for chunk in chunks]
    embeddings = embed_texts(texts)

    for chunk, embedding in zip(chunks, embeddings):
        chunk["embedding"] = embedding

    return chunks
