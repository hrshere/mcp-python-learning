import pytest
from importlib import import_module
from pathlib import Path
import subprocess
import sys

ingest = import_module("03_rag_pipeline.ingest_harrison")

def test_overlap_equal_to_chunk_size():
    """Reject overlap that would prevent the window from advancing."""
    #Arrange
    text = "abcdef"
    chunk_size = overlap = 6

    #Act & Assert
    with pytest.raises(ValueError) as e:
        ingest.chunk_text(text, chunk_size, overlap)
    assert "overlap" in str(e.value)

def test_empty_text_returns_empty_list():
    """Return no chunks for empty input."""
    #Arrange
    text = ""
    chunk_size = 300
    overlap = 50

    #Act & Assert
    assert ingest.chunk_text(text, chunk_size, overlap) == []

def test_shorter_text_than_chunk_size_returns_one_chunk():
    """Keep short text in one chunk."""
    #Arrange
    text = "short text"
    chunk_size = 30
    overlap = 5

    #Act
    result = ingest.chunk_text(text, chunk_size, overlap)

    #Assert
    assert len(result) == 1
    assert result[0] == text

def test_overlapping_chunks():
    """Keep the requested overlap without a redundant final chunk."""
    #Arrange
    text = "abcdefghij"
    chunk_size = 6
    overlap = 2

    #Act
    result = ingest.chunk_text(text, chunk_size, overlap)

    #Assert
    assert result == ["abcdef", "efghij"]

def test_overlap_negative():
    """Reject negative overlap, which would skip characters."""
    #Arrange
    text = "abcdef"
    chunk_size  = 6
    overlap = -2

    #Act & Assert
    with pytest.raises(ValueError) as e:
        ingest.chunk_text(text, chunk_size, overlap)
    assert "overlap" in str(e.value)

def test_zero_overlap():
    """Split text without repeating characters when overlap is zero."""
    #Arrange
    text = "abcdefghij"
    chunk_size = 6
    overlap = 0

    #Act
    result = ingest.chunk_text(text, chunk_size, overlap)

    #Assert
    assert result == ["abcdef", "ghij"]


@pytest.mark.parametrize("chunk_size", [0, -1])
def test_nonpositive_chunk_size_is_rejected(chunk_size):
    """Reject zero and negative sizes with a size-specific error."""
    with pytest.raises(ValueError, match="chunk_size"):
        ingest.chunk_text("abcdef", chunk_size=chunk_size, overlap=0)


def test_overlap_greater_than_chunk_size_is_rejected():
    """Reject overlap that would move the window backward."""
    with pytest.raises(ValueError, match="overlap"):
        ingest.chunk_text("abcdef", chunk_size=6, overlap=8)


def test_text_exactly_one_chunk_long():
    """Stop after one full chunk even when overlap is enabled."""
    assert ingest.chunk_text("abcdef", chunk_size=6, overlap=2) == ["abcdef"]


def test_whitespace_window_is_skipped():
    """Skip blank windows and still reach later text without hanging."""
    # Run in a child process so a future infinite loop cannot hang pytest.
    script = (
        "from importlib import import_module; "
        "chunk = import_module('03_rag_pipeline.ingest_harrison').chunk_text; "
        "assert chunk('    abcdef', chunk_size=4, overlap=0) == ['abcd', 'ef']; "
        "assert chunk('    ', chunk_size=4, overlap=0) == []"
    )
    subprocess.run(
        [sys.executable, "-c", script],
        cwd=Path(__file__).resolve().parents[2],
        timeout=10,
        check=True,
    )
