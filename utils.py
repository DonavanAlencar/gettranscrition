"""Funções utilitárias para manipulação de textos e arquivos de saída."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Sequence, Tuple

Segment = Tuple[float, float, str]


def sanitize_filename(name: str) -> str:
    """Sanitiza um nome removendo caracteres inválidos para nomes de arquivos."""
    sanitized = re.sub(r"[\\/:*?\"<>|]", "_", name)
    sanitized = re.sub(r"\s+", " ", sanitized).strip()
    return sanitized or "saida"


def format_timestamp_srt(seconds: float) -> str:
    """Formata segundos para o padrão de timestamp SRT."""
    if seconds < 0:
        seconds = 0.0
    total_ms = int(round(seconds * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def write_txt(path: Path, content: str) -> None:
    """Escreve o conteúdo de texto no caminho especificado."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_srt(path: Path, segments: Sequence[Segment]) -> None:
    """Escreve um arquivo .srt com base em segmentos de transcrição."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for index, segment in enumerate(segments, start=1):
        start, end, text = segment
        start_ts = format_timestamp_srt(start)
        end_ts = format_timestamp_srt(end)
        lines.extend(
            [
                str(index),
                f"{start_ts} --> {end_ts}",
                text.strip(),
                "",
            ]
        )
    path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")


__all__ = [
    "Segment",
    "sanitize_filename",
    "format_timestamp_srt",
    "write_txt",
    "write_srt",
]
