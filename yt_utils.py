"""Utilitários de integração com o YouTube."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, List, Optional

try:  # pragma: no cover - dependências opcionais
    from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled
    from youtube_transcript_api._errors import NoTranscriptFound, VideoUnavailable
except ImportError:  # pragma: no cover
    YouTubeTranscriptApi = None  # type: ignore[assignment]
    TranscriptsDisabled = VideoUnavailable = NoTranscriptFound = None  # type: ignore[assignment]

try:  # pragma: no cover - dependências opcionais
    from yt_dlp import YoutubeDL
except ImportError:  # pragma: no cover
    YoutubeDL = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

YDL_OPTIONS = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "quiet": True,
    "no_warnings": True,
    "ignoreerrors": False,
    "outtmpl": "%(id)s.%(ext)s",
    "postprocessors": [
        {
            "key": "FFmpegExtractAudio",
            "preferredcodec": "m4a",
            "preferredquality": "192",
        }
    ],
}


@dataclass
class DownloadResult:
    """Representa os metadados retornados após o download de áudio."""

    audio_path: Path
    title: str
    duration: Optional[float]


def extract_video_id(url_or_id: str) -> str:
    """Extrai o ID do vídeo a partir de uma URL ou retorna o ID fornecido."""
    url_or_id = url_or_id.strip()
    if not url_or_id:
        raise ValueError("Informe uma URL ou ID de vídeo válido.")

    patterns = [
        r"(?:v=|\/)([0-9A-Za-z_-]{11})(?:[&?\s]|$)",
        r"^([0-9A-Za-z_-]{11})$",
    ]

    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)

    raise ValueError("Não foi possível detectar um ID de vídeo válido.")


def try_fetch_youtube_captions(
    video_id: str,
    languages: Iterable[str],
) -> Optional[List[dict | object]]:
    """Tenta obter legendas oficiais do YouTube com base na lista de idiomas."""
    if YouTubeTranscriptApi is None:
        raise ImportError(
            "youtube-transcript-api não está instalado. Instale as dependências listadas em requirements.txt."
        )

    ordered_langs = [lang.strip() for lang in languages if lang.strip()]
    if not ordered_langs:
        ordered_langs = ["pt", "en"]

    # Cria instância da API
    yt_api = YouTubeTranscriptApi()

    try:
        # Tenta buscar diretamente com fetch (método mais simples)
        try:
            logger.info("Tentando obter legendas com idiomas: %s", ordered_langs)
            fetched = yt_api.fetch(video_id, languages=ordered_langs)
            # Converte para lista se necessário
            return list(fetched) if fetched else None
        except NoTranscriptFound:  # type: ignore[arg-type]
            logger.info("Legendas não encontradas com fetch direto, tentando list()...")
            # Se fetch falhar, tenta usar list() para mais controle
            transcript_list = yt_api.list(video_id)
            
            # Tenta encontrar transcrições manuais primeiro
            for lang in ordered_langs:
                try:
                    logger.info("Tentando obter legendas em %s", lang)
                    transcript = transcript_list.find_transcript([lang])
                    fetched = transcript.fetch()
                    return list(fetched) if fetched else None
                except NoTranscriptFound:  # type: ignore[arg-type]
                    logger.info("Legenda oficial não encontrada em %s", lang)
                    continue
            
            # Tenta legendas geradas automaticamente
            try:
                logger.info("Tentando legenda automática")
                auto_transcript = transcript_list.find_generated_transcript(ordered_langs)
                fetched = auto_transcript.fetch()
                return list(fetched) if fetched else None
            except NoTranscriptFound:  # type: ignore[arg-type]
                logger.info("Nenhuma legenda oficial encontrada.")
                return None
    except TranscriptsDisabled:  # type: ignore[arg-type]
        logger.info("Transcrições desativadas para o vídeo %s", video_id)
        return None
    except VideoUnavailable:  # type: ignore[arg-type]
        logger.error("Vídeo indisponível ou privado: %s", video_id)
        raise


def _progress_hook_factory(
    progress_callback: Optional[Callable[[str], None]],
    cancel_checker: Optional[Callable[[], bool]],
):
    def hook(status: dict) -> None:
        if cancel_checker and cancel_checker():
            raise KeyboardInterrupt("Operação cancelada pelo usuário.")
        if progress_callback and status.get("status") == "downloading":
            total_bytes = status.get("total_bytes") or status.get("total_bytes_estimate")
            downloaded = status.get("downloaded_bytes", 0)
            if total_bytes:
                percent = downloaded / total_bytes * 100
                progress_callback(f"Download: {percent:.1f}%")
            else:
                progress_callback("Baixando áudio...")
        elif progress_callback and status.get("status") == "finished":
            progress_callback("Download concluído. Convertendo...")

    return hook


def download_audio(
    video_id: str,
    output_dir: Path,
    progress_callback: Optional[Callable[[str], None]] = None,
    cancel_checker: Optional[Callable[[], bool]] = None,
) -> DownloadResult:
    """Baixa o áudio de um vídeo do YouTube e retorna metadados essenciais."""
    if YoutubeDL is None:
        raise ImportError(
            "yt-dlp não está instalado. Instale as dependências listadas em requirements.txt."
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    options = {**YDL_OPTIONS, "outtmpl": str(output_dir / "%(id)s.%(ext)s")}
    if progress_callback:
        progress_callback("Iniciando download do áudio...")

    with YoutubeDL(options) as ydl:
        if progress_callback:
            ydl.add_progress_hook(
                _progress_hook_factory(progress_callback, cancel_checker)
            )
        info = ydl.extract_info(video_id, download=True)
        prepared = Path(ydl.prepare_filename(info))

    if cancel_checker and cancel_checker():
        raise KeyboardInterrupt("Operação cancelada pelo usuário.")

    audio_path = prepared.with_suffix(".m4a")
    title = info.get("title", video_id)
    duration = info.get("duration")

    logger.info("Download finalizado: %s", audio_path)
    return DownloadResult(audio_path=audio_path, title=title, duration=duration)


__all__ = [
    "DownloadResult",
    "extract_video_id",
    "try_fetch_youtube_captions",
    "download_audio",
]
