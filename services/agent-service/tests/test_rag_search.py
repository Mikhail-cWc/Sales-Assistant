import json
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from langchain_core.documents import Document

from app.agent.tools.rag_search import create_rag_search_tool


def _make_doc(source: str, section_title: str, content: str) -> Document:
    return Document(
        page_content=content,
        metadata={"source": source, "section_title": section_title},
    )


def _make_retriever(docs_with_scores: list) -> MagicMock:
    retriever = MagicMock()
    retriever.retrieve = AsyncMock(return_value=docs_with_scores)
    return retriever


class TestRagSearchJsonOutput(unittest.IsolatedAsyncioTestCase):
    def _make_tool(self, docs_with_scores):
        retriever = _make_retriever(docs_with_scores)
        return create_rag_search_tool(
            retriever=retriever,
            default_top_k=5,
            score_threshold=0.0,
            relative_threshold=None,
            score_drop_threshold=None,
        )

    async def test_returns_json_string(self):
        doc = _make_doc("some-article", "Раздел 1", "Содержание")
        tool = self._make_tool([(doc, 0.9)])
        result = await tool.ainvoke({"query": "тест"})
        self.assertIsInstance(result, str)
        json.loads(result)

    async def test_ok_status_when_docs_found(self):
        doc = _make_doc("some-article", "Раздел 1", "Содержание")
        tool = self._make_tool([(doc, 0.9)])
        result = json.loads(await tool.ainvoke({"query": "тест"}))
        self.assertEqual(result["status"], "ok")

    async def test_document_fields_present(self):
        doc = _make_doc("fbs-orders", "Обработка заказов", "Шаг 1: получите заказ")
        tool = self._make_tool([(doc, 0.85)])
        result = json.loads(await tool.ainvoke({"query": "FBS"}))
        self.assertEqual(result["count"], 1)
        self.assertEqual(len(result["documents"]), 1)
        d = result["documents"][0]
        self.assertEqual(d["index"], 1)
        self.assertEqual(d["source"], "fbs-orders")
        self.assertEqual(d["section_title"], "Обработка заказов")
        self.assertIn("Шаг 1", d["content"])

    async def test_not_found_status_when_no_docs(self):
        tool = self._make_tool([])
        result = json.loads(await tool.ainvoke({"query": "несуществующий запрос"}))
        self.assertEqual(result["status"], "not_found")
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["documents"], [])

    async def test_multiple_documents(self):
        docs = [
            (_make_doc(f"article-{i}", f"Раздел {i}", f"Текст {i}"), 0.9 - i * 0.05)
            for i in range(3)
        ]
        tool = self._make_tool(docs)
        result = json.loads(await tool.ainvoke({"query": "тест"}))
        self.assertEqual(result["count"], 3)
        self.assertEqual(len(result["documents"]), 3)
        for i, d in enumerate(result["documents"]):
            self.assertEqual(d["index"], i + 1)

    async def test_error_status_on_exception(self):
        retriever = MagicMock()
        retriever.retrieve = AsyncMock(side_effect=RuntimeError("vector store down"))
        tool = create_rag_search_tool(retriever=retriever, default_top_k=5, score_threshold=0.0)
        result = json.loads(await tool.ainvoke({"query": "тест"}))
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["count"], 0)
        self.assertIn("vector store down", result["summary"])

    async def test_summary_field_present(self):
        doc = _make_doc("art", "Sec", "Content")
        tool = self._make_tool([(doc, 0.9)])
        result = json.loads(await tool.ainvoke({"query": "тест"}))
        self.assertIn("summary", result)
        self.assertIsInstance(result["summary"], str)
