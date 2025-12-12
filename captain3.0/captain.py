"""Entry point and screen monitoring loop for Captain."""

from __future__ import annotations

import asyncio
import threading
import time
from pathlib import Path
from typing import Callable, Optional

import imagehash
import mss
from PIL import Image
from dotenv import load_dotenv

from brain import CaptainBrain
from gui import CaptainGUI
from storage import ChatStorage


class ScreenMonitor:
    """Background screenshot capture with perceptual change detection."""

    def __init__(
        self,
        brain: CaptainBrain,
        interval: float = 3.0,
        threshold: int = 5,
        on_auto_suggestion: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.brain = brain
        self.interval = interval
        self.threshold = threshold
        self.on_auto_suggestion = on_auto_suggestion
        self.temp_dir = Path(".captain_temp")
        self.temp_dir.mkdir(exist_ok=True)
        self.latest_path = self.temp_dir / "latest.png"
        self._running = False
        self._last_hash: Optional[imagehash.ImageHash] = None

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._monitor_loop, daemon=True).start()

    def stop(self) -> None:
        self._running = False

    def _monitor_loop(self) -> None:
        with mss.mss() as sct:
            while self._running:
                self._capture_once(sct)
                time.sleep(self.interval)

    def _capture_once(self, sct: mss.base.MSSBase) -> None:
        try:
            raw = sct.grab(sct.monitors[0])
            img = Image.frombytes("RGB", raw.size, raw.rgb)
            img.save(self.latest_path)
        except Exception as exc:  # pylint: disable=broad-except
            print(f"✗ Screenshot failed: {exc}")
            return

        current_hash = imagehash.phash(img)
        if self._last_hash is not None:
            if abs(current_hash - self._last_hash) < self.threshold:
                return
        self._last_hash = current_hash

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(self.brain.analyze_screen(str(self.latest_path)))
        loop.close()

        suggestion = result.get("auto_suggestion") if result else None
        if suggestion and self.on_auto_suggestion:
            self.on_auto_suggestion(suggestion)


def main() -> None:
    load_dotenv()

    brain = CaptainBrain()
    storage = ChatStorage(Path("captain_history.json"))
    monitor = ScreenMonitor(brain)
    gui = CaptainGUI(brain, storage, monitor.latest_path)
    monitor.on_auto_suggestion = gui.handle_auto_suggestion

    try:
        monitor.start()
        gui.run()
    except KeyboardInterrupt:
        print("Shutting down Captain…")
    finally:
        monitor.stop()


if __name__ == "__main__":
    main()

