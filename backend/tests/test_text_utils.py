from app.utils.text_utils import chunk_text, extract_dates, normalize_date


def test_chunk_text_produces_multiple_chunks() -> None:
    text = "A" * 20000
    chunks = chunk_text(text, chunk_size=4000, overlap=250)
    assert len(chunks) > 1
    assert all(chunk for chunk in chunks)


def test_extract_dates_detects_common_formats() -> None:
    sample = "Invoice date 2026-04-12 and due date 15/05/2026"
    dates = extract_dates(sample)
    assert "2026-04-12" in dates
    assert "15/05/2026" in dates


def test_normalize_date() -> None:
    assert normalize_date("15/05/2026") == "2026-05-15"
