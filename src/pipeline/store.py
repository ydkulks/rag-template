import psycopg2
from psycopg2.extras import execute_values
from typing import List, Dict, Optional, Union
import logging

from config import db_config

logger = logging.getLogger(__name__)

_connection = None


def get_connection():
    global _connection
    if _connection is None or _connection.closed:
        _connection = psycopg2.connect(
            host=db_config.DB_HOST,
            port=db_config.DB_PORT,
            user=db_config.DB_USER,
            password=db_config.DB_PASSWORD,
            database=db_config.DB_DATABASE,
        )
    return _connection


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("CREATE EXTENSION IF NOT EXISTS vector")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id SERIAL PRIMARY KEY,
            source_file VARCHAR(500),
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id SERIAL PRIMARY KEY,
            document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
            chunk_text TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            embedding vector(384),
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS chunks_embedding_idx 
        ON chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)
    """)

    cur.execute(
        "CREATE INDEX IF NOT EXISTS chunks_document_id_idx ON chunks(document_id)"
    )

    conn.commit()
    cur.close()
    logger.info("Database initialized successfully")


def insert_document(source_file: str) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO documents (source_file) VALUES (%s) RETURNING id", (source_file,)
    )
    doc_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    return doc_id


def insert_chunks(chunks: List[Dict]) -> None:
    if not chunks:
        return

    conn = get_connection()
    cur = conn.cursor()

    values = [
        (
            chunk["document_id"],
            chunk["chunk_text"],
            chunk["chunk_index"],
            chunk["embedding"],
        )
        for chunk in chunks
    ]

    execute_values(
        cur,
        "INSERT INTO chunks (document_id, chunk_text, chunk_index, embedding) VALUES %s",
        values,
    )

    conn.commit()
    cur.close()
    logger.info(f"Inserted {len(chunks)} chunks")


def search_similar(
    query_embedding: List[float],
    top_k: int = 5,
    source_file: Optional[str] = None,
) -> List[Dict[str, Union[int, str, float]]]:
    conn = get_connection()
    cur = conn.cursor()

    if source_file:
        cur.execute(
            """
            SELECT c.id, c.chunk_text, c.chunk_index, d.source_file,
                   1 - (c.embedding <=> %s::vector) as similarity
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            WHERE d.source_file = %s
            ORDER BY c.embedding <=> %s::vector
            LIMIT %s
            """,
            (query_embedding, source_file, query_embedding, top_k),
        )
    else:
        cur.execute(
            """
            SELECT c.id, c.chunk_text, c.chunk_index, d.source_file,
                   1 - (c.embedding <=> %s::vector) as similarity
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            ORDER BY c.embedding <=> %s::vector
            LIMIT %s
            """,
            (query_embedding, query_embedding, top_k),
        )

    results: List[Dict[str, Union[int, str, float]]] = []
    for row in cur.fetchall():
        results.append(
            {
                "id": row[0],
                "chunk_text": row[1],
                "chunk_index": row[2],
                "source_file": row[3],
                "similarity": row[4],
            }
        )

    cur.close()
    return results


def get_stats() -> Dict[str, Union[int, List[Dict[str, Union[str, int]]]]]:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM documents")
    doc_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM chunks")
    chunk_count = cur.fetchone()[0]

    cur.execute("""
        SELECT d.source_file, COUNT(c.id) as chunk_count
        FROM documents d
        LEFT JOIN chunks c ON d.id = c.document_id
        GROUP BY d.id, d.source_file
    """)
    sources = [{"source_file": row[0], "chunk_count": row[1]} for row in cur.fetchall()]

    cur.close()

    return {
        "document_count": doc_count,
        "chunk_count": chunk_count,
        "sources": sources,
    }


def clear_all() -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("TRUNCATE chunks, documents RESTART IDENTITY CASCADE")
    conn.commit()
    cur.close()
    logger.info("All documents and chunks cleared")


def close_connection():
    global _connection
    if _connection and not _connection.closed:
        _connection.close()
        _connection = None
