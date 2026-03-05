from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Callable

from rich.console import Console

try:
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer
except Exception:  # pragma: no cover
    FileSystemEventHandler = object  # type: ignore[assignment]
    Observer = None  # type: ignore[assignment]


class DebouncedHandler(FileSystemEventHandler):
    def __init__(self, callback: Callable[[str], None], debounce_seconds: float = 0.5) -> None:
        self.callback = callback
        self.debounce_seconds = debounce_seconds
        self._timer: threading.Timer | None = None
        self._last_path = ""

    def on_any_event(self, event) -> None:  # type: ignore[override]
        if getattr(event, "is_directory", False):
            return

        path = str(getattr(event, "src_path", ""))
        name = Path(path).name
        if not path:
            return
        if name.startswith(".") and name.endswith((".swp", ".tmp", ".tmp~")):
            return

        self._last_path = path
        if self._timer is not None:
            self._timer.cancel()

        self._timer = threading.Timer(self.debounce_seconds, lambda: self.callback(self._last_path))
        self._timer.start()


def watch_paths(paths: list[Path], callback: Callable[[str], None], console: Console) -> None:
    if Observer is None:
        raise RuntimeError("watchdog is not available")

    observer = Observer()
    handler = DebouncedHandler(callback=callback, debounce_seconds=0.5)

    unique = []
    seen = set()
    for path in paths:
        resolved = path.resolve()
        if resolved in seen or not resolved.exists() or not resolved.is_dir():
            continue
        seen.add(resolved)
        unique.append(resolved)

    for directory in unique:
        observer.schedule(handler, str(directory), recursive=False)

    observer.start()
    console.print(f"Watching {len(unique)} directories. Press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(0.2)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
