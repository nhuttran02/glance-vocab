# Glance Vocab

A lightweight, always-on-screen vocabulary widget for Windows (and Linux). Import your word list once and flip through it passively while you work — no browser tab required.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-6.x-41CD52?logo=qt&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-blue)

---

## Features

- **Floating widget** — frameless, translucent dark-glass panel that sits on your desktop
- **Always-on-top** — pin button keeps it above every other window
- **System Tray** — closing the widget hides it to the tray; it never fully quits until you tell it to
- **CSV import** — load any `word, phonetic, meaning, example` CSV file in seconds
- **Persistent storage** — words are saved to a local SQLite database; re-opens right where you left off
- **Drag anywhere** — click and drag from any point on the widget to reposition it
- **Keyboard shortcut** — `Ctrl+Q` to quit from anywhere

---

## Requirements

- Python 3.11+
- PySide6

Install dependencies:

```bash
pip install PySide6
```

Or if a `requirements.txt` is present:

```bash
pip install -r requirements.txt
```

---

## Quick Start

```bash
git clone
cd glance-vocab
pip install PySide6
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

| Column     | Required | Notes                              |
|------------|----------|------------------------------------|
| `word`     | Yes      | Unique key — duplicates are skipped |
| `phonetic` | No       | IPA or any phonetic notation        |
| `meaning`  | Yes      | Definition or translation           |
| `example`  | No       | Example sentence                    |

A sample file is included at [`data/sample.csv`](data/sample.csv).

---

## Project Structure

```
glance-vocab/
├── main.py          # Entry point — creates QApplication and launches the widget
├── widget_ui.py     # FloatingVocabWidget — all UI logic and tray integration
├── database.py      # VocabDatabase — SQLite layer and CSV importer
├── data/
│   └── sample.csv   # Sample vocabulary file
└── vocab.db         # Auto-created SQLite database (git-ignored)
```

---

## Usage Tips

| Action | How |
|--------|-----|
| Import words | Click **Import CSV** and select your file |
| Navigate words | Click **Prev** / **Next** |
| Stay on top | Toggle **Pin** to keep it above other windows |
| Hide to tray | Click **✕** — the widget disappears but keeps running |
| Restore | Click the tray icon or right-click → **Show Vocab Widget** |
| Quit fully | Tray → **Quit**, or press `Ctrl+Q` while the widget is focused |

---

## License

[MIT](LICENSE)
