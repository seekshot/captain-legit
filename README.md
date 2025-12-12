# Captain 3.0 - AI Screen Monitoring Assistant

Captain is a lightweight desktop helper that watches your screen, understands what you're doing, and offers timely insights. It combines local OCR with Claude Vision to ground conversations in your live screen context.

## Features
- Continuous screenshots every 3 seconds with perceptual hash change detection to avoid redundant analysis.
- OCR (pytesseract) plus Claude Vision semantics for rich context.
- Proactive 💡 suggestions when Captain spots a high-leverage opportunity.
- Chat interface that always references current screen context and remembers history.
- JSON-backed storage for chat history and feedback.
- Simple single-window Tkinter UI with preview, chat, quick questions, and clear chat.

## File structure
```
captain3.0/
├── brain.py          # OCR + Claude integration + auto-suggestions
├── captain.py        # Entry point and screen monitor
├── gui.py            # Tkinter interface
├── storage.py        # Chat history + feedback persistence
├── requirements.txt
├── .env.example
└── build_exe.bat     # Optional packaging helper
```

## Quick start
1. Install Python 3.8+ and Tesseract (optional for OCR).
2. Install dependencies:
   ```bash
   pip install -r captain3.0/requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your Anthropic API key:
   ```bash
   cp captain3.0/.env.example captain3.0/.env
   ```
4. Run Captain:
   ```bash
   python captain3.0/captain.py
   ```

## Usage notes
- Captain shows a thumbnail of the latest screenshot and the most recent analysis at the top of the window.
- Use quick buttons for common prompts like "What do you see?" and "Any suggestions?".
- When Captain proactively speaks, you'll hear a system bell and see a 💡 message in chat.
- Chat history is saved to `captain_history.json` in the working directory.

## Troubleshooting
- **Missing API key:** Set `ANTHROPIC_API_KEY` in `.env`. Captain will respond with an error message instead of crashing.
- **No pytesseract:** OCR gracefully skips; Claude Vision still runs when a key is present.
- **Headless environments:** Tkinter requires a display; run on a desktop session.
- **API issues:** Errors are printed to the console and surfaced in chat where possible.

## Packaging
To build a Windows executable (optional):
```
build_exe.bat
```
This uses PyInstaller to generate `dist/Captain.exe`.

