#!/bin/bash

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_header() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
}

print_success() {
    echo -e "${GREEN}[✓] $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}[!] $1${NC}"
}

print_error() {
    echo -e "${RED}[✗] $1${NC}"
}

print_info() {
    echo -e "[i] $1"
}

echo ""
print_header "RAG Project Setup Script"
echo ""

check_prerequisites() {
    print_header "Checking Prerequisites"
    
    local missing=0
    
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed"
        missing=1
    else
        print_success "Docker is installed"
    fi
    
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        print_error "Docker Compose is not installed"
        missing=1
    else
        print_success "Docker Compose is installed"
    fi
    
    if [ ! -f "$PROJECT_DIR/.env" ]; then
        print_error ".env file not found"
        missing=1
    else
        print_success ".env file exists"
    fi
    
    if [ ! -f "$PROJECT_DIR/docker-compose.yml" ]; then
        print_error "docker-compose.yml not found"
        missing=1
    else
        print_success "docker-compose.yml exists"
    fi
    
    if [ $missing -eq 1 ]; then
        echo ""
        print_error "Missing prerequisites. Please fix above issues."
        exit 1
    fi
    
    echo ""
}

update_env() {
    print_header "Update .env Configuration"
    echo ""
    
    echo -n "PostgreSQL username [raguser]: "
    read -r POSTGRES_USER
    POSTGRES_USER=${POSTGRES_USER:-raguser}
    
    echo -n "PostgreSQL password: "
    read -rs POSTGRES_PASSWORD
    echo ""
    while [ -z "$POSTGRES_PASSWORD" ]; do
        echo -n "Password cannot be empty. Enter password: "
        read -rs POSTGRES_PASSWORD
        echo ""
    done
    
    echo -n "PostgreSQL database name [ragdb]: "
    read -r POSTGRES_DB
    POSTGRES_DB=${POSTGRES_DB:-ragdb}
    
    echo -n "PostgreSQL port [5432]: "
    read -r POSTGRES_PORT
    POSTGRES_PORT=${POSTGRES_PORT:-5432}
    
    echo -n "Chunk size (tokens) [512]: "
    read -r CHUNK_SIZE
    CHUNK_SIZE=${CHUNK_SIZE:-512}
    
    echo -n "Chunk overlap (tokens) [50]: "
    read -r CHUNK_OVERLAP
    CHUNK_OVERLAP=${CHUNK_OVERLAP:-50}
    
    cat > "$PROJECT_DIR/.env" << EOF
DB_USER=$POSTGRES_USER
DB_PASSWORD=$POSTGRES_PASSWORD
DB_DATABASE=$POSTGRES_DB
DB_HOST=db
DB_PORT=$POSTGRES_PORT
APP_HOST=0.0.0.0
APP_PORT=8000
LOG_LEVEL=INFO
CHUNK_SIZE=$CHUNK_SIZE
CHUNK_OVERLAP=$CHUNK_OVERLAP
EMBEDDING_MODEL=all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384
DATA_INPUT_DIR=/app/data/input
DATA_OUTPUT_DIR=/app/data/output
EOF
    
    print_success ".env updated"
    echo ""
}

update_settings() {
    print_header "Update settings.yaml"
    echo ""
    
    local embed_dim=384
    case "$EMBEDDING_MODEL" in
        all-MiniLM-L6-v2)
            embed_dim=384
            ;;
        all-mpnet-base-v2)
            embed_dim=768
            ;;
        *)
            echo -n "Embedding dimension [384]: "
            read -r embed_dim
            embed_dim=${embed_dim:-384}
            ;;
    esac
    
    cat > "$PROJECT_DIR/config/settings.yaml" << EOF
database:
  host: \${DB_HOST}
  port: \${DB_PORT}
  user: \${DB_USER}
  password: \${DB_PASSWORD}
  database: \${DB_DATABASE}

embedding:
  model: \${EMBEDDING_MODEL}
  dimension: $embed_dim

chunking:
  chunk_size: \${CHUNK_SIZE}
  chunk_overlap: \${CHUNK_OVERLAP}

paths:
  input: \${DATA_INPUT_DIR}
  output: \${DATA_OUTPUT_DIR}

mcp:
  name: "RAGServer"
  transport: "stdio"
EOF
    
    print_success "settings.yaml updated"
    echo ""
}

copy_csv() {
    print_header "Setup CSV Data"
    echo ""
    
    if [ -f "$PROJECT_DIR/data/input/sample.csv" ] && [ ! -f "$PROJECT_DIR/data/input/data.csv" ]; then
        print_info "sample.csv exists. Copy as default data.csv? [Y/n]: "
        read -r copy_sample
        if [ "$copy_sample" != "n" ] && [ "$copy_sample" != "N" ]; then
            cp "$PROJECT_DIR/data/input/sample.csv" "$PROJECT_DIR/data/input/data.csv"
            print_success "Copied sample.csv to data.csv"
        fi
    fi
    
    echo "Current CSV files in data/input/:"
    ls -la "$PROJECT_DIR/data/input/" 2>/dev/null || echo "  (directory empty or not found)"
    echo ""
    
    echo -n "Enter path to your CSV file (or press Enter to skip): "
    read -r csv_path
    
    if [ -n "$csv_path" ]; then
        if [ -f "$csv_path" ]; then
            filename=$(basename "$csv_path")
            cp "$csv_path" "$PROJECT_DIR/data/input/$filename"
            print_success "Copied $filename to data/input/"
            
            echo ""
            echo -n "Use this file as default input? [Y/n]: "
            read -r use_default
            if [ "$use_default" != "n" ] && [ "$use_default" != "N" ]; then
                if [ "$filename" != "data.csv" ]; then
                    cp "$csv_path" "$PROJECT_DIR/data/input/data.csv"
                    print_success "Set as data.csv"
                fi
            fi
        else
            print_error "File not found: $csv_path"
        fi
    fi
    
    echo ""
}

print_checklist() {
    print_header "Setup Checklist"
    echo ""
    
    echo -e "${YELLOW}Configuration:${NC}"
    echo "  [✓] .env - Database credentials updated"
    echo "  [✓] config/settings.yaml - Embedding & chunking settings"
    echo ""
    
    echo -e "${YELLOW}Data:${NC}"
    ls "$PROJECT_DIR/data/input/" 2>/dev/null | head -5 | while read -r f; do
        echo "  [✓] data/input/$f"
    done
    if [ -z "$(ls -A "$PROJECT_DIR/data/input/" 2>/dev/null)" ]; then
        echo "  [!] No CSV files in data/input/"
    fi
    echo ""
    
    echo -e "${YELLOW}Ready to start:${NC}"
    echo "  Run: docker-compose up -d --build"
    echo ""
    echo -e "${YELLOW}To ingest data:${NC}"
    echo "  docker exec rag-app python -m src.pipeline.run --input /app/data/input/data.csv"
    echo ""
    echo -e "${YELLOW}To query:${NC}"
    echo "  docker exec rag-app python -c \"from src.tools.rag_tools import query_rag; print(query_rag('your question'))\""
    echo ""
}

start_project() {
    print_header "Start Project?"
    echo ""
    
    echo -e "Type ${GREEN}start${NC} to build and start containers, or ${YELLOW}Enter${NC} to skip: "
    read -r start_cmd
    
    if [ "$start_cmd" = "start" ]; then
        echo ""
        print_info "Building and starting containers..."
        cd "$PROJECT_DIR"
        docker-compose up -d --build
        
        echo ""
        print_info "Waiting for services to be ready..."
        sleep 5
        
        echo ""
        docker-compose ps
        
        print_success "Project started!"
    else
        print_info "Skipping start. Run manually: cd $PROJECT_DIR && docker-compose up -d --build"
    fi
}

main() {
    check_prerequisites
    update_env
    update_settings
    copy_csv
    print_checklist
    start_project
    
    echo ""
    print_success "Setup complete!"
}

main "$@"
