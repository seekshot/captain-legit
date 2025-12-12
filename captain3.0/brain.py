"""Core AI logic for Captain: OCR, vision, chat, and auto-suggestions."""

from __future__ import annotations

import asyncio
import base64
import io
import os
from dataclasses import dataclass
from typing import Dict, Optional

from anthropic import Anthropic
from PIL import Image


@dataclass
class ScreenContext:
    text: str
    semantics: str

    def summary(self) -> str:
        return f"Visible text:\n{self.text}\n\nWhat Captain sees:\n{self.semantics}"


class CaptainBrain:
    """AI brain that keeps track of screen context and chats with the user."""

    def __init__(self, model: Optional[str] = None) -> None:
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        self.model = os.getenv("CLAUDE_MODEL", model or "claude-3-opus-20240229")
        self.client: Optional[Anthropic] = Anthropic(api_key=self.api_key) if self.api_key else None
        self.current_screen_text: str = ""
        self.current_screen_semantics: str = ""
        self._last_suggestion: Optional[str] = None

    async def analyze_screen(self, screenshot_path: str) -> Dict[str, Optional[str]]:
        """Run OCR and vision on a screenshot and optionally emit an auto-suggestion."""

        text_task = asyncio.to_thread(self._extract_text, screenshot_path)
        semantics_task = asyncio.to_thread(self._run_vision_api, screenshot_path)
        text, semantics = await asyncio.gather(text_task, semantics_task)

        self.current_screen_text = text or ""
        self.current_screen_semantics = semantics or ""

        suggestion = await self._maybe_auto_suggest()
        return {"text": text, "semantics": semantics, "auto_suggestion": suggestion}

    async def chat(self, user_message: str) -> str:
        """Answer a user question using the most recent screen context."""

        if not self.client:
            return "Anthropic API key missing. Please set ANTHROPIC_API_KEY in your environment."

        context = self.get_current_context().summary()
        system_prompt = (
            "You are Captain, an AI monitoring assistant. Always ground your answers in "
            "the provided screen context. Be concise, actionable, and helpful."
        )

        try:
            resp = await asyncio.to_thread(
                self.client.messages.create,
                model=self.model,
                max_tokens=400,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": f"Screen context:\n{context}\n\nQuestion: {user_message}"}
                ],
            )
            return resp.content[0].text if resp and resp.content else "(No response)"
        except Exception as exc:  # pylint: disable=broad-except
            print(f"✗ Claude chat failed: {exc}")
            return "Sorry, I hit an error while contacting Claude. Please try again."

    def get_current_context(self) -> ScreenContext:
        return ScreenContext(self.current_screen_text, self.current_screen_semantics)

    def _extract_text(self, image_path: str) -> str:
        """Run pytesseract OCR on the screenshot."""

        try:
            from pytesseract import image_to_string
        except Exception:  # pragma: no cover - optional dependency
            print("✗ pytesseract not available; skipping OCR")
            return ""

        try:
            img = Image.open(image_path)
            if img.width > 1920:
                ratio = 1920 / float(img.width)
                new_size = (1920, int(img.height * ratio))
                img = img.resize(new_size)
            text = image_to_string(img)
            return text.strip()
        except Exception as exc:  # pylint: disable=broad-except
            print(f"✗ OCR failed: {exc}")
            return ""

    def _run_vision_api(self, image_path: str) -> str:
        """Call Claude Vision for semantic understanding of the screen."""

        if not self.client:
            return "Anthropic API key missing; vision unavailable."

        try:
            img = Image.open(image_path)
            if img.width > 512:
                ratio = 512 / float(img.width)
                new_size = (512, int(img.height * ratio))
                img = img.resize(new_size)
            buffered = io.BytesIO()
            img.save(buffered, format="PNG")
            encoded = base64.b64encode(buffered.getvalue()).decode("utf-8")
        except Exception as exc:  # pylint: disable=broad-except
            print(f"✗ Preparing image failed: {exc}")
            return ""

        try:
            resp = self.client.messages.create(
                model=self.model,
                max_tokens=400,
                system="Describe what you see in 2-3 sentences.",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/png",
                                    "data": encoded,
                                },
                            },
                            {
                                "type": "text",
                                "text": "Describe what you see in 2-3 sentences.",
                            },
                        ],
                    }
                ],
            )
            return resp.content[0].text if resp and resp.content else ""
        except Exception as exc:  # pylint: disable=broad-except
            print(f"✗ Claude vision failed: {exc}")
            return ""

    async def _maybe_auto_suggest(self) -> Optional[str]:
        """Ask Claude whether to proactively provide an insight."""

        if not self.client:
            return None

        context = self.get_current_context().summary()
        system_prompt = (
            "You are Captain. Decide if you should proactively speak. Only answer if there is a "
            "high-leverage opportunity, time-wasting, strategic insight, or goal alignment. If you "
            "should speak, provide a 1-2 sentence suggestion. If not, reply exactly with PASS."
        )
        try:
            resp = await asyncio.to_thread(
                self.client.messages.create,
                model=self.model,
                max_tokens=120,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": f"Here is the current screen context:\n{context}",
                    }
                ],
            )
            text = resp.content[0].text.strip() if resp and resp.content else ""
            if text.upper() == "PASS" or len(text) < 10:
                return None
            if text == self._last_suggestion:
                return None
            self._last_suggestion = text
            return text
        except Exception as exc:  # pylint: disable=broad-except
            print(f"✗ Auto-suggest failed: {exc}")
            return None

