import sys
from pathlib import Path

from dotenv import load_dotenv

project_root = Path(__file__).parent.parent.parent.parent
proto_gen_path = project_root / "api" / "gen" / "py"

if str(proto_gen_path) not in sys.path:
    sys.path.insert(0, str(proto_gen_path))
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from .config import Config
from .grpc.server import start_grpc_server
from .logging.logger import setup_logging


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

    start_grpc_server(config)


if __name__ == "__main__":
    main()
