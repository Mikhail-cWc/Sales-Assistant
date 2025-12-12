import os
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import json
import logging

from app.embeddings import OpenAICompatibleEmbeddings
from app.vectore_store.qdrant import QdrantVectorStoreManager
from generate_chunks import build_final_chunks, generate_chunks
from langchain_core.documents import Document
from parse_json import parse_document

logging.basicConfig(
    level=logging.INFO,  # или logging.DEBUG для более детального вывода
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def get_embeddings():
    return OpenAICompatibleEmbeddings(
        api_key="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",
        model="baai/bge-m3",
        base_url="https://openrouter.ai/api/v1",
    )


# Пример использования
if __name__ == "__main__":
    embeddings = get_embeddings()
    vector_store = QdrantVectorStoreManager(
        qdrant_url=os.getenv("QDRANT_URL", "http://localhost:4000"),
        embeddings=embeddings,
        vector_size=1024,
    )
    content = json.load(open("NOTES/articles_with_content.json"))

    for article in content:
        article["contentValue"] = json.loads(article["contentValue"])
        # print(article["contentValue"]["reachEditorState"]["root"].keys())
        blocks = parse_document(article)
        chunks = generate_chunks(blocks)
        chunks_final = build_final_chunks(chunks, 1512)

        # Преобразуем новую структуру чанков в Document объекты
        documents = []
        skipped_count = 0
        for chunk in chunks_final[::-1]:
            # Проверяем существование чанка в Qdrant
            if vector_store.chunk_exists(
                section_title=chunk["section_title"],
                chunk_index=chunk["chunk_index"],
            ):
                skipped_count += 1
                logger.debug(
                    f"Skipping existing chunk: section_title='{chunk['section_title']}', "
                    f"chunk_index={chunk['chunk_index']}"
                )
                continue

            doc_metadata = {
                "id": chunk["id"],
                "section_title": chunk["section_title"],
                "chunk_index": chunk["chunk_index"],
                "source": chunk["source"],
                "source_url": chunk["source_url"],
                "tags": chunk["tags"],
                "links": json.dumps(chunk["links"], ensure_ascii=False),  # Сериализуем для Qdrant
                **chunk["metadata"],  # language, updatedAt, createdAt
            }
            doc = Document(page_content=chunk["text"], metadata=doc_metadata)
            documents.append(doc)

        if documents:
            vector_store.add_documents(documents, embeddings)
            logger.info(
                f"Added {len(documents)} documents from article '{article.get('slug', 'unknown')}' "
                f"(skipped {skipped_count} existing chunks)"
            )
        elif skipped_count > 0:
            logger.info(
                f"All chunks from article '{article.get('slug', 'unknown')}' already exist "
                f"(skipped {skipped_count} chunks)"
            )

    # result = vector_store.client.scroll(
    #     collection_name="documents",
    #     limit=5,
    #     with_payload=True,
    #     with_vectors=False,  # Не показывать векторы (они большие)
    # )
    print(vector_store.client.count(collection_name="documents"))

    # dataset = json.load(open("NOTES/dataset.json"))
    # retriever_answers = []
    # for item in dataset:
    #     query = item["query"]
    #     documents = vector_store.search_documents(
    #         query, k=14, return_scores=True, filter={"source": item["source_tag"]}
    #     )
    #     relevant_story = {
    #         "query": item["query"],
    #         "source_tag": item["source_tag"],
    #         "relevant_chunks": [],
    #     }
    #     for doc in documents:
    #         relevant_story["relevant_chunks"].append(
    #             {
    #                 "page_content": doc[0].page_content,
    #                 "metadata": doc[0].metadata,
    #                 "score": doc[1],
    #             }
    #         )
    #     retriever_answers.append(relevant_story)

    # json.dump(retriever_answers, open("NOTES/retriever_answers.json", "w"), ensure_ascii=False)
    # query = "Где посмотреть отмененные заказы?"
    # documents = vector_store.search_documents(
    #     query, k=14, return_scores=True, filter={"source": "order-cancelling"}
    # )
    # for doc in documents:
    #     print("-" * 100)
    #     print(doc[0].page_content)
    #     print(doc[1])
    #     # print(doc[0].metadata)
    #     print("-" * 100)
    # print(vector_store.client.delete_collection(collection_name="documents"))
    # print(documents)
    # print(vector_store.client.count(collection_name="documents"))
    # print(documents)
    # for doc in vector_store.search_documents_with_score(query):
    #     print("-" * 100)
    #     print(doc[0].page_content)
    #     print(doc[1])
    #     print("-" * 100)
