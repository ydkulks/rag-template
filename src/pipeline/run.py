from pipeline.store import init_db, insert_document, insert_chunks
from pipeline import loader, cleaner, chunker, embedder
import argparse
import logging
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def run_pipeline(file_path: str, text_column: str = None, batch_size: int = 100):
    source_file = os.path.basename(file_path)

    logger.info(f"Loading CSV from {file_path}")
    df = loader.load_csv(file_path)
    logger.info(f"Loaded {len(df)} rows")

    logger.info("Cleaning data")
    df = cleaner.clean_dataframe(df)
    df = cleaner.normalize_column_names(df)
    df["source_file"] = source_file
    logger.info(f"After cleaning: {len(df)} rows")

    logger.info("Chunking data")
    chunks = chunker.chunk_dataframe(df, text_column=text_column)
    logger.info(f"Created {len(chunks)} chunks")

    logger.info("Inserting document")
    doc_id = insert_document(source_file)

    for chunk in chunks:
        chunk["document_id"] = doc_id

    logger.info("Embedding chunks")
    chunks = embedder.embed_chunks(chunks)

    logger.info("Storing in database")
    insert_chunks(chunks)

    logger.info("Pipeline completed successfully")
    return {
        "source_file": source_file,
        "rows_processed": len(df),
        "chunks_created": len(chunks),
    }


def main():
    parser = argparse.ArgumentParser(description="Run RAG pipeline")
    parser.add_argument("--input", required=True, help="Input CSV file path")
    parser.add_argument("--text-column", help="Column to use for text content")
    parser.add_argument(
        "--batch-size", type=int, default=100, help="Batch size for processing"
    )

    args = parser.parse_args()

    init_db()
    result = run_pipeline(args.input, args.text_column, args.batch_size)
    print(f"\nPipeline completed: {result}")


if __name__ == "__main__":
    main()
