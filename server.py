from flask import Flask, request, jsonify, render_template_string
import numpy as np
import os
import json

app = Flask(__name__)

WIDTH, HEIGHT = 80, 60

RULESETS = [
    {"id": "conway",   "name": "Conway's Life",  "born": [3],       "survive": [2,3],     "description": "The original. Balanced chaos and order. B3/S23."},
    {"id": "highlife", "name": "HighLife",       "born": [3,6],     "survive": [2,3],     "description": "Like Life but with replicators. B36/S23."},
    {"id": "maze",     "name": "Maze",           "born": [3],       "survive": [1,2,3,4,5],"description": "Grows labyrinthine corridors. B3/S12345."},
    {"id": "coral",    "name": "Coral",          "born": [3],       "survive": [4,5,6,7,8],"description": "Slow-growing crystalline clusters. B3/S45678."},
    {"id": "daynight", "name": "Day & Night",    "born": [3,6,7,8], "survive": [3,4,6,7,8],"description": "Symmetric states. B3678/S34678."},
    {"id": "seeds",    "name": "Seeds",          "born": [2],       "survive": [],         "description": "Every cell dies, birth from 2. B2/S."},
    {"id": "morley",   "name": "Morley",         "born": [3,6,8],   "survive": [2,4,5],   "description": "Glider-rich. B368/S245."},
    {"id": "anneal",   "name": "Anneal",         "born": [4,6,7,8], "survive": [3,5,6,7,8],"description": "Smooths boundaries. B4678/S35678."},
]

PRESETS = [
    {"id":"glider","name":"Glider","category":"Spaceships","description":"Classic diagonal traveler, period 4",
     "cells":[(0,1),(1,2),(2,0),(2,1),(2,2)],"width":3,"height":3},
    {"id":"lwss","name":"Lightweight Spaceship","category":"Spaceships","description":"Horizontal traveler",
     "cells":[(0,1),(0,3),(1,0),(2,0),(3,0),(3,3),(4,0),(4,1),(4,2)],"width":5,"height":4},
    {"id":"blinker","name":"Blinker","category":"Oscillators","description":"Period 2 oscillator",
     "cells":[(0,0),(1,0),(2,0)],"width":3,"height":1},
    {"id":"toad","name":"Toad","category":"Oscillators","description":"Period 2 oscillator",
     "cells":[(1,0),(2,0),(3,0),(0,1),(1,1),(2,1)],"width":4,"height":2},
    {"id":"pulsar","name":"Pulsar","category":"Oscillators","description":"Period 3, large oscillator",
     "cells":[(2,0),(3,0),(4,0),(8,0),(9,0),(10,0),(0,2),(5,2),(7,2),(12,2),(0,3),(5,3),(7,3),(12,3),
              (0,4),(5,4),(7,4),(12,4),(2,5),(3,5),(4,5),(8,5),(9,5),(10,5),
              (2,7),(3,7),(4,7),(8,7),(9,7),(10,7),(0,8),(5,8),(7,8),(12,8),
              (0,9),(5,9),(7,9),(12,9),(0,10),(5,10),(7,10),(12,10),(2,12),(3,12),(4,12),(8,12),(9,12),(10,12)],
     "width":13,"height":13},
    {"id":"block","name":"Block","category":"Still Lifes","description":"Stable 2x2 square",
     "cells":[(0,0),(1,0),(0,1),(1,1)],"width":2,"height":2},
    {"id":"beehive","name":"Beehive","category":"Still Lifes","description":"Stable hexagonal",
     "cells":[(1,0),(2,0),(0,1),(3,1),(1,2),(2,2)],"width":4,"height":3},
    {"id":"loaf","name":"Loaf","category":"Still Lifes","description":"Stable still life",
     "cells":[(1,0),(2,0),(0,1),(3,1),(1,2),(3,2),(2,3)],"width":4,"height":4},
    {"id":"rpentomino","name":"R-Pentomino","category":"Chaos Starters","description":"Tiny but explosive!",
     "cells":[(1,0),(2,0),(0,1),(1,1),(1,2)],"width":3,"height":3},
    {"id":"acorn","name":"Acorn","category":"Chaos Starters","description":"Grows for 5206 generations",
     "cells":[(1,0),(3,1),(0,2),(1,2),(4,2),(5,2),(6,2)],"width":7,"height":3},
]

STATE = {
    "grid": np.zeros((HEIGHT, WIDTH), dtype=np.uint8),
    "generation": 0,
    "active_ruleset_id": "conway",
}

def get_ruleset(rid):
    for r in RULESETS:
        if r["id"] == rid:
            return r
    return RULESETS[0]

def step_grid(grid, ruleset):
    # Count neighbors via shifts
    neighbors = np.zeros(grid.shape, dtype=np.int32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            neighbors += np.roll(np.roll(grid, dy, axis=0), dx, axis=1)
    born_mask = np.zeros(grid.shape, dtype=bool)
    survive_mask = np.zeros(grid.shape, dtype=bool)
    for b in ruleset["born"]:
        born_mask |= (neighbors == b)
    for s in ruleset["survive"]:
        survive_mask |= (neighbors == s)
    new_grid = np.where(
        (grid == 1) & survive_mask, 1,
        np.where((grid == 0) & born_mask, 1, 0)
    ).astype(np.uint8)
    return new_grid, neighbors

@app.route("/")
def index():
    return render_template_string(INDEX_HTML)

@app.route("/api/grid", methods=["GET"])
def api_get_grid():
    g = STATE["grid"]
    return jsonify({
        "grid": g.tolist(),
        "generation": STATE["generation"],
        "population": int(g.sum()),
        "width": WIDTH, "height": HEIGHT
    })

@app.route("/api/grid", methods=["POST"])
def api_set_grid():
    data = request.get_json()
    grid = np.array(data["grid"], dtype=np.uint8)
    STATE["grid"] = grid
    STATE["generation"] = 0
    return jsonify({"grid": grid.tolist(), "generation": 0, "population": int(grid.sum())})

@app.route("/api/grid/cell", methods=["PATCH"])
def api_set_cell():
    data = request.get_json()
    x, y, s = int(data["x"]), int(data["y"]), int(data["state"])
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        STATE["grid"][y, x] = s
    return jsonify({"x": x, "y": y, "state": s, "population": int(STATE["grid"].sum())})

@app.route("/api/grid/step", methods=["POST"])
def api_step():
    data = request.get_json() or {}
    steps = int(data.get("steps", 1))
    ruleset = get_ruleset(STATE["active_ruleset_id"])
    g = STATE["grid"]
    last_neighbors = None
    for _ in range(steps):
        g, last_neighbors = step_grid(g, ruleset)
        STATE["generation"] += 1
    STATE["grid"] = g
    alive = []
    if last_neighbors is not None:
        ys, xs = np.where(g == 1)
        for x, y in zip(xs.tolist(), ys.tolist()):
            alive.append({"x": x, "y": y, "neighbors": int(last_neighbors[y, x])})
    return jsonify({
        "grid": g.tolist(),
        "generation": STATE["generation"],
        "population": int(g.sum()),
        "alive_cells": alive
    })

@app.route("/api/grid/reset", methods=["POST"])
def api_reset():
    STATE["grid"] = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
    STATE["generation"] = 0
    return jsonify({"grid": STATE["grid"].tolist(), "generation": 0, "population": 0})

@app.route("/api/grid/randomize", methods=["POST"])
def api_randomize():
    data = request.get_json() or {}
    density = float(data.get("density", 0.3))
    STATE["grid"] = (np.random.random((HEIGHT, WIDTH)) < density).astype(np.uint8)
    STATE["generation"] = 0
    return jsonify({"grid": STATE["grid"].tolist(), "generation": 0, "population": int(STATE["grid"].sum())})

@app.route("/api/rulesets", methods=["GET"])
def api_rulesets():
    return jsonify({"rulesets": RULESETS, "active": STATE["active_ruleset_id"]})

@app.route("/api/ruleset", methods=["POST"])
def api_set_ruleset():
    data = request.get_json()
    rid = data["ruleset_id"]
    if any(r["id"] == rid for r in RULESETS):
        STATE["active_ruleset_id"] = rid
    return jsonify({"active_ruleset": get_ruleset(STATE["active_ruleset_id"])})

@app.route("/api/presets", methods=["GET"])
def api_presets():
    return jsonify({"presets": PRESETS})

@app.route("/api/preset/load", methods=["POST"])
def api_load_preset():
    data = request.get_json()
    pid = data["preset_id"]
    xo = int(data.get("x_offset", WIDTH // 2 - 5))
    yo = int(data.get("y_offset", HEIGHT // 2 - 5))
    preset = next((p for p in PRESETS if p["id"] == pid), None)
    if preset:
        STATE["grid"] = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
        for (cx, cy) in preset["cells"]:
            x, y = xo + cx, yo + cy
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                STATE["grid"][y, x] = 1
        STATE["generation"] = 0
    return jsonify({"grid": STATE["grid"].tolist(), "generation": 0, "population": int(STATE["grid"].sum())})


INDEX_HTML = r"""
<!DOCTYPE html>
<html lang="en" data-bs-theme="dark">
<head>
<meta charset="UTF-8">
<title>🎵 CellularSymphony</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root {
  --bg: #0a0e1a;
  --surface: #141b2d;
  --surface-2: #1c2540;
  --accent: #7c5cff;
  --accent-2: #00d9c0;
  --text: #e6e9f2;
  --muted: #8892b0;
  --danger: #ff5577;
}
* { box-sizing: border-box; }
body {
  font-family: 'Inter', sans-serif;
  background: radial-gradient(ellipse at top, #1a1f3a 0%, var(--bg) 60%);
  color: var(--text);
  margin: 0; min-height: 100vh;
}
.navbar-sym {
  background: linear-gradient(90deg, rgba(124,92,255,0.15), rgba(0,217,192,0.1));
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(255,255,255,0.08);
  position: sticky; top: 0; z-index: 100;
  padding: 12px 20px;
  display: flex; align-items: center; gap: 18px; flex-wrap: wrap;
}
.brand {
  font-weight: 700; font-size: 1.3rem;
  background: linear-gradient(90deg, var(--accent), var(--accent-2));
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.badge-stat {
  background: var(--surface-2); padding: 6px 12px; border-radius: 8px;
  font-size: 0.85rem; color: var(--muted);
}
.badge-stat strong { color: var(--text); }
.btn-grad {
  background: linear-gradient(90deg, var(--accent), var(--accent-2));
  color: white; border: none; padding: 8px 16px; border-radius: 8px;
  font-weight: 600; transition: all 0.2s ease; cursor: pointer;
}
.btn-grad:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(124,92,255,0.4); color: white; }
.btn-soft {
  background: var(--surface-2); color: var(--text); border: 1px solid rgba(255,255,255,0.08);
  padding: 6px 12px; border-radius: 8px; transition: all 0.2s ease; cursor: pointer;
}
.btn-soft:hover { background: var(--surface); border-color: var(--accent); transform: translateY(-1px); }
.card-sym {
  background: var(--surface);
  border: 1px solid rgba(255,255,255,0.06);
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.3);
}
.layout {
  display: grid;
  grid-template-columns: 280px 1fr 300px;
  gap: 16px;
  padding: 16px;
}
@media (max-width: 1100px){ .layout { grid-template-columns: 1fr; } }
canvas {
  background: #06080f;
  border-radius: 8px;
  cursor: crosshair;
  display: block;
  width: 100%;
  max-width: 800px;
  image-rendering: pixelated;
}
.preset-card {
  background: var(--surface-2);
  border-radius: 8px; padding: 10px;
  margin-bottom: 8px; cursor: pointer;
  border: 1px solid transparent;
  transition: all 0.2s ease;
  display: flex; align-items: center; gap: 10px;
}
.preset-card:hover {
  border-color: var(--accent); transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(124,92,255,0.2);
}
.preset-card .thumb {
  width: 36px; height: 36px; background: #06080f; border-radius: 4px; flex-shrink: 0;
  display: grid; grid-template-columns: repeat(8, 1fr); gap: 0;
}
.preset-card .thumb div { background: transparent; }
.preset-card .thumb div.on { background: var(--accent-2); }
.preset-card h6 { margin: 0; font-size: 0.9rem; }
.preset-card small { color: var(--muted); font-size: 0.75rem; }
.cat-header {
  font-size: 0.75rem; text-transform: uppercase; letter-spacing: 1px;
  color: var(--accent-2); margin: 12px 0 6px;
}
.form-control, .form-select {
  background: var(--surface-2); border: 1px solid rgba(255,255,255,0.08); color: var(--text);
}
.form-control:focus, .form-select:focus {
  background: var(--surface-2); border-color: var(--accent); color: var(--text);
  box-shadow: 0 0 0 0.2rem rgba(124,92,255,0.25);
}
.range-row { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.range-row label { flex: 0 0 90px; font-size: 0.85rem; color: var(--muted); }
.note-map { display: grid; grid-template-columns: repeat(4, 1fr); gap: 4px; font-size: 0.75rem; }
.note-map div {
  background: var(--surface-2); padding: 4px 6px; border-radius: 4px;
  text-align: center;
}
.note-map div span { color: var(--accent-2); font-weight: 600; }
.footer-bar {
  background: var(--surface);
  border-top: 1px solid rgba(255,255,255,0.08);
  padding: 12px 20px;
  display: flex; gap: 12px; flex-wrap: wrap; align-items: center;
  font-size: 0.85rem; color: var(--muted);
}
.kbd { background: var(--surface-2); padding: 2px 6px; border-radius: 4px; font-family: monospace; color: var(--text); font-size: 0.75rem; }
.rule-string {
  font-family: monospace; background: var(--surface-2); padding: 4px 8px; border-radius: 4px;
  color: var(--accent-2); font-weight: 600;
}
input[type=radio] { accent-color: var(--accent); }
h5 { font-weight: 600; margin-bottom: 12px; }
.section-title { color: var(--accent-2); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px; }
</style>
</head>
<body>

<nav class="navbar-sym">
  <div class="brand"><i class="bi bi-music-note-beamed"></i> CellularSymphony</div>
  <div class="badge-stat">Gen: <strong id="gen-stat">0</strong></div>
  <div class="badge-stat">Pop: <strong id="pop-stat">0</strong></div>
  <div class="badge-stat">Rule: <strong id="rule-stat">Conway</strong></div>
  <div class="badge-stat">Audio: <strong id="audio-stat">🔇</strong></div>
  <div style="flex:1"></div>
  <button id="play-btn" class="btn-grad"><i class="bi bi-play-fill"></i> Start</button>
  <div class="range-row" style="margin:0">
    <label>BPM</label>
    <input type="number" id="bpm" class="form-control form-control-sm" value="120" min="40" max="200" style="width:80px">
  </div>
  <div class="range-row" style="margin:0">
    <label>Scale</label>
    <select id="scale" class="form-select form-select-sm" style="width:120px">
      <option value="pentatonic">Pentatonic</option>
      <option value="major">Major</option>
      <option value="minor">Minor</option>
      <option value="chromatic">Chromatic</option>
      <option value="lydian">Lydian</option>
    </select>
  </div>
  <div class="range-row" style="margin:0">
    <label>Vol</label>
    <input type="range" id="vol" min="0" max="100" value="40" style="width:100px">
  </div>
</nav>

<div class="layout">
  <!-- LEFT: Pattern Library -->
  <div class="card-sym" style="max-height: calc(100vh - 180px); overflow-y: auto;">
    <h5><i class="bi bi-collection"></i> Pattern Library</h5>
    <div class="range-row">
      <label>X off</label><input type="number" id="x-off" class="form-control form-control-sm" value="35" style="width:70px">
      <label>Y off</label><input type="number" id="y-off" class="form-control form-control-sm" value="25" style="width:70px">
    </div>
    <div id="preset-list"></div>
  </div>

  <!-- CENTER: Canvas -->
  <div class="card-sym" style="display:flex; flex-direction:column; align-items:center;">
    <canvas id="grid" width="800" height="600"></canvas>
    <div style="margin-top:10px; color:var(--muted); font-size:0.85rem;">
      <span class="kbd">L-Click</span> paint &nbsp;
      <span class="kbd">R-Click</span> erase &nbsp;
      <span class="kbd">Space</span> play/pause &nbsp;
      <span class="kbd">N</span> step
    </div>
  </div>

  <!-- RIGHT: Audio & Ruleset -->
  <div class="card-sym" style="max-height: calc(100vh - 180px); overflow-y: auto;">
    <h5><i class="bi bi-sliders"></i> Audio & Rules</h5>
    <div class="section-title">Active Ruleset</div>
    <div id="active-rule-display" class="rule-string" style="margin-bottom:10px;">B3/S23</div>
    <div id="ruleset-list" style="margin-bottom:14px;"></div>

    <div class="section-title">Oscillator</div>
    <select id="osc-type" class="form-select form-select-sm" style="margin-bottom:10px;">
      <option value="sine">Sine</option>
      <option value="triangle" selected>Triangle</option>
      <option value="sawtooth">Sawtooth</option>
      <option value="square">Square</option>
    </select>

    <div class="range-row">
      <label>Duration</label>
      <input type="range" id="dur" min="50" max="500" value="200">
      <span id="dur-val" style="font-size:0.8rem;">200ms</span>
    </div>
    <div class="range-row">
      <label>Max Voices</label>
      <input type="number" id="voices" class="form-control form-control-sm" value="12" min="4" max="32" style="width:80px">
    </div>
    <div class="range-row">
      <label>Mode</label>
      <select id="poly-mode" class="form-select form-select-sm">
        <option value="chord">Chord</option>
        <option value="arp">Arpeggio</option>
      </select>
    </div>

    <div class="section-title" style="margin-top:14px;">Neighbor &rarr; Note</div>
    <div class="note-map" id="note-map"></div>
  </div>
</div>

<div class="footer-bar">
  <button class="btn-soft" id="step-btn"><i class="bi bi-skip-forward"></i> Step</button>
  <button class="btn-soft" id="clear-btn"><i class="bi bi-trash"></i> Clear</button>
  <button class="btn-soft" id="rand-btn"><i class="bi bi-shuffle"></i> Randomize</button>
  <input type="range" id="density" min="10" max="90" value="30" style="width:120px">
  <span id="density-val">30%</span>
  <button class="btn-soft" id="save-btn"><i class="bi bi-download"></i> Save</button>
  <div style="flex:1"></div>
  <span>Tick: <strong id="tick-ms">—</strong></span>
  <span>Density: <strong id="dens-stat">0%</strong></span>
</div>

<script>
const W = 80, H = 60, CELL = 10;
const canvas = document.getElementById('grid');
const ctx = canvas.getContext('2d');
let grid = Array.from({length:H}, _=>Array(W).fill(0));
let generation = 0;
let running = false;
let lastTick = 0;
let presets = [];
let rulesets = [];
let activeRule = null;
let audioCtx = null;
let masterGain = null;

const SCALES = {
  pentatonic: [0,3,5,7,10],
  major: [0,2,4,5,7,9,11],
  minor: [0,2,3,5,7,8,10],
  chromatic: [0,1,2,3,4,5,6,7,8,9,10,11],
  lydian: [0,2,4,6,7,9,11]
};
const BASE_NOTE = 220; // A3

function neighborToFreq(n) {
  const scaleName = document.getElementById('scale').value;
  const scale = SCALES[scaleName];
  const idx = scale[n % scale.length];
  const octave = Math.floor(n / scale.length);
  return BASE_NOTE * Math.pow(2, (idx + octave*12)/12);
}

function ensureAudio() {
  if (!audioCtx) {
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    masterGain = audioCtx.createGain();
    masterGain.gain.value = document.getElementById('vol').value / 100 * 0.5;
    masterGain.connect(audioCtx.destination);
    document.getElementById('audio-stat').textContent = '🔊';
  }
  // Resume if suspended (browser autoplay policy)
  if (audioCtx.state === 'suspended') {
    audioCtx.resume();
  }
}

function playTone(freq, duration, delay) {
  if (!audioCtx) return;
  delay = delay || 0;
  const t0 = audioCtx.currentTime + delay;
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();
  osc.type = document.getElementById('osc-type').value;
  osc.frequency.value = freq;
  gain.gain.setValueAtTime(0, t0);
  gain.gain.linearRampToValueAtTime(0.3, t0 + 0.01);
  gain.gain.exponentialRampToValueAtTime(0.001, t0 + duration / 1000);
  osc.connect(gain);
  gain.connect(masterGain);
  osc.start(t0);
  osc.stop(t0 + duration / 1000 + 0.05);
}

function sonify(aliveCells) {
  if (!audioCtx || !aliveCells || aliveCells.length === 0) return;
  const maxV = parseInt(document.getElementById('voices').value);
  const dur = parseInt(document.getElementById('dur').value);
  const mode = document.getElementById('poly-mode').value;
  const candidates = aliveCells.filter(c => c.neighbors >= 1 && c.neighbors <= 8);
  candidates.sort(() => Math.random() - 0.5);
  const chosen = candidates.slice(0, maxV);
  chosen.forEach((c, i) => {
    const freq = neighborToFreq(c.neighbors);
    const delay = mode === 'arp' ? i * (dur / 1000 / Math.max(maxV, 1)) : 0;
    playTone(freq, dur, delay);
  });
}

function drawGrid() {
  ctx.fillStyle = '#06080f';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      if (grid[y][x] === 1) {
        const n = countNeighbors(x, y);
        const hue = 200 + n * 22;
        ctx.fillStyle = `hsl(${hue}, 75%, 60%)`;
        ctx.fillRect(x*CELL+1, y*CELL+1, CELL-1, CELL-1);
      } else {
        ctx.fillStyle = '#1a1f2e';
        ctx.fillRect(x*CELL, y*CELL, CELL, CELL);
        ctx.fillStyle = '#06080f';
        ctx.fillRect(x*CELL+1, y*CELL+1, CELL-1, CELL-1);
      }
    }
  }
}

function countNeighbors(x, y) {
  let c = 0;
  for (let dy = -1; dy <= 1; dy++) {
    for (let dx = -1; dx <= 1; dx++) {
      if (dx === 0 && dy === 0) continue;
      const nx = (x + dx + W) % W;
      const ny = (y + dy + H) % H;
      c += grid[ny][nx];
    }
  }
  return c;
}

function updateStats() {
  let pop = 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) pop += grid[y][x];
  document.getElementById('gen-stat').textContent = generation;
  document.getElementById('pop-stat').textContent = pop;
  document.getElementById('dens-stat').textContent = Math.round(pop / (W * H) * 100) + '%';
}

// Canvas interaction
let mouseDown = false;
let paintMode = 1;
canvas.addEventListener('contextmenu', e => e.preventDefault());
canvas.addEventListener('mousedown', e => {
  ensureAudio();
  mouseDown = true;
  paintMode = e.button === 2 ? 0 : 1;
  paintAt(e);
});
canvas.addEventListener('mouseup', () => mouseDown = false);
canvas.addEventListener('mouseleave', () => mouseDown = false);
canvas.addEventListener('mousemove', e => { if (mouseDown) paintAt(e); });

function paintAt(e) {
  const r = canvas.getBoundingClientRect();
  const scaleX = canvas.width / r.width;
  const scaleY = canvas.height / r.height;
  const x = Math.floor((e.clientX - r.left) * scaleX / CELL);
  const y = Math.floor((e.clientY - r.top) * scaleY / CELL);
  if (x < 0 || y < 0 || x >= W || y >= H) return;
  if (grid[y][x] === paintMode) return;
  grid[y][x] = paintMode;
  fetch('/api/grid/cell', {
    method: 'PATCH', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({x, y, state: paintMode})
  });
  drawGrid();
  updateStats();
}

async function stepOnce() {
  const t0 = performance.now();
  const res = await fetch('/api/grid/step', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({steps: 1})
  });
  const data = await res.json();
  grid = data.grid;
  generation = data.generation;
  const t1 = performance.now();
  document.getElementById('tick-ms').textContent = Math.round(t1 - t0) + 'ms';
  drawGrid();
  updateStats();
  sonify(data.alive_cells || []);
}

function loop(ts) {
  if (!running) return;
  const bpm = parseInt(document.getElementById('bpm').value);
  const interval = 60000 / bpm;
  if (ts - lastTick > interval) {
    lastTick = ts;
    stepOnce();
  }
  requestAnimationFrame(loop);
}

document.getElementById('play-btn').addEventListener('click', () => {
  ensureAudio();
  running = !running;
  document.getElementById('play-btn').innerHTML = running
    ? '<i class="bi bi-pause-fill"></i> Pause'
    : '<i class="bi bi-play-fill"></i> Start';
  if (running) { lastTick = performance.now(); requestAnimationFrame(loop); }
});

document.getElementById('step-btn').addEventListener('click', () => { ensureAudio(); stepOnce(); });
document.getElementById('clear-btn').addEventListener('click', async () => {
  const res = await fetch('/api/grid/reset', {method: 'POST'});
  const data = await res.json();
  grid = data.grid; generation = 0; drawGrid(); updateStats();
});
document.getElementById('rand-btn').addEventListener('click', async () => {
  const density = parseInt(document.getElementById('density').value) / 100;
  const res = await fetch('/api/grid/randomize', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({density})
  });
  const data = await res.json();
  grid = data.grid; generation = 0; drawGrid(); updateStats();
});
document.getElementById('density').addEventListener('input', e => {
  document.getElementById('density-val').textContent = e.target.value + '%';
});
document.getElementById('dur').addEventListener('input', e => {
  document.getElementById('dur-val').textContent = e.target.value + 'ms';
});
document.getElementById('vol').addEventListener('input', e => {
  if (masterGain) masterGain.gain.value = e.target.value / 100 * 0.5;
});
document.getElementById('save-btn').addEventListener('click', () => {
  const blob = new Blob([JSON.stringify({grid, generation, ruleset: activeRule ? activeRule.id : null}, null, 2)], {type: 'application/json'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'cellular-pattern.json';
  a.click();
});

document.addEventListener('keydown', e => {
  if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
  if (e.code === 'Space') { e.preventDefault(); document.getElementById('play-btn').click(); }
  if (e.key === 'n' || e.key === 'N') { stepOnce(); }
  if (e.key === 'c' || e.key === 'C') { document.getElementById('clear-btn').click(); }
  if (e.key === 'r' || e.key === 'R') { document.getElementById('rand-btn').click(); }
});

async function loadPresets() {
  const res = await fetch('/api/presets');
  const data = await res.json();
  presets = data.presets;
  const container = document.getElementById('preset-list');
  const cats = {};
  presets.forEach(p => { (cats[p.category] = cats[p.category] || []).push(p); });
  container.innerHTML = '';
  Object.keys(cats).forEach(cat => {
    const h = document.createElement('div');
    h.className = 'cat-header';
    h.textContent = cat;
    container.appendChild(h);
    cats[cat].forEach(p => {
      const card = document.createElement('div');
      card.className = 'preset-card';
      const thumb = document.createElement('div');
      thumb.className = 'thumb';
      const cellSet = new Set(p.cells.map(c => `${c[0]},${c[1]}`));
      for (let ty = 0; ty < 8; ty++) {
        for (let tx = 0; tx < 8; tx++) {
          const d = document.createElement('div');
          if (cellSet.has(`${tx},${ty}`)) d.className = 'on';
          thumb.appendChild(d);
        }
      }
      const info = document.createElement('div');
      info.innerHTML = `<h6>${p.name}</h6><small>${p.description}</small>`;
      card.appendChild(thumb);
      card.appendChild(info);
      card.addEventListener('click', async () => {
        const xo = parseInt(document.getElementById('x-off').value);
        const yo = parseInt(document.getElementById('y-off').value);
        const res2 = await fetch('/api/preset/load', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({preset_id: p.id, x_offset: xo, y_offset: yo})
        });
        const d2 = await res2.json();
        grid = d2.grid; generation = 0; drawGrid(); updateStats();
      });
      container.appendChild(card);
    });
  });
}

async function loadRulesets() {
  const res = await fetch('/api/rulesets');
  const data = await res.json();
  rulesets = data.rulesets;
  activeRule = rulesets.find(x => x.id === data.active) || rulesets[0];
  const list = document.getElementById('ruleset-list');
  list.innerHTML = '';
  rulesets.forEach(rs => {
    const lbl = document.createElement('label');
    lbl.style.display = 'block';
    lbl.style.marginBottom = '4px';
    lbl.style.cursor = 'pointer';
    lbl.style.fontSize = '0.85rem';
    lbl.innerHTML = `<input type="radio" name="rs" value="${rs.id}" ${rs.id === data.active ? 'checked' : ''}> ${rs.name}`;
    lbl.querySelector('input').addEventListener('change', async () => {
      await fetch('/api/ruleset', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ruleset_id: rs.id})
      });
      activeRule = rs;
      updateRuleDisplay();
    });
    list.appendChild(lbl);
  });
  updateRuleDisplay();
}

function updateRuleDisplay() {
  if (!activeRule) return;
  const bs = `B${activeRule.born.join('')}/S${activeRule.survive.join('')}`;
  document.getElementById('active-rule-display').textContent = bs;
  document.getElementById('rule-stat').textContent = activeRule.name;
}

function renderNoteMap() {
  const map = document.getElementById('note-map');
  const scaleName = document.getElementById('scale').value;
  const scale = SCALES[scaleName];
  const NAMES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'];
  map.innerHTML = '';
  for (let n = 1; n <= 8; n++) {
    const idx = scale[n % scale.length];
    const oct = Math.floor(n / scale.length);
    const d = document.createElement('div');
    d.innerHTML = `n=${n}<br><span>${NAMES[idx]}${3 + oct}</span>`;
    map.appendChild(d);
  }
}
document.getElementById('scale').addEventListener('change', renderNoteMap);

async function init() {
  await loadPresets();
  await loadRulesets();
  renderNoteMap();
  const res = await fetch('/api/grid');
  const data = await res.json();
  grid = data.grid;
  generation = data.generation;
  drawGrid();
  updateStats();
}
init();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)