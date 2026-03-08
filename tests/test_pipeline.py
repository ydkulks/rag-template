import pytest
import pandas as pd
from src.pipeline import loader, cleaner, chunker


class TestLoader:
    def test_load_csv_creates_dataframe(self, tmp_path):
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("name,description\ntest,Sample text\n")

        df = loader.load_csv(str(csv_file))

        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1
        assert "name" in df.columns


class TestCleaner:
    def test_clean_text_removes_whitespace(self):
        text = "  Multiple   spaces  "
        result = cleaner.clean_text(text)
        assert result == "Multiple spaces"

    def test_clean_text_handles_na(self):
        result = cleaner.clean_text(None)
        assert result == ""

    def test_normalize_column_names(self):
        df = pd.DataFrame({"First Name": ["test"], "Description ": ["text"]})
        result = cleaner.normalize_column_names(df)
        assert "first_name" in result.columns
        assert "description" in result.columns


class TestChunker:
    def test_chunk_text_small_text(self):
        text = "Short text"
        result = chunker.chunk_text(text, chunk_size=512, chunk_overlap=50)
        assert len(result) == 1
        assert result[0] == "Short text"

    def test_chunk_text_long_text(self):
        text = "word " * 300
        result = chunker.chunk_text(text, chunk_size=100, chunk_overlap=20)
        assert len(result) > 1
