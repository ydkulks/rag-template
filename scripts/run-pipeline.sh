#!/bin/bash
set -e

INPUT_FILE="${1:-/app/data/input/data.csv}"
BATCH_SIZE="${2:-100}"

echo "Running RAG pipeline..."
echo "Input file: $INPUT_FILE"
echo "Batch size: $BATCH_SIZE"

python -m src.pipeline.run \
    --input "$INPUT_FILE" \
    --batch-size "$BATCH_SIZE"

echo "Pipeline completed successfully"
