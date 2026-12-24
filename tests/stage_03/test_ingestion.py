import pytest
from importlib import import_module

ingest = import_module("03_rag_pipeline.ingest_harrison")

def test_ingestion_exits_when_gemini_key_missing(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("PINECONE_API_KEY", "test-key")
    with pytest.raises(SystemExit) as e:
        ingest.run_ingestion()
    assert e.value.code == 1

def test_ingestion_exits_when_pinecone_key_missing(monkeypatch):
    monkeypatch.delenv("PINECONE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    with pytest.raises(SystemExit) as e:
        ingest.run_ingestion()
    assert e.value.code == 1

def test_ingestion_exits_when_pdf_missing(monkeypatch, tmp_path):
    monkeypatch.setenv("PINECONE_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(ingest, "PDF_PATH", str(tmp_path / "missing.pdf"))
    with pytest.raises(SystemExit) as e:
        ingest.run_ingestion()
    assert e.value.code == 1

        