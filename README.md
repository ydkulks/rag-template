# RAG Project Template

A production-ready RAG (Retrieval-Augmented Generation) project template built with FastMCP, PostgreSQL + pgvector.

## Features

- **FastMCP Server** - MCP tools for LLM Client integration
- **PostgreSQL + pgvector** - Vector similarity search
- **Pipeline** - CSV → Clean → Chunk → Embed → Store
- **sentence-transformers** - Local embedding generation (all-MiniLM-L6-v2)
- **Configurable chunking** - Fixed-size with overlap

## Quick Start

### 1. Start Containers

```bash
cd rag-template
docker-compose up -d --build
```

### 2. Ingest Data

```bash
docker exec rag-app python -m src.pipeline.run --input /app/data/input/sample.csv
```

Or use the MCP tool directly:

```bash
docker exec rag-app python -c "
from src.tools.rag_tools import ingest_csv
print(ingest_csv('/app/data/input/sample.csv'))
"
```

### 3. Query RAG

```bash
docker exec rag-app python -c "
from src.tools.rag_tools import query_rag
print(query_rag('What is Python?'))
"
```

## Available MCP Tools

| Tool | Description |
|------|-------------|
| `ingest_csv` | Load CSV, clean, chunk, embed, and store |
| `query_rag` | Semantic search with context |
| `get_stats` | Document and chunk statistics |
| `search_documents` | Quick semantic search |
| `clear_documents` | Clear all indexed data |

## Configuration

Environment variables in `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_HOST` | db | Database host |
| `DB_PORT` | 5432 | Database port |
| `DB_USER` | raguser | Database user |
| `DB_PASSWORD` | ragpassword | Database password |
| `DB_DATABASE` | ragdb | Database name |
| `CHUNK_SIZE` | 512 | Tokens per chunk |
| `CHUNK_OVERLAP` | 50 | Overlap between chunks |
| `EMBEDDING_MODEL` | all-MiniLM-L6-v2 | Embedding model |


## Directory Structure

```text
rag-template/
├── .env                    # Environment variables
├── docker-compose.yml      # Container orchestration
├── Dockerfile.app          # App container
├── Dockerfile.pgvector     # PostgreSQL + pgvector
├── config/
│   └── settings.yaml       # App config
├── src/
│   ├── main.py             # FastMCP entry
│   ├── pipeline/
│   │   ├── loader.py       # CSV loading
│   │   ├── cleaner.py     # Data cleaning
│   │   ├── chunker.py     # Text chunking
│   │   ├── embedder.py    # Embedding
│   │   ├── store.py       # pgvector storage
│   │   └── run.py         # CLI pipeline runner
│   ├── db/
│   │   └── connection.py  # DB connection
│   └── tools/
│       └── rag_tools.py    # MCP tools
├── scripts/
│   ├── init-db.sh         # DB init
│   └── run-pipeline.sh    # Pipeline runner
├── data/
│   ├── input/             # CSV files
│   └── output/            # Processing output
├── tests/
│   ├── test_pipeline.py
│   └── test_mcp.py
├── requirements.txt
└── pyproject.toml
```

## Development

### Run locally

1. Create vertual environment
    ```bash
    python3 -m venv .venv
    ```
2. Go into it
    ```bash
    source .venv/bin/activate
    ```
3. Install dependencies
    ```bash
    uv pip install -r requirements.txt
    ```

### Run Tests

```bash
docker exec rag-app pytest
```

### Rebuild After Changes

```bash
docker-compose build app
docker-compose up -d app
```

### View Logs

```bash
docker-compose logs -f app
```

## Troubleshooting

### Database Connection Failed

```bash
# Check if db is running
docker ps

# Wait for health check
docker-compose ps
```

### Out of Memory

Reduce batch size in `.env`:
```
BATCH_SIZE=50
```

### Embedding Model Download Fails

The model downloads on first run. Ensure internet access in container.
