"""Interface principal do aplicativo yt_transcriber_gui."""

from __future__ import annotations

import logging
import os
import queue
import shutil
import sys
import threading
import traceback
from pathlib import Path
from typing import Optional

import PySimpleGUI as sg

from transcribe import transcribe_file
from utils import sanitize_filename, write_srt, write_txt
from yt_utils import download_audio, extract_video_id, try_fetch_youtube_captions

APP_TITLE = "yt_transcriber_gui"
LOG_QUEUE: "queue.Queue[str]" = queue.Queue()


class QueueLogHandler(logging.Handler):
    """Handler de logging que envia mensagens para a fila da interface."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            LOG_QUEUE.put(message)
        except Exception:  # noqa: BLE001
            traceback.print_exc()


def setup_logging() -> None:
    """Configura logging da aplicação."""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    handler = QueueLogHandler()
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    handler.setFormatter(formatter)
    root_logger.handlers.clear()
    root_logger.addHandler(handler)


def ensure_ffmpeg_available() -> bool:
    """Verifica se ffmpeg está disponível no PATH."""
    return shutil.which("ffmpeg") is not None


def make_output_paths(
    base_dir: Path,
    video_id: str,
    source: str,
) -> dict:
    """Cria caminhos de saída para arquivos de texto e SRT."""
    safe_id = sanitize_filename(video_id)
    folder = base_dir / safe_id
    folder.mkdir(parents=True, exist_ok=True)
    prefix = folder / f"{safe_id}.{source}"
    return {
        "folder": folder,
        "txt": prefix.with_suffix(".txt"),
        "srt": prefix.with_suffix(".srt"),
    }


def list_to_segments(data: list[dict | object]) -> list[tuple[float, float, str]]:
    """Converte dados de legendas do YouTube para segmentos."""
    segments: list[tuple[float, float, str]] = []
    for item in data:
        # Suporta tanto dicionários quanto objetos com atributos
        if isinstance(item, dict):
            start = float(item.get("start", 0.0))
            duration = float(item.get("duration", 0.0))
            text = str(item.get("text", "")).replace("\n", " ")
        else:
            # Objeto com atributos (FetchedTranscriptSnippet)
            start = float(getattr(item, "start", 0.0))
            duration = float(getattr(item, "duration", 0.0))
            text = str(getattr(item, "text", "")).replace("\n", " ")
        
        end = start + max(duration, 0.01)
        segments.append((start, end, text))
    return segments


def segments_to_text(segments: list[tuple[float, float, str]]) -> str:
    """Converte segmentos para texto contínuo."""
    lines = [segment[2] for segment in segments]
    return "\n".join(lines)


def estimate_minutes(duration: Optional[float], model_size: str) -> Optional[float]:
    """Estima o tempo em minutos para transcrição."""
    if not duration:
        return None
    factors = {
        "small": 0.6,
        "medium": 1.0,
        "large-v3": 1.4,
    }
    factor = factors.get(model_size, 1.0)
    return max(duration / 60 * factor, 0.5)


def open_folder(path: Path) -> None:
    """Abre a pasta no explorador do sistema."""
    try:
        if os.name == "nt":
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            import subprocess

            subprocess.Popen(["open", str(path)])
        else:
            import subprocess

            subprocess.Popen(["xdg-open", str(path)])
    except Exception as exc:  # noqa: BLE001
        LOG_QUEUE.put(f"Não foi possível abrir a pasta: {exc}")


def run_long_task(
    values: dict,
    window: sg.Window,
    cancel_event: threading.Event,
) -> None:
    """Executa o fluxo principal em thread separada."""
    try:
        url = values["-URL-"]
        output_dir = Path(values["-OUTPUT-"])
        lang_pref = [lang.strip() for lang in values["-LANGS-"].split(",")]
        model_size = values["-MODEL-"]
        force_lang = values["-FORCE_LANG-"]
        language_input = values["-LANG_CODE-"] if force_lang else None

        video_id = extract_video_id(url)
        LOG_QUEUE.put(f"ID detectado: {video_id}")

        captions = try_fetch_youtube_captions(video_id, lang_pref)
        if captions:
            LOG_QUEUE.put("Legendas oficiais encontradas. Salvando arquivos...")
            segments = list_to_segments(captions)
            text_content = segments_to_text(segments)
            paths = make_output_paths(output_dir, video_id, "official")
            write_txt(paths["txt"], text_content)
            write_srt(paths["srt"], segments)
            window.write_event_value(
                "-TASK-DONE-",
                {
                    "segments": segments,
                    "text": text_content,
                    "paths": paths,
                    "source": "official",
                },
            )
            return

        LOG_QUEUE.put("Nenhuma legenda oficial. Iniciando download de áudio...")

        def progress(message: str) -> None:
            LOG_QUEUE.put(message)
            window.write_event_value("-PROGRESS-", message)

        download_result = download_audio(
            video_id,
            output_dir=output_dir,
            progress_callback=progress,
            cancel_checker=cancel_event.is_set,
        )
        if cancel_event.is_set():
            raise KeyboardInterrupt

        estimate = estimate_minutes(download_result.duration, model_size)
        if estimate:
            LOG_QUEUE.put(f"Estimativa aproximada de duração: ~{estimate:.1f} minutos")

        segments = transcribe_file(
            download_result.audio_path,
            model_size=model_size,
            language=language_input,
            force_language=force_lang,
            progress_callback=progress,
            cancel_checker=cancel_event.is_set,
        )
        if cancel_event.is_set():
            raise KeyboardInterrupt

        text_content = segments_to_text(segments)
        paths = make_output_paths(output_dir, video_id, "whisper")
        write_txt(paths["txt"], text_content)
        write_srt(paths["srt"], segments)
        window.write_event_value(
            "-TASK-DONE-",
            {
                "segments": segments,
                "text": text_content,
                "paths": paths,
                "source": "whisper",
            },
        )
    except KeyboardInterrupt:
        LOG_QUEUE.put("Processo interrompido pelo usuário.")
        window.write_event_value("-TASK-CANCELLED-", "Operação cancelada pelo usuário.")
    except Exception as exc:  # noqa: BLE001
        LOG_QUEUE.put(f"Erro: {exc}")
        logging.exception("Erro durante processamento")
        window.write_event_value("-TASK-ERROR-", str(exc))


def build_window() -> sg.Window:
    """Constrói a janela principal."""
    sg.theme("DarkBlue3")
    layout = [
        [sg.Text("URL ou ID do YouTube"), sg.Input(key="-URL-", expand_x=True)],
        [
            sg.Text("Preferência de idioma"),
            sg.Input("pt,pt-BR,en", key="-LANGS-", size=(20, 1)),
            sg.Text("Modelo"),
            sg.Combo(
                [
                    "small",
                    "medium",
                    "large-v3",
                ],
                default_value="small",
                key="-MODEL-",
                readonly=True,
            ),
        ],
        [
            sg.Checkbox("Forçar idioma", key="-FORCE_LANG-", enable_events=True),
            sg.Input(key="-LANG_CODE-", size=(8, 1), disabled=True),
        ],
        [
            sg.Text("Pasta de saída"),
            sg.Input(str(Path.cwd() / "saidas"), key="-OUTPUT-", expand_x=True),
            sg.FolderBrowse("Procurar"),
        ],
        [
            sg.Button("Iniciar", key="-START-", size=(10, 1)),
            sg.Button("Cancelar", key="-CANCEL-", size=(10, 1), disabled=True),
            sg.Button("Abrir pasta de saída", key="-OPEN-", size=(18, 1)),
        ],
        [sg.Text("Progresso"), sg.Text("Aguardando...", key="-PROGRESS-TEXT-")],
        [
            sg.Multiline(
                "",
                key="-LOG-",
                size=(80, 12),
                autoscroll=True,
                disabled=True,
            )
        ],
        [
            sg.Text("Transcrição"),
            sg.Button("Salvar TXT", key="-SAVE-TXT-"),
            sg.Button("Salvar SRT", key="-SAVE-SRT-"),
            sg.Button("Copiar", key="-COPY-"),
        ],
        [sg.Multiline("", key="-TRANSCRIPT-", size=(80, 15), autoscroll=True)],
    ]
    window = sg.Window(APP_TITLE, layout, finalize=True, resizable=True)
    return window


def update_log(window: sg.Window, message: str, clear: bool = False) -> None:
    """Atualiza o campo de log mantendo-o somente leitura."""
    log_elem = window["-LOG-"]
    widget = log_elem.Widget
    widget.config(state="normal")
    if clear:
        log_elem.update("")
    if message:
        log_elem.update(message, append=not clear)
    widget.config(state="disabled")


def main() -> None:
    """Função principal que inicia a aplicação."""
    setup_logging()

    if not ensure_ffmpeg_available():
        sg.popup_error(
            "ffmpeg não encontrado",
            "Instale o ffmpeg e adicione-o ao PATH. Consulte o README.",
        )

    window = build_window()
    update_log(window, "Aplicativo iniciado.\n")
    cancel_event = threading.Event()
    worker: Optional[threading.Thread] = None
    current_paths: Optional[dict] = None
    current_segments: list[tuple[float, float, str]] = []

    while True:
        event, values = window.read(timeout=200)

        while not LOG_QUEUE.empty():
            message = LOG_QUEUE.get_nowait()
            update_log(window, message + "\n")

        if event == sg.WIN_CLOSED:
            if worker and worker.is_alive():
                cancel_event.set()
                worker.join(timeout=1)
            break

        if event == "-FORCE_LANG-":
            window["-LANG_CODE-"].update(disabled=not values["-FORCE_LANG-"])

        if event == "-START-":
            if worker and worker.is_alive():
                sg.popup("Uma tarefa já está em execução.")
                continue
            try:
                if not values["-URL-"]:
                    sg.popup_error("Informe uma URL ou ID.")
                    continue
                output_dir = Path(values["-OUTPUT-"])
                output_dir.mkdir(parents=True, exist_ok=True)
            except Exception as exc:  # noqa: BLE001
                sg.popup_error(f"Erro de configuração: {exc}")
                continue

            cancel_event.clear()
            current_paths = None
            current_segments = []
            update_log(window, "", clear=True)
            window["-PROGRESS-TEXT-"].update("Iniciando...")
            window["-START-"].update(disabled=True)
            window["-CANCEL-"].update(disabled=False)
            worker = threading.Thread(
                target=run_long_task,
                args=(values, window, cancel_event),
                daemon=True,
            )
            worker.start()

        if event == "-CANCEL-":
            if worker and worker.is_alive():
                cancel_event.set()
                LOG_QUEUE.put("Solicitando cancelamento...")
            window["-CANCEL-"].update(disabled=True)

        if event == "-PROGRESS-":
            window["-PROGRESS-TEXT-"].update(values[event])

        if event == "-TASK-DONE-":
            payload = values[event]
            current_segments = payload["segments"]
            text_content = payload["text"]
            current_paths = payload["paths"]
            source = payload["source"]
            window["-TRANSCRIPT-"].update(text_content)
            window["-PROGRESS-TEXT-"].update(f"Processo finalizado ({source}).")
            LOG_QUEUE.put("Processo concluído com sucesso.")
            window["-START-"].update(disabled=False)
            window["-CANCEL-"].update(disabled=True)
            if current_paths:
                LOG_QUEUE.put(f"Arquivos salvos em {current_paths['folder']}")

        if event == "-TASK-ERROR-":
            sg.popup_error("Ocorreu um erro", values[event])
            window["-START-"].update(disabled=False)
            window["-CANCEL-"].update(disabled=True)

        if event == "-TASK-CANCELLED-":
            sg.popup("Operação cancelada.")
            window["-START-"].update(disabled=False)
            window["-CANCEL-"].update(disabled=True)

        if event == "-SAVE-TXT-" and current_segments:
            save_path = sg.popup_get_file(
                "Salvar arquivo TXT",
                save_as=True,
                default_extension=".txt",
                file_types=(("TXT", "*.txt"),),
            )
            if save_path:
                write_txt(Path(save_path), window["-TRANSCRIPT-"].get())

        if event == "-SAVE-SRT-" and current_segments:
            save_path = sg.popup_get_file(
                "Salvar arquivo SRT",
                save_as=True,
                default_extension=".srt",
                file_types=(("SRT", "*.srt"),),
            )
            if save_path:
                write_srt(Path(save_path), current_segments)

        if event == "-COPY-":
            sg.clipboard_set(window["-TRANSCRIPT-"].get())

        if event == "-OPEN-" and current_paths:
            open_folder(Path(current_paths["folder"]))

    window.close()


if __name__ == "__main__":
    main()
