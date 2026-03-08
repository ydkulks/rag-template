import pytest
from src.tools.rag_tools import ingest_csv, query_rag, get_stats, clear_documents


class TestMCP:
    @pytest.mark.skip(reason="Requires database connection")
    def test_get_stats_returns_string(self):
        result = get_stats()
        assert isinstance(result, str)
        assert "Documents:" in result

    @pytest.mark.skip(reason="Requires database connection")
    def test_clear_documents_returns_string(self):
        result = clear_documents()
        assert isinstance(result, str)
        assert "cleared" in result.lower()
