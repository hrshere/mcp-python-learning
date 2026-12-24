from importlib import import_module
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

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


def setup_ingestion(monkeypatch, tmp_path, pages):
    """Replace PDF extraction and external services with synthetic data."""
    pdf = tmp_path / "sample.pdf"
    pdf.touch()
    monkeypatch.setattr(ingest, "PDF_PATH", str(pdf))
    monkeypatch.setattr(ingest, "validate_vector_store_configuration", Mock())
    monkeypatch.setattr(ingest, "validate_embedding_configuration", Mock())
    reader = SimpleNamespace(pages=[SimpleNamespace(extract_text=Mock(return_value=text)) for text in pages])
    monkeypatch.setattr(ingest, "PdfReader", Mock(return_value=reader))
    embedder = Mock()
    embedder.embed.return_value = [0.1, 0.2, 0.3]
    store = Mock()
    monkeypatch.setattr(ingest, "get_embedding_provider", Mock(return_value=embedder))
    monkeypatch.setattr(ingest, "get_vector_dimension", Mock(return_value=3))
    monkeypatch.setattr(ingest, "get_vector_store", Mock(return_value=store))
    monkeypatch.setattr(ingest, "BATCH_SIZE", 2)
    return embedder, store, reader


def synthetic_pages(count):
    return [f"Synthetic page {i}: " + "example reference text " * 4 for i in range(1, count + 1)]


def test_ingestion_complete_uploads_full_and_final_batches(monkeypatch, tmp_path):
    """A complete run uploads every chunk with its source metadata."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(3))

    report = ingest.run_ingestion()

    assert report.status == "complete"
    assert (report.total_chunks, report.uploaded, report.embedding_failures, report.not_uploaded) == (3, 3, 0, 0)
    assert embedder.embed.call_count == 3
    batches = [call.args[0] for call in store.upsert.call_args_list]
    assert [len(batch) for batch in batches] == [2, 1]
    record = batches[0][0]
    assert record.id == "page_1_chunk_1"
    assert record.values == [0.1, 0.2, 0.3]
    assert record.metadata["page"] == 1
    assert record.metadata["text"] == synthetic_pages(1)[0].strip()
    assert record.metadata["source"] == "Harrison's Principles of Internal Medicine 20th Ed."


def test_ingestion_limits_pages_and_skips_short_or_empty_text(monkeypatch, tmp_path):
    """Only usable pages within the requested limit are embedded."""
    pages = [None, "short", *synthetic_pages(2)]
    embedder, store, reader = setup_ingestion(monkeypatch, tmp_path, pages)

    report = ingest.run_ingestion(max_pages=3)

    assert report.status == "complete"
    assert report.total_chunks == 1
    assert embedder.embed.call_count == 1
    assert store.upsert.call_args.args[0][0].id == "page_3_chunk_1"
    reader.pages[3].extract_text.assert_not_called()


def test_ingestion_partial_after_embedding_failure_flushes_remaining_batch(monkeypatch, tmp_path):
    """A final embedding failure must not discard earlier valid vectors."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(2))
    embedder.embed.side_effect = [[0.1, 0.2, 0.3], TimeoutError("simulated")]

    report = ingest.run_ingestion()

    assert report.status == "partial"
    assert (report.uploaded, report.embedding_failures, report.not_uploaded) == (1, 1, 0)
    assert store.upsert.call_args.args[0][0].id == "page_1_chunk_1"


@pytest.mark.parametrize("embedding", [None, [], [0.1], [0.1, float("nan"), 0.3]])
def test_ingestion_fails_when_embeddings_are_invalid(monkeypatch, tmp_path, embedding):
    """Invalid vectors are never uploaded."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(1))
    embedder.embed.return_value = embedding

    report = ingest.run_ingestion()

    assert report.status == "failed"
    assert report.embedding_failures == 1
    assert report.uploaded == 0
    store.upsert.assert_not_called()


def test_ingestion_fails_when_all_embeddings_raise(monkeypatch, tmp_path):
    """Provider errors cannot produce a successful ingestion."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(2))
    embedder.embed.side_effect = ConnectionError("simulated")

    report = ingest.run_ingestion()

    assert report.status == "failed"
    assert report.embedding_failures == 2
    store.upsert.assert_not_called()


@pytest.mark.parametrize("failure_batch, expected_uploaded, expected_unconfirmed, expected_remaining", [
    (1, 0, 2, 3),
    (2, 2, 2, 1),
    (3, 4, 1, 0),
])
def test_ingestion_reports_unconfirmed_uploads_and_stops(
    monkeypatch, tmp_path, failure_batch, expected_uploaded, expected_unconfirmed, expected_remaining
):
    """A failed request has an unknown server outcome and stops further uploads."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(5))
    store.upsert.side_effect = [None] * (failure_batch - 1) + [TimeoutError("simulated")]

    report = ingest.run_ingestion()

    assert report.status == ("partial" if expected_uploaded else "failed")
    assert report.uploaded == expected_uploaded
    assert report.unconfirmed_uploads == expected_unconfirmed
    assert report.not_uploaded == expected_remaining
    assert store.upsert.call_count == failure_batch
    assert embedder.embed.call_count == expected_uploaded + expected_unconfirmed
    assert "unconfirmed" in report.error


def test_ingestion_fails_without_usable_text(monkeypatch, tmp_path):
    """An empty extraction does not initialize or call external services."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, [None, "  "])

    report = ingest.run_ingestion()

    assert report.status == "failed"
    assert report.total_chunks == 0
    embedder.embed.assert_not_called()
    ingest.get_vector_store.assert_not_called()
    store.upsert.assert_not_called()


def test_ingestion_reports_pdf_extraction_failure(monkeypatch, tmp_path):
    """PDF errors are reported before attempting any uploads."""
    _, store, reader = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(1))
    reader.pages[0].extract_text.side_effect = ValueError("simulated")

    report = ingest.run_ingestion()

    assert report.status == "failed"
    assert "PDF processing failed" in report.error
    store.upsert.assert_not_called()


def test_ingestion_reports_provider_setup_failure(monkeypatch, tmp_path):
    """A failed provider setup leaves all extracted chunks unuploaded."""
    setup_ingestion(monkeypatch, tmp_path, synthetic_pages(2))
    ingest.get_vector_store.side_effect = ConnectionError("simulated")

    report = ingest.run_ingestion()

    assert report.status == "failed"
    assert report.not_uploaded == 2
    assert "Provider setup failed" in report.error


@pytest.mark.parametrize("max_pages", [0, -1])
def test_ingestion_rejects_nonpositive_page_limit(max_pages):
    """Invalid page limits are rejected before processing."""
    with pytest.raises(ValueError, match="max_pages"):
        ingest.run_ingestion(max_pages=max_pages)


def test_ingestion_selects_physical_page_range(monkeypatch, tmp_path):
    """A later batch uses original PDF page numbers and skips earlier pages."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(5))
    report = ingest.run_ingestion(start_page=3, max_pages=2)
    assert report.status == "complete"
    records = [record for call in store.upsert.call_args_list for record in call.args[0]]
    assert [record.id for record in records] == ["page_3_chunk_1", "page_4_chunk_1"]
    assert [record.metadata["page"] for record in records] == [3, 4]
    assert embedder.embed.call_count == 2


@pytest.mark.parametrize("start_page", [0, -1])
def test_ingestion_rejects_invalid_start_page(start_page):
    """Physical PDF page numbers must be positive."""
    with pytest.raises(ValueError, match="start_page"):
        ingest.run_ingestion(start_page=start_page)


def test_preview_range_does_not_contact_providers(monkeypatch, tmp_path):
    """Local extraction preserves IDs without creating external clients."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(3))
    chunks, pages = ingest._extract_chunks(2, 10)
    assert pages == 2
    assert [chunk["id"] for chunk in chunks] == ["page_2_chunk_1", "page_3_chunk_1"]
    embedder.embed.assert_not_called()
    store.upsert.assert_not_called()
    ingest.get_embedding_provider.assert_not_called()
    ingest.get_vector_store.assert_not_called()
    with pytest.raises(ValueError, match="exceeds"):
        ingest._extract_chunks(4, 1)


def test_checkpoint_rejects_changed_start_page(monkeypatch, tmp_path):
    """A checkpoint cannot be reused for a different page range."""
    setup_ingestion(monkeypatch, tmp_path, synthetic_pages(4))
    checkpoint = str(tmp_path / "batch.json")
    assert ingest.run_ingestion(start_page=1, max_pages=2, checkpoint_path=checkpoint).status == "complete"
    report = ingest.run_ingestion(start_page=3, max_pages=2, checkpoint_path=checkpoint)
    assert report.status == "failed"
    assert "Checkpoint" in report.error


def test_resume_reuses_vectors_after_unconfirmed_upload(monkeypatch, tmp_path):
    """Resume confirmed writes and replay cached vectors without paying to embed them again."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(5))
    checkpoint = tmp_path / "checkpoint.json"
    store.upsert.side_effect = [None, TimeoutError("unknown outcome")]

    first = ingest.run_ingestion(checkpoint_path=str(checkpoint))
    assert first.uploaded == 2
    assert first.unconfirmed_uploads == 2
    assert embedder.embed.call_count == 4
    saved = json.loads(checkpoint.read_text())
    assert len(saved["completed"]) == 2
    assert len(saved["pending"]) == 2

    embedder.embed.reset_mock()
    store.upsert.reset_mock(side_effect=True)
    second = ingest.run_ingestion(checkpoint_path=str(checkpoint))

    assert second.status == "complete"
    assert second.resumed == 2
    assert second.uploaded == 5
    assert embedder.embed.call_count == 1
    assert [record.id for record in store.upsert.call_args_list[0].args[0]] == [
        "page_3_chunk_1", "page_4_chunk_1"
    ]
    assert json.loads(checkpoint.read_text())["pending"] == {}


def test_resume_complete_run_makes_no_embedding_or_upload_calls(monkeypatch, tmp_path):
    """A completed checkpoint avoids repeating external operations."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(2))
    checkpoint = str(tmp_path / "checkpoint.json")
    assert ingest.run_ingestion(checkpoint_path=checkpoint).status == "complete"
    embedder.embed.reset_mock()
    store.upsert.reset_mock()

    report = ingest.run_ingestion(checkpoint_path=checkpoint)

    assert report.status == "complete"
    assert report.resumed == 2
    embedder.embed.assert_not_called()
    store.upsert.assert_not_called()
    ingest.get_embedding_provider.assert_called_once()
    ingest.get_vector_store.assert_called_once()


def test_resume_retries_failed_embeddings(monkeypatch, tmp_path):
    """Only confirmed or cached vectors are reused; failed embeddings are retried."""
    embedder, _, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(2))
    checkpoint = str(tmp_path / "checkpoint.json")
    embedder.embed.side_effect = [TimeoutError(), [0.1, 0.2, 0.3]]
    assert ingest.run_ingestion(checkpoint_path=checkpoint).status == "partial"
    embedder.embed.reset_mock(side_effect=True)

    report = ingest.run_ingestion(checkpoint_path=checkpoint)

    assert report.status == "complete"
    assert report.resumed == 1
    embedder.embed.assert_called_once()


def test_resume_rejects_changed_configuration(monkeypatch, tmp_path):
    """Never skip writes when the destination or embedding configuration changes."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(1))
    checkpoint = str(tmp_path / "checkpoint.json")
    assert ingest.run_ingestion(checkpoint_path=checkpoint).status == "complete"
    embedder.embed.reset_mock()
    store.upsert.reset_mock()
    monkeypatch.setenv("AI_INDEX_NAME", "different-index")

    report = ingest.run_ingestion(checkpoint_path=checkpoint)

    assert report.status == "failed"
    assert "Checkpoint" in report.error
    embedder.embed.assert_not_called()
    store.upsert.assert_not_called()


def test_resume_rejects_changed_content(monkeypatch, tmp_path):
    """A changed source cannot reuse the old checkpoint."""
    embedder, _, reader = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(1))
    checkpoint = str(tmp_path / "checkpoint.json")
    assert ingest.run_ingestion(checkpoint_path=checkpoint).status == "complete"
    embedder.embed.reset_mock()
    reader.pages[0].extract_text.return_value = "Changed synthetic source " * 5

    report = ingest.run_ingestion(checkpoint_path=checkpoint)

    assert report.status == "failed"
    embedder.embed.assert_not_called()


def test_resume_rejects_corrupt_checkpoint(monkeypatch, tmp_path):
    """An unreadable checkpoint must not silently restart expensive work."""
    embedder, store, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(1))
    checkpoint = tmp_path / "checkpoint.json"
    checkpoint.write_text("{broken", encoding="utf-8")

    report = ingest.run_ingestion(checkpoint_path=str(checkpoint))

    assert report.status == "failed"
    embedder.embed.assert_not_called()
    store.upsert.assert_not_called()


def test_embedding_budget_stops_and_resumes(monkeypatch, tmp_path):
    """The per-run embedding limit saves progress and resumes without repeating calls."""
    embedder, _, _ = setup_ingestion(monkeypatch, tmp_path, synthetic_pages(5))
    checkpoint = str(tmp_path / "checkpoint.json")

    first = ingest.run_ingestion(checkpoint_path=checkpoint, max_embeddings=3)

    assert first.status == "partial"
    assert first.uploaded == 3
    assert "limit reached" in first.error
    assert embedder.embed.call_count == 3
    embedder.embed.reset_mock()

    second = ingest.run_ingestion(checkpoint_path=checkpoint, max_embeddings=3)

    assert second.status == "complete"
    assert second.resumed == 3
    assert embedder.embed.call_count == 2


@pytest.mark.parametrize("limit", [0, -1])
def test_embedding_budget_must_be_positive(limit):
    with pytest.raises(ValueError, match="max_embeddings"):
        ingest.run_ingestion(max_embeddings=limit)
