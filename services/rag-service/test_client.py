import os
import sys
from pathlib import Path

import grpc

os.environ["PYTHONIOENCODING"] = "utf-8"

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Добавляем путь к proto файлам
project_root = Path(__file__).parent.parent.parent
proto_gen_path = project_root / "api" / "gen" / "py"
if str(proto_gen_path) not in sys.path:
    sys.path.insert(0, str(proto_gen_path))

from assistant.v1.rag import rag_service_pb2, rag_service_pb2_grpc


def main():
    server_address = "localhost:50052"
    channel = grpc.insecure_channel(server_address)
    stub = rag_service_pb2_grpc.RAGServiceStub(channel)

    print("RAG клиент. Введите 'exit' для выхода.\n")

    while True:
        try:
            query = input("Вопрос: ").strip()
            if query.lower() in ["exit", "quit", "q"]:
                break

            if not query:
                continue

            request = rag_service_pb2.GenerateAnswerRequest(query=query, top_k=5)

            print("Ответ: ", end="", flush=True)
            for response in stub.GenerateAnswer(request):
                if response.HasField("chunk"):
                    chunk = response.chunk
                    print(chunk, end="", flush=True)
            print("\n")

        except KeyboardInterrupt:
            print("\n\nВыход...")
            break
        except grpc.RpcError as e:
            print(f"\nОшибка: {e.details()}")
        except Exception as e:
            print(f"\nОшибка: {e}")

    channel.close()


if __name__ == "__main__":
    main()
