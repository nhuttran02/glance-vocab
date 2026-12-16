# Glance Vocab

A lightweight, always-on-screen vocabulary widget for Windows (and Linux). Import your word list once and flip through it passively while you work — no browser tab required.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-6.x-41CD52?logo=qt&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-blue)

---

## Features

- **Floating widget** — frameless, translucent glass panel that sits on your desktop
- **Always-on-top** — pin button keeps it above every other window
- **System Tray** — closing the widget hides it to the tray; it never fully quits until you say so
- **CSV import** — load any `word, phonetic, meaning, example` CSV file in seconds
- **Persistent storage** — words are saved to a local SQLite database; re-opens where you left off
- **Text-to-Speech** — click 🔊 (or press `S`) to hear the word pronounced out loud
- **Mastered tracking** — mark words as learned; they drop out of rotation automatically
- **Quick Quiz mode** — 4-choice quiz embedded inside the widget; correct answers advance automatically
- **Dark / Light theme** — toggle between dark glass and light glass with one click
- **Drag anywhere** — left-click and drag from any point on the widget to reposition it
- **Keyboard shortcuts** — `S` pronounces the current word; `Ctrl+Q` quits

---

## Requirements

| Dependency | Version |
|------------|---------|
| Python     | 3.11+   |
| PySide6    | 6.x     |

```bash
pip install -r requirements.txt
```

### Linux — Text-to-Speech

TTS on Linux requires a speech engine. Install one before running:

```bash
sudo apt install speech-dispatcher espeak-ng   # Debian / Ubuntu
```

The widget starts fine without it — the 🔊 button is simply hidden if no engine is detected.

---

## Quick Start

```bash
git clone https://github.com/<your-username>/glance-vocab.git
cd glance-vocab
pip install -r requirements.txt
python main.py
```

---

## CSV Format

Glance Vocab imports any UTF-8 CSV file with the following header row:

```csv
word,phonetic,meaning,example
ephemeral,/ɪˈfem.ər.əl/,Lasting for only a short time,Fame in the world of rock and pop is largely ephemeral.
ubiquitous,/juːˈbɪk.wɪ.təs/,Present everywhere,Smartphones have become ubiquitous in modern life.
```

| Column     | Required | Notes                               |
|------------|----------|-------------------------------------|
| `word`     | Yes      | Unique key — duplicates are skipped |
| `phonetic` | No       | IPA or any phonetic notation        |
| `meaning`  | Yes      | Definition or translation           |
| `example`  | No       | Example sentence                    |

A sample file is included at [`data/sample.csv`](data/sample.csv).

---

## Project Structure

```
glance-vocab/
├── main.py          # Entry point — QApplication + FloatingVocabWidget
├── widget_ui.py     # All UI logic: flashcard, quiz, tray, theme
├── database.py      # SQLite layer: import, mastered tracking, distractors
├── data/
│   └── sample.csv   # Sample vocabulary file
└── vocab.db         # Auto-created SQLite database (git-ignored)
```

---

## Usage

| Action | How |
|--------|-----|
| Import words | Click **📂 CSV** and select a file |
| Navigate | Click **◀ Prev** / **Next ▶** |
| Pronounce | Click **🔊** or press `S` |
| Mark as learned | Click **✓ Mastered** — word leaves the rotation |
| Review mastered | Tray → **Show Mastered Words** |
| Reset progress | When all words are mastered, click **↺ Reset Progress** |
| Quiz mode | Click **🧠 Quiz** — pick the correct meaning from 4 choices |
| Toggle theme | Click **☀️** / **🌙** |
| Stay on top | Click **📌 Pin** |
| Hide to tray | Click **✕** — widget keeps running in background |
| Restore | Click the tray icon, or right-click → **Show Vocab Widget** |
| Quit fully | Tray → **Quit**, or `Ctrl+Q` |

---

## Roadmap

- [ ] Random shuffle / spaced-repetition order
- [ ] Auto-advance timer (flip every N seconds)
- [ ] Global hotkey to show/hide from anywhere on the desktop
- [ ] Packaged executable (PyInstaller / Nuitka)

---

## License

[MIT](LICENSE)
