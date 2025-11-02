"""Testes unitários para funções utilitárias."""

from pathlib import Path
import sys

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1]))

from utils import format_timestamp_srt, sanitize_filename, write_srt  # noqa: E402


def test_extract_video_id_valid():
    from yt_utils import extract_video_id

    assert extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_extract_video_id_invalid():
    from yt_utils import extract_video_id

    with pytest.raises(ValueError):
        extract_video_id("")
    with pytest.raises(ValueError):
        extract_video_id("https://example.com/video")


def test_format_timestamp_srt():
    assert format_timestamp_srt(0) == "00:00:00,000"
    assert format_timestamp_srt(1.23) == "00:00:01,230"
    assert format_timestamp_srt(3661.9) == "01:01:01,900"


def test_sanitize_filename():
    assert sanitize_filename("Video: teste/123") == "Video_ teste_123"
    assert sanitize_filename("   ") == "saida"


def test_write_srt(tmp_path: Path):
    segments = [
        (0.0, 1.0, "Olá"),
        (1.0, 2.5, "Mundo"),
    ]
    srt_path = tmp_path / "arquivo.srt"
    write_srt(srt_path, segments)
    content = srt_path.read_text(encoding="utf-8").strip().splitlines()
    assert "1" in content
    assert "00:00:00,000 --> 00:00:01,000" in content
    assert "Olá" in content
