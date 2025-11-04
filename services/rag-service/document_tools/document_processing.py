import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

import requests

# Добавляем родительскую директорию в PYTHONPATH для импорта модуля app
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import logging

from app.vectore_store.qdrant import QdrantVectorStoreManager
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class CustomOpenAICompatibleEmbeddings(Embeddings):
    def __init__(self, base_url: str, model: str, api_key: str = "not-needed"):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.embeddings_endpoint = f"{self.base_url}/embeddings"

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        response = requests.post(
            self.embeddings_endpoint,
            json={
                "input": texts,
                "model": self.model,
            },
            headers={"Content-Type": "application/json"},
        )
        response.raise_for_status()
        data = response.json()
        logger.info(f"Data: {data}")
        return [item["embedding"] for item in data["data"]]

    def embed_query(self, text: str) -> List[float]:
        return self.embed_documents([text])[0]


def get_embeddings():
    return CustomOpenAICompatibleEmbeddings(
        base_url="http://127.0.0.1:1234/v1",
        model="text-embedding-qwen3-embedding-0.6b",
        api_key="not-needed-for-local",
    )


def load_pdf(pdf_path: str) -> List[Document]:
    try:
        reader = PdfReader(pdf_path)
        documents = []
        pdf_name = Path(pdf_path).name

        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text()
            if text.strip():  # Игнорируем пустые страницы
                doc = Document(
                    page_content=text,
                    metadata={
                        "source": pdf_name,
                        "page": page_num,
                        "file_path": str(pdf_path),
                    },
                )
                documents.append(doc)
                logger.info(f"Loaded page {page_num} from {pdf_name}")

        logger.info(f"Successfully loaded {len(documents)} pages from {pdf_path}")
        return documents
    except Exception as e:
        logger.error(f"Failed to load PDF {pdf_path}: {e}")
        raise


def split_documents(
    documents: List[Document],
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> List[Document]:
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = text_splitter.split_documents(documents)
    logger.info(f"Split {len(documents)} documents into {len(chunks)} chunks")
    return chunks


def process_pdf(
    pdf_path: str,
    vector_store: QdrantVectorStoreManager,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    tags: Optional[List[str]] = None,
    additional_metadata: Optional[dict] = None,
) -> List[str]:
    logger.info(f"Processing PDF: {pdf_path}")

    documents = load_pdf(pdf_path)

    if not documents:
        logger.warning(f"No content extracted from {pdf_path}")
        return []

    chunks = split_documents(documents, chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    pdf_name = Path(pdf_path).name
    enriched_chunks = []
    for chunk in chunks:
        chunk_metadata = chunk.metadata.copy()
        if additional_metadata:
            chunk_metadata.update(additional_metadata)

        enriched_chunk = Document(
            page_content=chunk.page_content,
            metadata=chunk_metadata,
        )
        enriched_chunks.append(enriched_chunk)

    ids = vector_store.add_documents(
        documents=enriched_chunks,
        source=pdf_name,
        tags=tags,
        metadata=additional_metadata,
    )

    logger.info(f"Successfully processed {pdf_path}: added {len(ids)} chunks to vector store")
    return ids


def process_pdf_directory(
    directory_path: str,
    vector_store: QdrantVectorStoreManager,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    tags: Optional[List[str]] = None,
    additional_metadata: Optional[dict] = None,
) -> Dict[str, List[str]]:
    directory = Path(directory_path)
    pdf_files = list(directory.glob("*.pdf"))

    if not pdf_files:
        logger.warning(f"No PDF files found in {directory_path}")
        return {}

    results = {}
    for pdf_file in pdf_files:
        try:
            ids = process_pdf(
                pdf_path=str(pdf_file),
                vector_store=vector_store,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                tags=tags,
                additional_metadata=additional_metadata,
            )
            results[pdf_file.name] = ids
        except Exception as e:
            logger.error(f"Failed to process {pdf_file}: {e}")
            results[pdf_file.name] = []

    return results


# Пример использования
if __name__ == "__main__":
    embeddings = get_embeddings()
    vector_store = QdrantVectorStoreManager(
        qdrant_url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        embeddings=embeddings,
        vector_size=1024,
    )

    # Пример обработки одного PDF файла
    # process_pdf(
    #     pdf_path="/Users/nucyc/Workspaces/Sales-Assistant/NOTES/Оферта товарная.pdf",
    #     vector_store=vector_store,
    #     chunk_size=1000,
    #     chunk_overlap=200,
    #     tags=["sales", "manual"],
    #     additional_metadata={"language": "ru", "version": "1.0"},
    # )
    # print(vector_store.documents_store.list_documents())
    query = "При взаимодействии между Продавцом и Покупателем в Чате Продавец обязуется соблюдать следующие условия"
    # print(vector_store.search_documents(query))
    for doc in vector_store.search_documents_with_score(query):
        print("-" * 100)
        print(doc[0].page_content)
        print(doc[1])
        print("-" * 100)

    # Пример обработки всех PDF в директории
    # process_pdf_directory(
    #     directory_path="path/to/pdfs",
    #     vector_store=vector_store,
    #     chunk_size=1000,
    #     chunk_overlap=200,
    #     tags=["sales", "manual"],
    # )
