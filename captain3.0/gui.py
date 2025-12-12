"""Tkinter GUI for Captain: preview, chat, and quick actions."""

from __future__ import annotations

import asyncio
import threading
from pathlib import Path
from typing import Optional

from PIL import Image, ImageTk
from tkinter import BOTH, END, LEFT, RIGHT, BOTTOM, TOP, X, Y, Entry, Frame, Label, Scrollbar, Text, Tk
from tkinter import ttk

from brain import CaptainBrain
from storage import ChatStorage


class CaptainGUI:
    """Single-window interface combining preview, chat, and controls."""

    def __init__(self, brain: CaptainBrain, storage: ChatStorage, preview_path: Path) -> None:
        self.brain = brain
        self.storage = storage
        self.preview_path = preview_path
        self.root = Tk()
        self.root.title("Captain 3.0 - AI Screen Monitoring Assistant")
        self.root.geometry("900x700")
        self.root.minsize(720, 500)
        self.status_var = ttk.Label(self.root, text="Ready", anchor="w")
        self.chat_text: Text
        self.preview_label: Label
        self.context_label: Label
        self.input_entry: Entry
        self.last_suggestion: Optional[str] = None

        self._build_ui()
        self._load_history()
        self._update_screen_preview()

    def _build_ui(self) -> None:
        top_frame = Frame(self.root)
        top_frame.pack(side=TOP, fill=X, padx=10, pady=10)

        preview_frame = ttk.LabelFrame(top_frame, text="Screen preview")
        preview_frame.pack(side=LEFT, fill=X, expand=True)
        self.preview_label = Label(preview_frame)
        self.preview_label.pack(side=LEFT, padx=10, pady=10)

        context_frame = ttk.LabelFrame(top_frame, text="Current analysis")
        context_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=10)
        self.context_label = Label(context_frame, justify=LEFT, wraplength=400, anchor="nw")
        self.context_label.pack(fill=BOTH, expand=True, padx=10, pady=10)

        chat_frame = ttk.LabelFrame(self.root, text="Chat")
        chat_frame.pack(side=TOP, fill=BOTH, expand=True, padx=10)
        self.chat_text = Text(chat_frame, wrap="word", state="disabled", height=20)
        scrollbar = Scrollbar(chat_frame, command=self.chat_text.yview)
        self.chat_text.configure(yscrollcommand=scrollbar.set)
        self.chat_text.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill=Y)

        input_frame = Frame(self.root)
        input_frame.pack(side=BOTTOM, fill=X, padx=10, pady=10)
        self.input_entry = Entry(input_frame)
        self.input_entry.pack(side=LEFT, fill=X, expand=True, padx=(0, 10))
        send_btn = ttk.Button(input_frame, text="Send", command=self._on_send)
        send_btn.pack(side=LEFT)
        self.input_entry.bind("<Return>", lambda event: self._on_send())

        quick_frame = Frame(self.root)
        quick_frame.pack(side=BOTTOM, fill=X, padx=10)
        ttk.Button(quick_frame, text="What do you see?", command=lambda: self._quick_question("What do you see?"))
        ttk.Button(quick_frame, text="Any suggestions?", command=lambda: self._quick_question("Any suggestions?"))
        ttk.Button(quick_frame, text="Clear chat", command=self._clear_chat)
        for child in quick_frame.winfo_children():
            child.pack(side=LEFT, padx=5, pady=5)

        self.status_var.pack(side=BOTTOM, fill=X, padx=10, pady=5)

    def _load_history(self) -> None:
        for message in self.storage.get_recent_messages():
            self._display_message(message.sender, message.text)

    def _display_message(self, sender: str, text: str) -> None:
        self.chat_text.configure(state="normal")
        prefix = "You: " if sender == "user" else "Captain: "
        if sender == "suggestion":
            prefix = "💡 Captain: "
        self.chat_text.insert(END, f"{prefix}{text}\n")
        self.chat_text.see(END)
        self.chat_text.configure(state="disabled")

    def _on_send(self) -> None:
        user_text = self.input_entry.get().strip()
        if not user_text:
            return
        self.input_entry.delete(0, END)
        self._display_message("user", user_text)
        self.status_var.configure(text="Captain is thinking…")
        threading.Thread(target=self._run_chat, args=(user_text,), daemon=True).start()

    def _run_chat(self, user_text: str) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        response = loop.run_until_complete(self.brain.chat(user_text))
        loop.close()
        self.storage.add_exchange(user_text, response)
        self.root.after(0, lambda: self._display_message("captain", response))
        self.root.after(0, lambda: self.status_var.configure(text="Ready"))

    def _quick_question(self, question: str) -> None:
        self.input_entry.delete(0, END)
        self.input_entry.insert(0, question)
        self._on_send()

    def _update_screen_preview(self) -> None:
        if self.preview_path.exists():
            try:
                img = Image.open(self.preview_path)
                img.thumbnail((200, 150))
                photo = ImageTk.PhotoImage(img)
                self.preview_label.configure(image=photo)
                self.preview_label.image = photo
                context = self.brain.get_current_context().summary()
                self.context_label.configure(text=context)
            except Exception:
                self.context_label.configure(text="Preview unavailable")
        self.root.after(3000, self._update_screen_preview)

    def handle_auto_suggestion(self, suggestion: str) -> None:
        if not suggestion or suggestion == self.last_suggestion:
            return
        self.last_suggestion = suggestion
        self.root.bell()
        self.root.lift()
        self.storage.add_message("suggestion", suggestion)
        self._display_message("suggestion", suggestion)

    def _clear_chat(self) -> None:
        self.storage.clear()
        self.chat_text.configure(state="normal")
        self.chat_text.delete(1.0, END)
        self.chat_text.configure(state="disabled")

    def run(self) -> None:
        self.root.mainloop()

