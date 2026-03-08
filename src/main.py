from tools.rag_tools import mcp
from config import app_config
import logging

logging.basicConfig(
    level=app_config.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

logger.info("RAG MCP Server starting...")

if __name__ == "__main__":
    mcp.run(transport="http")
