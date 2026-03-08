from typing import List, Dict, Optional
import tiktoken
import pandas as pd

from config import pipeline_config


def get_tokenizer():
    return tiktoken.get_encoding("cl100k_base")


"""
COLUMN_DESCRIPTIONS = {
        "id": "ID",
        "name": "Name",
}
"""
COLUMN_DESCRIPTIONS = {}

def format_row_as_text(row: pd.Series) -> str:
    """
    Convert a DataFrame row into a meaningful text description for embedding.
    """
    parts = []

    for col, value in row.items():
        if pd.isna(value) or value == "" or str(col) == "source_file":
            continue

        col_lower = str(col).lower().strip()
        description = COLUMN_DESCRIPTIONS.get(
            col_lower, str(col).replace("_", " ").title()
        )

        if isinstance(value, (int, float)):
            rounded_value = round(float(value), 2)
            if col_lower in ["latitude", "longitude"]:
                parts.append(f"{description}: {rounded_value}")
            elif col_lower in ["ph"]:
                parts.append(f"{description}: {rounded_value}")
            elif col_lower in ["temperature", "temp"]:
                parts.append(f"{description}: {rounded_value}°C")
            elif col_lower in ["potability"]:
                status = "Potable" if rounded_value == 1 else "Not Potable"
                parts.append(f"{description}: {status}")
            else:
                parts.append(f"{description}: {rounded_value} mg/L")
        else:
            parts.append(f"{description}: {value}")

    return ", ".join(parts)


def chunk_text(
    text: str, chunk_size: Optional[int] = None, chunk_overlap: Optional[int] = None
) -> List[str]:
    chunk_size = chunk_size or pipeline_config.CHUNK_SIZE
    chunk_overlap = chunk_overlap or pipeline_config.CHUNK_OVERLAP

    tokenizer = get_tokenizer()
    tokens = tokenizer.encode(text)

    if len(tokens) <= chunk_size:
        return [text] if text.strip() else []

    chunks = []
    start = 0

    while start < len(tokens):
        end = start + chunk_size
        chunk_tokens = tokens[start:end]
        chunk_text = tokenizer.decode(chunk_tokens)

        if chunk_text.strip():
            chunks.append(chunk_text.strip())

        start += chunk_size - chunk_overlap

        if start >= len(tokens):
            break

    return chunks


def chunk_dataframe(
    df,
    text_column: Optional[str] = None,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
    use_all_columns: bool = True,
) -> List[Dict]:
    """
    Chunk a DataFrame into smaller pieces for embedding.

    Args:
        df: The DataFrame to chunk
        text_column: Column to use for text (ignored if use_all_columns=True)
        chunk_size: Maximum tokens per chunk
        chunk_overlap: Token overlap between chunks
        use_all_columns: If True, format all columns into meaningful text (recommended)
    """
    chunk_size = chunk_size or pipeline_config.CHUNK_SIZE
    chunk_overlap = chunk_overlap or pipeline_config.CHUNK_OVERLAP

    all_chunks = []

    for idx, row in df.iterrows():
        if use_all_columns:
            text = format_row_as_text(row)
        else:
            if text_column is None:
                text_column = df.columns[0]
            text = str(row[text_column])

        chunks = chunk_text(text, chunk_size, chunk_overlap)

        for chunk_idx, chunk in enumerate(chunks):
            all_chunks.append(
                {
                    "document_id": idx,
                    "source_file": row.get("source_file", ""),
                    "chunk_text": chunk,
                    "chunk_index": chunk_idx,
                }
            )

    return all_chunks
