#!/usr/bin/env python3
"""One-time helper: gives each of the five original themes VS Code's own default theme with a very slight tint of the accent (nothing to install), and a hand-made 16-colour terminal palette. Run it from the project folder:
    python3 add_editor_colors.py
Edit the values afterwards in themes/<id>.yaml if you want different colours."""
from pathlib import Path
import yaml

DATA = {
    "silksong": ("Default Dark Modern", ["#2a1e21", "#c0503a", "#8a9a5b", "#e0a458", "#6b8fa3", "#b5657b", "#5fa8a0", "#d9c3b0",
                         "#5a4a4d", "#e06b50", "#a6b872", "#f2bd6e", "#89aec2", "#d17f95", "#7cc4bb", "#fcdfc5"]),
    "hollow-knight": ("Default Dark Modern", ["#1a1f29", "#b4637a", "#7fa28b", "#c2b280", "#8fa3b8", "#9a8fb5", "#7fb3b5", "#cfd8e3",
                                "#4a5568", "#cf7f94", "#9bc0a8", "#dccf9c", "#aebfd2", "#b6abd0", "#9ccfd1", "#f2f6fa"]),
    "loki": ("Default Dark Modern", ["#18201a", "#b5543f", "#5f9e5a", "#c9a227", "#4f8a8b", "#8f6f9e", "#4fa38a", "#d8d0b4",
                                "#4a5a4c", "#d8745c", "#7fc277", "#e3c04a", "#6fb0b1", "#ab8bb9", "#6fc4a8", "#efe8cf"]),
    "maomao": ("Default Light Modern", ["#243026", "#c4685c", "#7fb069", "#d9b95b", "#6a9fb5", "#b48ead", "#6fb5a3", "#d6e2cf",
                               "#4d5f50", "#dc857a", "#9cc888", "#e8cd7e", "#8bb9cb", "#c9a6c3", "#8fcdbd", "#f0f7ea"]),
    "kaguya": ("Default Dark Modern", ["#171a2b", "#b3263e", "#5f8f7a", "#c9a45c", "#4f6fb5", "#8a5a9c", "#4f8fa8", "#d6cdd2",
                                       "#4a4f6a", "#d4475d", "#7fb59c", "#e0be78", "#6f8fd4", "#a97cba", "#6fb0c9", "#f0e6e8"]),
}
for tid, (vscode, palette) in DATA.items():
    f = Path("themes") / f"{tid}.yaml"
    if not f.exists(): print("skipped (no file):", tid); continue
    t = yaml.safe_load(f.read_text()) or {}
    term = t.get("terminal") or {}
    if not term.get("accent") and t.get("accent"): term["accent"] = t["accent"]   # also fixes a mis-indented accent
    term["palette"] = palette
    t["terminal"] = term; t["vscode_theme"] = vscode; t["vscode_tint"] = True   # original VS Code theme plus a slight tint of the accent
    f.write_text(yaml.safe_dump(t, sort_keys=False)); print("updated:", tid)