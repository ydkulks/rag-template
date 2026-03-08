import os
import logging
from typing import Optional, Dict
from pathlib import Path

from fastmcp import FastMCP

from config import data_config
from pipeline import loader, cleaner, chunker, embedder
from pipeline.embedder import embed_texts
from pipeline.store import (
    init_db,
    insert_document,
    insert_chunks,
    search_similar,
    get_stats as store_get_stats,
    clear_all as store_clear_all,
)

logger = logging.getLogger(__name__)

mcp = FastMCP(os.getenv("MCP_NAME", "RAGServer"))


def run_pipeline(
    file_path: str,
    text_column: Optional[str] = None,
    batch_size: int = 100,
) -> Dict:
    source_file = Path(file_path).name

    logger.info(f"Loading CSV from {file_path}")
    df = loader.load_csv(file_path)

    logger.info("Cleaning data")
    df = cleaner.clean_dataframe(df)
    df = cleaner.normalize_column_names(df)
    df["source_file"] = source_file

    logger.info(f"Chunking {len(df)} rows")
    text_col = text_column if text_column else ""
    chunks = chunker.chunk_dataframe(df, text_column=text_col)

    doc_id = insert_document(source_file)
    for chunk in chunks:
        chunk["document_id"] = doc_id

    logger.info(f"Embedding {len(chunks)} chunks")
    chunks = embedder.embed_chunks(chunks)

    logger.info("Storing in database")
    insert_chunks(chunks)

    return {
        "status": "success",
        "source_file": source_file,
        "rows_processed": len(df),
        "chunks_created": len(chunks),
    }


@mcp.tool()
def ingest_csv(file_path: str, text_column: Optional[str] = None) -> str:
    """
    Load a CSV file, clean it, chunk it, embed it, and store it in the vector database.

    Args:
        file_path: Path to the CSV file (can be absolute or relative to /app/data/input)
        text_column: Name of the column to use for text content. If None, uses the first column.

    Returns:
        Status message with document count and chunk count
    """
    input_dir = data_config.DATA_INPUT_DIR

    if not os.path.isabs(file_path):
        file_path = os.path.join(input_dir, file_path)

    if not os.path.exists(file_path):
        return f"Error: File not found: {file_path}"

    try:
        init_db()
        result = run_pipeline(file_path, text_column)
        return (
            f"Successfully ingested '{result['source_file']}': "
            f"{result['rows_processed']} rows -> {result['chunks_created']} chunks"
        )
    except Exception as e:
        logger.error(f"Error ingesting CSV: {e}")
        return f"Error: {str(e)}"


@mcp.tool()
def query_rag(question: str, top_k: int = 5, source_file: Optional[str] = None) -> str:
    """
    Search the vector database for relevant context and return results.

    Args:
        question: The question or query to search for
        top_k: Number of most relevant chunks to return (default: 5)
        source_file: Optional filter to search only within a specific source file

    Returns:
        Formatted search results with context and similarity scores
    """
    try:
        init_db()

        query_embedding = embed_texts([question])[0]

        results = search_similar(query_embedding, top_k=top_k, source_file=source_file)

        if not results:
            return "No relevant context found in the database."

        output = f"Found {len(results)} relevant chunks:\n\n"

        for i, result in enumerate(results, 1):
            output += f"[{i}] Source: {result['source_file']} (chunk #{result['chunk_index']}, similarity: {result['similarity']:.3f})\n"
            output += f"Context: {result['chunk_text'][:500]}...\n\n"

        return output

    except Exception as e:
        logger.error(f"Error querying RAG: {e}")
        return f"Error: {str(e)}"


@mcp.tool()
def get_stats() -> str:
    """
    Get statistics about the indexed documents and chunks.

    Returns:
        Summary of document count, chunk count, and sources
    """
    try:
        init_db()
        stats = store_get_stats()

        output = f"Documents: {stats['document_count']}\n"
        output += f"Total Chunks: {stats['chunk_count']}\n\n"

        if stats["sources"]:
            output += "Sources:\n"
            for source in stats["sources"]:
                output += (
                    f"  - {source['source_file']}: {source['chunk_count']} chunks\n"
                )

        return output

    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return f"Error: {str(e)}"


@mcp.tool()
def search_documents(query: str, top_k: int = 3) -> str:
    """
    Quick semantic search for documents matching a query.

    Args:
        query: Search query
        top_k: Number of results to return

    Returns:
        List of matching document snippets with sources
    """
    return query_rag(query, top_k=top_k)


@mcp.tool()
def clear_documents() -> str:
    """
    Clear all indexed documents and chunks from the database.

    Returns:
        Confirmation message
    """
    try:
        store_clear_all()
        return "All documents and chunks have been cleared from the database."
    except Exception as e:
        logger.error(f"Error clearing documents: {e}")
        return f"Error: {str(e)}"
