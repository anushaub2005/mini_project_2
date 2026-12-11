"""End-to-end backend API & RAG pipeline verification tests."""

import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from docx import Document as DocxDocument
from fastapi.testclient import TestClient


def make_sample_pdf_bytes(text: str = "Quarterly revenue reached 12.5 million dollars in Q3.") -> bytes:
    """Create a minimal valid single-page PDF with extractable text."""
    stream_content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_content)} >>\nstream\n".encode("latin-1")
        + stream_content
        + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]
    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))
    buf.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return buf.getvalue()


def make_sample_docx_bytes(text: str = "Project Apollo launches on December 15, 2026.") -> bytes:
    doc = DocxDocument()
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


class TestRagBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp_dir = tempfile.TemporaryDirectory()
        root = Path(cls.tmp_dir.name)
        os.environ["DATABASE_PATH"] = str(root / "test.db")
        os.environ["UPLOAD_DIR"] = str(root / "uploads")
        os.environ["VECTOR_STORE_DIR"] = str(root / "vector_store")
        os.environ["GEMINI_API_KEY"] = ""
        os.environ["HF_HUB_OFFLINE"] = "1"

        from app.config import get_settings
        import app.rag.vector_store as vs
        vs._store_instance = None
        get_settings.cache_clear()

        from app.main import app
        cls.client_cm = TestClient(app)
        cls.client = cls.client_cm.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_cm.__exit__(None, None, None)
        cls.tmp_dir.cleanup()

    def test_01_health_and_initial_analytics(self):
        resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertFalse(data["llm_configured"])
        self.assertEqual(data["llm_status"], "missing")
        self.assertIn("GEMINI_API_KEY", data["llm_message"])
        self.assertEqual(data["vector_count"], 0)

        analytics = self.client.get("/api/analytics")
        self.assertEqual(analytics.status_code, 200)
        self.assertEqual(analytics.json()["total_documents"], 0)

    def test_02_upload_txt_docx_pdf_and_validation(self):
        pdf_bytes = make_sample_pdf_bytes()
        docx_bytes = make_sample_docx_bytes()
        txt_bytes = b"The primary database is SQLite and vectors are stored in FAISS."

        resp = self.client.post(
            "/api/documents/upload",
            files=[
                ("files", ("report.pdf", pdf_bytes, "application/pdf")),
                ("files", ("apollo.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
                ("files", ("architecture.txt", txt_bytes, "text/plain")),
                ("files", ("bad.exe", b"mz", "application/octet-stream")),
                ("files", ("empty.txt", b"", "text/plain")),
            ],
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["uploaded_count"], 3)
        self.assertEqual(body["failed_count"], 2)

        # Duplicate upload check
        dup_resp = self.client.post(
            "/api/documents/upload",
            files=[("files", ("architecture_copy.txt", txt_bytes, "text/plain"))],
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertEqual(dup_resp.json()["failed_count"], 1)
        self.assertIn("Duplicate", dup_resp.json()["results"][0]["message"])

        # List & get single
        docs = self.client.get("/api/documents").json()
        self.assertEqual(len(docs), 3)
        doc_id = docs[0]["id"]
        single = self.client.get(f"/api/documents/{doc_id}")
        self.assertEqual(single.status_code, 200)
        self.assertEqual(single.json()["processing_status"], "completed")

        # Health vector count > 0
        health = self.client.get("/api/health").json()
        self.assertGreaterEqual(health["vector_count"], 3)

    def test_03_chat_requires_api_key_when_missing(self):
        resp = self.client.post("/api/chat/ask", json={"question": "What is Q3 revenue?"})
        self.assertEqual(resp.status_code, 503)
        self.assertIn("GEMINI_API_KEY", resp.json()["detail"])

    def test_03b_invalid_api_key_returns_clear_error(self):
        from app.config import get_settings

        with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaInvalidKeyForTest"}):
            get_settings.cache_clear()
            with patch("app.rag.llm.genai.Client") as mock_client_cls:
                mock_client_cls.return_value.models.get.side_effect = Exception(
                    "400 INVALID_ARGUMENT: API_KEY_INVALID"
                )
                health = self.client.get("/api/health").json()
                self.assertFalse(health["llm_configured"])
                self.assertEqual(health["llm_status"], "invalid_key")
                self.assertIn("Invalid Gemini API key", health["llm_message"])

                mock_client_cls.return_value.models.generate_content.side_effect = Exception(
                    "400 INVALID_ARGUMENT: API_KEY_INVALID"
                )
                chat_resp = self.client.post("/api/chat/ask", json={"question": "What is Q3 revenue?"})
                self.assertEqual(chat_resp.status_code, 401)
                self.assertIn("Invalid Gemini API key", chat_resp.json()["detail"])
            get_settings.cache_clear()

    def test_04_rag_retrieval_and_chat_with_mocked_llm(self):
        from app.config import get_settings

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key-for-mock"}):
            get_settings.cache_clear()
            with patch("app.services.rag_service.generate_rag_answer") as mock_llm:
                mock_llm.return_value = "Quarterly revenue reached 12.5 million dollars in Q3 [report.pdf, Page 1]."
                resp = self.client.post("/api/chat/ask", json={"question": "What was the Q3 revenue?"})

            get_settings.cache_clear()

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("12.5 million", data["ai_answer"])
        self.assertGreater(len(data["sources"]), 0)
        source_names = [s["document_name"] for s in data["sources"]]
        self.assertIn("report.pdf", source_names)

        # History & Analytics updated
        hist = self.client.get("/api/chat/history").json()
        self.assertEqual(len(hist), 1)
        analytics = self.client.get("/api/analytics").json()
        self.assertEqual(analytics["total_questions"], 1)
        self.assertGreater(len(analytics["top_queried_documents"]), 0)

        # Clear history
        clr = self.client.delete("/api/chat/history")
        self.assertEqual(clr.status_code, 200)
        self.assertEqual(self.client.get("/api/chat/history").json(), [])

    def test_05_delete_documents_cleans_vectors(self):
        docs = self.client.get("/api/documents").json()
        for doc in docs:
            del_resp = self.client.delete(f"/api/documents/{doc['id']}")
            self.assertEqual(del_resp.status_code, 200)

        self.assertEqual(self.client.get("/api/documents").json(), [])
        self.assertEqual(self.client.get("/api/health").json()["vector_count"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
