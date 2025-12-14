import asyncio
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
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def get_embeddings():
    return OpenAICompatibleEmbeddings(
        api_key="-",
        model="baai/bge-m3",
        base_url="https://openrouter.ai/api/v1",
    )


async def process_article(article, vector_store, embeddings):
    try:
        article["contentValue"] = json.loads(article["contentValue"])
        blocks = parse_document(article)
        chunks = generate_chunks(blocks)
        chunks_final = build_final_chunks(chunks, 512)

        documents = []
        for chunk in chunks_final[::-1]:
            doc_metadata = {
                "id": chunk["id"],
                "section_title": chunk["section_title"],
                "chunk_index": chunk["chunk_index"],
                "source": chunk["source"],
                "source_url": chunk["source_url"],
                "tags": chunk["tags"],
                "links": json.dumps(chunk["links"], ensure_ascii=False),
                **chunk["metadata"],  # language, updatedAt, createdAt
            }
            doc = Document(page_content=chunk["text"], metadata=doc_metadata)
            documents.append(doc)

        if documents:
            await vector_store.add_documents(documents, embeddings)
            logger.info(
                f"Added {len(documents)} documents from article '{article.get('slug', 'unknown')}'"
            )
    except Exception as e:
        logger.error(f"Error processing article '{article.get('slug', 'unknown')}': {e}")


async def process_articles_batch(articles_batch, vector_store, embeddings, batch_num):
    logger.info(f"Processing batch {batch_num} with {len(articles_batch)} articles")

    for i, article in enumerate(articles_batch):
        await process_article(article, vector_store, embeddings)
        logger.info(f"Batch {batch_num}: processed article {i+1}/{len(articles_batch)}")

        if i < len(articles_batch) - 1:
            await asyncio.sleep(0.5)

    logger.info(f"Completed batch {batch_num}")


async def main():
    embeddings = get_embeddings()
    vector_store = QdrantVectorStoreManager(
        qdrant_url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        embeddings=embeddings,
        vector_size=1024,
    )
    content = json.load(
        open("/Users/nucyc/Workspaces/Sales-Assistant/NOTES/articles_with_content.json")
    )

    batch_size = 5  # Максимум 3 статьи обрабатываются одновременно
    batches = []

    for i in range(0, len(content), batch_size):
        batch = content[i : i + batch_size]
        batches.append(batch)

    logger.info(
        f"Processing {len(content)} articles in {len(batches)} batches of max {batch_size} articles each"
    )

    semaphore = asyncio.Semaphore(2)  # Максимум 2 пакета одновременно

    async def process_batch_with_semaphore(batch, batch_num):
        async with semaphore:
            await process_articles_batch(batch, vector_store, embeddings, batch_num)

    tasks = []
    for i, batch in enumerate(batches):
        task = process_batch_with_semaphore(batch, i + 1)
        tasks.append(task)

    await asyncio.gather(*tasks)
    logger.info(f"Finished processing all {len(content)} articles")


if __name__ == "__main__":
    # embeddings = get_embeddings()
    # vector_store = QdrantVectorStoreManager(
    #     qdrant_url=os.getenv("QDRANT_URL", "http://localhost:6333"),
    #     embeddings=embeddings,
    #     vector_size=1024,
    # )
    asyncio.run(main())
