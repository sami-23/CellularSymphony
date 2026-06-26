# 🎵 CellularSymphony

> *Where Conway's Game of Life meets generative ambient music — watch your colony evolve, hear it sing.*

---

## 📖 Description

CellularSymphony is a browser-based cellular automaton explorer that transforms the classic Game of Life into a living, breathing musical instrument. Each cell emits a unique musical tone based on its neighborhood count, turning grid evolution into real-time generative ambient soundscapes. Paint cells, choose from eight distinct rulesets, and let your colony compose its own symphony as it grows, dies, and replicates.

---

## ✨ Features

- 🎨 **Interactive Cell Painting** — Click or drag to bring cells to life directly on the grid
- 🧬 **Eight Unique Rulesets** — Explore Conway's Life, HighLife, Maze, Coral, Day & Night, Seeds, Morley, and Anneal
- 🎵 **Real-Time Audio Engine** — Every living cell emits a musical tone harmonized to its neighbor count
- 🎼 **Tunable Scale & Tempo** — Adjust the musical scale and simulation speed to craft your perfect soundscape
- 🚀 **Built-In Presets** — Kickstart your grid with classic patterns like Gliders and other spaceships
- ⚡ **Live Grid Evolution** — 80×60 numpy-powered grid updates run smoothly frame by frame
- 🌐 **Zero Install for Users** — Runs entirely in the browser; no plugins or extensions required
- 🖥️ **Lightweight Flask Backend** — Clean REST API serves grid state and ruleset data with minimal overhead

---

## 🚀 Installation & Running

> **Prerequisites:** Python 3.8+ and `pip` installed on your machine.

```bash
# 1. Clone the repository
git clone https://github.com/sami-23/CellularSymphony.git
cd CellularSymphony

# 2. (Recommended) Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
python server.py
```

Then open your browser and navigate to:

```
http://localhost:5000
```

You should see:

```
Server started OK on :5000
```

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Backend** | [Flask](https://flask.palletsprojects.com/) | Web server & REST API |
| **Computation** | [NumPy](https://numpy.org/) | Fast grid state calculations |
| **Frontend** | HTML5 Canvas + Web Audio API | Rendering & sound synthesis |
| **Language** | Python 3.8+ | Core application logic |

---

## 📸 Screenshot

![Screenshot](screenshot.png)

---

## 🙏 Credits

Built by **Sami Malik** using **Claude** (Anthropic) + **GPT-4o** (OpenAI) via [Project Factory](https://github.com/sami-23)