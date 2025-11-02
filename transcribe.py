"""Wrapper para uso do Faster-Whisper dentro da aplicação."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable, List, Optional

from faster_whisper import WhisperModel

from utils import Segment

logger = logging.getLogger(__name__)


def transcribe_file(
    audio_path: Path,
    model_size: str = "small",
    language: Optional[str] = None,
    force_language: bool = False,
    progress_callback: Optional[Callable[[str], None]] = None,
    cancel_checker: Optional[Callable[[], bool]] = None,
) -> List[Segment]:
    """Transcreve um arquivo de áudio com Faster-Whisper."""
    if progress_callback:
        progress_callback("Carregando modelo Faster-Whisper...")

    try:
        whisper_model = WhisperModel(model_size, device="auto", compute_type="float16")
    except Exception:  # noqa: BLE001
        logger.warning("Falha ao carregar modelo com float16, tentando CPU full precision.")
        whisper_model = WhisperModel(model_size, device="cpu", compute_type="int8")

    if progress_callback:
        progress_callback("Iniciando transcrição...")

    segments: List[Segment] = []

    options = {
        "beam_size": 5,
        "best_of": 5,
    }
    if language:
        options["language"] = language
        options["task"] = "transcribe"
        if force_language:
            options["temperature"] = 0.0

    generator, info = whisper_model.transcribe(
        str(audio_path),
        **options,
    )
    logger.info("Idioma detectado: %s", info.language)

    for segment in generator:
        if cancel_checker and cancel_checker():
            raise KeyboardInterrupt("Transcrição cancelada pelo usuário.")
        start = float(segment.start)
        end = float(segment.end)
        text = segment.text.strip()
        segments.append((start, end, text))
        if progress_callback:
            progress_callback(f"Processando segmento {len(segments)}...")

    if progress_callback:
        progress_callback("Transcrição concluída.")

    return segments


__all__ = ["transcribe_file"]
