import asyncio
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

app_dir = Path(__file__).parent.parent  # /app or services/agent-service
docker_proto_path = app_dir / "api" / "gen" / "py"
project_proto_path = app_dir.parent.parent / "api" / "gen" / "py"


for proto_path in [docker_proto_path, project_proto_path]:
    if proto_path.exists():
        proto_path_str = str(proto_path)
        if proto_path_str not in sys.path:
            sys.path.insert(0, proto_path_str)
        break

from .config import Config
from .grpc.server import start_grpc_server
from .logger import setup_logging

logger = logging.getLogger(__name__)


def main():
    env_paths = [
        Path(__file__).parent.parent.parent / ".env",
        Path(__file__).parent.parent.parent.parent / ".env",
    ]
    for env_path in env_paths:
        if env_path.exists():
            load_dotenv(env_path)
            break
    else:
        load_dotenv()

    setup_logging()

    config = Config.from_env()

    if not config.llm.api_key:
        raise ValueError("LLM_API_KEY environment variable is required")
    if not config.embeddings.api_key:
        raise ValueError("EMBEDDINGS_API_KEY environment variable is required")
    if config.wb.enabled and not config.wb.api_token:
        raise ValueError("WB_API_TOKEN environment variable is required when WB_NEWS_TOOL_ENABLED=true")
    if config.wb_analytics.enabled and not config.wb_analytics.analytics_api_token:
        raise ValueError(
            "WB_ANALYTICS_API_TOKEN is required when WB_ANALYTICS_TOOL_ENABLED=true"
        )

    logger.info("Starting gRPC server...")
    asyncio.run(start_grpc_server(config))


if __name__ == "__main__":
    main()
