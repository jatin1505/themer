#!/usr/bin/env python3
"""themer: switch Ubuntu GNOME looks. CLI: apply|save|undo|reset|shortcut|install|check|cursor|list|ui"""
import ast, base64, colorsys, json, mimetypes, os, re, shutil, subprocess, sys, tarfile, threading, urllib.parse, urllib.request, webbrowser, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import yaml

ROOT = Path(__file__).parent
WIN = None
URL = "http://127.0.0.1:8765"
IMG = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
THEMES = ROOT / "themes"
STATE = Path.home() / ".config/themer"; STATE.mkdir(parents=True, exist_ok=True)
IF = "org.gnome.desktop.interface"; BG = "org.gnome.desktop.background"
KEYS = {"gtk_theme": (IF, "gtk-theme"), "icon_theme": (IF, "icon-theme"),
        "cursor_theme": (IF, "cursor-theme"), "color_scheme": (IF, "color-scheme"),
        "shell_theme": ("org.gnome.shell.extensions.user-theme", "name"),
        "font": (IF, "font-name"),
        "sound_theme": ("org.gnome.desktop.sound", "theme-name")}
TELA = {0: "red", 25: "orange", 50: "yellow", 120: "green", 180: "grey", 210: "blue", 270: "purple", 320: "pink"}

def gs_get(s, k):
    r = subprocess.run(["gsettings", "get", s, k], capture_output=True, text=True)
    return r.stdout.strip().strip("'") if r.returncode == 0 else None

def gs_set(s, k, v):
    subprocess.run(["gsettings", "set", s, k, v], capture_output=True)

def ok(v): return v not in (None, "", "TODO")

def blurred(f):
    """Dark, blurred, downsized copy of a wallpaper for the app background (cached)."""
    c = STATE / "cache"; c.mkdir(exist_ok=True)
    out = c / f"{f.stem}-{int(f.stat().st_mtime)}.jpg"
    if not out.exists():
        from PIL import Image, ImageEnhance, ImageFilter
        im = Image.open(f).convert("RGB"); im.thumbnail((1600, 1000))
        ImageEnhance.Brightness(im.filter(ImageFilter.GaussianBlur(18))).enhance(.5).save(out, quality=85)
    return out.read_bytes()

TANGO = ["#2e3436", "#cc0000", "#4e9a06", "#c4a000", "#3465a4", "#75507b", "#06989a", "#d3d7cf",
         "#555753", "#ef2929", "#8ae234", "#fce94f", "#729fcf", "#ad7fa8", "#34e2e2", "#eeeeec"]
HUES = {1: 0, 2: 120, 3: 55, 4: 215, 5: 300, 6: 180}   # ANSI slot -> hue (red, green, yellow, blue, magenta, cyan)
_rgb = lambda h: tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
_hex = lambda c: "#%02x%02x%02x" % tuple(max(0, min(255, round(x))) for x in c)
_mix = lambda a, b, t: _hex(tuple(x + (y - x) * t for x, y in zip(_rgb(a), _rgb(b))))

def palette_for(t):
    """16-colour terminal palette from bg/fg/accent (used when a theme gives no palette)."""
    bg, fg, ac = t["bg"], t["fg"], t.get("accent")
    p = list(TANGO); p[0] = _mix(bg, fg, .12); p[7] = _mix(bg, fg, .8); p[8] = _mix(bg, fg, .35); p[15] = fg
    if ok(ac) and re.fullmatch(r"#[0-9a-fA-F]{6}", str(ac)):
        h = colorsys.rgb_to_hsv(*(x / 255 for x in _rgb(ac)))[0] * 360
        slot = min(HUES, key=lambda i: min(abs(HUES[i] - h), 360 - abs(HUES[i] - h)))
        p[slot] = ac; p[slot + 8] = _mix(ac, "#ffffff", .3)       # the accent becomes the matching ANSI colour
    return p

VSC = Path.home() / ".config/Code/User/settings.json"

def vscode_get():
    try:
        m = re.search(r'"workbench\.colorTheme"\s*:\s*"([^"]*)"', VSC.read_text()); return m.group(1) if m else None
    except OSError: return None

def vscode_set(name):
    """Change only workbench.colorTheme; comments and other settings are left untouched."""
    if not VSC.exists(): return
    s = VSC.read_text(); bak = STATE / "vscode-settings.bak"
    if not bak.exists(): bak.write_text(s)
    val = json.dumps(name)
    new, n = re.subn(r'("workbench\.colorTheme"\s*:\s*)"[^"]*"', lambda m: m.group(1) + val, s, count=1)
    if not n: new = s.replace("{", '{\n    "workbench.colorTheme": ' + val + ",", 1)
    VSC.write_text(new)

TINT = .07                                   # how much theme colour is mixed into VS Code's own surfaces
BLOCK = re.compile(r"[ \t]*// themer:begin.*?// themer:end[ \t]*\n?", re.S)

def vscode_tint_get():
    try:
        m = re.search(r"// themer:begin accent=(#[0-9a-fA-F]{6})", VSC.read_text()); return m.group(1) if m else None
    except OSError: return None

def vscode_tint(accent, light=False):
    """Slight tint of the accent on VS Code's side bar, activity bar, title bar and status bar, plus the accent
    on focus, buttons and badges. Kept between themer:begin/end markers; an empty accent removes it."""
    if not VSC.exists(): return
    s = BLOCK.sub("", VSC.read_text()); old = s
    if ok(accent) and re.fullmatch(r"#[0-9a-fA-F]{6}", str(accent)):
        if '"workbench.colorCustomizations"' in s: print("themer: VS Code already has colorCustomizations, tint skipped")
        else:
            surf, edit = ("#f8f8f8", "#ffffff") if light else ("#181818", "#1f1f1f")
            tinted, a = _mix(surf, accent, TINT), _mix(accent, edit, .15)
            on = "#000000" if sum(w * x for w, x in zip((.299, .587, .114), _rgb(a))) > 150 else "#ffffff"
            c = {k: tinted for k in ("activityBar.background", "sideBar.background", "titleBar.activeBackground",
                                     "titleBar.inactiveBackground", "statusBar.background", "statusBar.noFolderBackground")}
            c.update({k: a for k in ("tab.activeBorderTop", "focusBorder", "progressBar.background", "activityBarBadge.background", "button.background")})
            c.update({"button.foreground": on, "activityBarBadge.foreground": on})
            blk = f'    // themer:begin accent={accent}\n    "workbench.colorCustomizations": ' + json.dumps(c, indent=4).replace("\n", "\n    ") + ',\n    // themer:end\n'
            s = s.replace("{", "{\n" + blk, 1)
    if s != old or BLOCK.search(VSC.read_text()): VSC.write_text(s)

def install_sound(src):
    """Optional notification sound: a tiny sound theme that overrides GNOME's new-notification sound."""
    src = ROOT / Path(str(src)).expanduser()
    if not src.is_file(): return False
    d = Path.home() / ".local/share/sounds/themer"; (d / "stereo").mkdir(parents=True, exist_ok=True)
    (d / "index.theme").write_text("[Sound Theme]\nName=themer\nInherits=freedesktop\nDirectories=stereo\n\n[stereo]\nOutputProfile=stereo\n")
    for old in (d / "stereo").glob("message-new-instant.*"): old.unlink()
    shutil.copy(src, d / "stereo" / ("message-new-instant" + src.suffix.lower())); return True

def import_cursor(data, filename):
    """Unpack a cursor theme archive (.tar.xz/.tar.gz/.zip) into ~/.icons; returns the theme names."""
    dest = Path.home() / ".icons"; dest.mkdir(exist_ok=True)
    tmp = STATE / "cursor-import"; shutil.rmtree(tmp, ignore_errors=True); (tmp / "x").mkdir(parents=True)
    pkg = tmp / "pkg"; pkg.write_bytes(data); out = tmp / "x"
    if filename.lower().endswith(".zip"):
        with zipfile.ZipFile(pkg) as z:
            if any(n.startswith("/") or ".." in Path(n).parts for n in z.namelist()): raise ValueError("Unsafe path in archive")
            z.extractall(out)
    else:
        with tarfile.open(pkg) as t: t.extractall(out, filter="data")
    names = []
    for c in list(out.glob("*/cursors")) + list(out.glob("*/*/cursors")):
        target = dest / c.parent.name; shutil.rmtree(target, ignore_errors=True); shutil.copytree(c.parent, target); names.append(c.parent.name)
    shutil.rmtree(tmp, ignore_errors=True)
    if not names: raise ValueError("No cursor theme found (expected a folder containing 'cursors')")
    return sorted(set(names))

def issues(t, inst):
    """Problems that would stop a theme from applying fully."""
    out = []
    for k, cat in (("gtk_theme", "gtk"), ("icon_theme", "icons"), ("cursor_theme", "cursors"), ("shell_theme", "shell")):
        v = t.get(k)
        if ok(v) and v not in inst[cat]: out.append(f"{k} '{v}' is not installed")
    if not t.get("wp_path"): out.append("no wallpaper file found")
    if not t.get("icon_path"): out.append("no icon.* in the theme folder")
    tt = t.get("terminal") or {}
    for k in ("bg", "fg"):
        if ok(tt.get(k)) and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(tt[k])): out.append(f"terminal {k} must look like #rrggbb")
    if tt.get("palette") and (not isinstance(tt["palette"], list) or len(tt["palette"]) != 16): out.append("terminal palette needs 16 colours")
    return out

ICON_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#171316"/>'
            '<circle cx="32" cy="27" r="14" fill="#c0503a"/><circle cx="32" cy="27" r="6" fill="#f3ece6"/>'
            '<circle cx="16" cy="51" r="4" fill="#8fa3b8"/><circle cx="32" cy="51" r="4" fill="#c9a227"/><circle cx="48" cy="51" r="4" fill="#7fb069"/></svg>')

def install_launcher():
    """Activities/app-grid launcher with an icon, plus the Super+Shift+Up shortcut."""
    apps = Path.home() / ".local/share/applications"; apps.mkdir(parents=True, exist_ok=True)
    ic = Path.home() / ".local/share/icons/hicolor/scalable/apps"; ic.mkdir(parents=True, exist_ok=True)
    (ic / "themer.svg").write_text(ICON_SVG)
    (apps / "themer.desktop").write_text(f'[Desktop Entry]\nType=Application\nName=Themer\nComment=Switch your whole desktop look in one click\n'
        f'Exec={sys.executable} "{ROOT / "themer.py"}" ui\nIcon=themer\nTerminal=false\nCategories=Utility;Settings;\nStartupWMClass=themer\n')
    for cmd in (["update-desktop-database", str(apps)], ["gtk-update-icon-cache", "-f", "-t", str(Path.home() / ".local/share/icons/hicolor")]):
        try: subprocess.run(cmd, capture_output=True)
        except OSError: pass
    install_shortcut(); print("Installed launcher: search for 'Themer' in Activities.")

def term_path():
    u = gs_get("org.gnome.Terminal.ProfilesList", "default")
    return f"org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:{u}/" if u else None

def terminal_snapshot():
    s = term_path()
    if not s: return None
    return {"bg": gs_get(s, "background-color"), "fg": gs_get(s, "foreground-color"),
            "accent": gs_get(s, "cursor-background-color"), "stock": gs_get(s, "use-theme-colors"), "palette": gs_get(s, "palette")}

def apply_terminal(t):
    """GNOME Terminal default profile: background, foreground and cursor colour."""
    s = term_path()
    if not s or not isinstance(t, dict): return
    if t.get("stock") == "true": gs_set(s, "use-theme-colors", "true"); return
    if not (ok(t.get("bg")) and ok(t.get("fg"))): return
    gs_set(s, "use-theme-colors", "false"); gs_set(s, "background-color", t["bg"]); gs_set(s, "foreground-color", t["fg"])
    try:
        pal = t.get("palette")
        if not isinstance(pal, (list, str)) or (isinstance(pal, list) and len(pal) != 16): pal = palette_for(t)
        gs_set(s, "palette", pal if isinstance(pal, str) else str(pal))
    except Exception: pass
    if ok(t.get("accent")):
        gs_set(s, "cursor-colors-set", "true"); gs_set(s, "cursor-background-color", t["accent"]); gs_set(s, "cursor-foreground-color", t["bg"])

def snapshot():
    d = {k: gs_get(*sk) for k, sk in KEYS.items()}
    d["wallpaper"] = (gs_get(BG, "picture-uri-dark") or "").removeprefix("file://")
    d["terminal"] = terminal_snapshot(); d["vscode_theme"] = vscode_get(); d["vscode_tint"] = vscode_tint_get()
    return d

def apply_values(d):
    tt = d.get("terminal")
    if isinstance(tt, dict) and not ok(tt.get("accent")) and ok(d.get("accent")): tt = {**tt, "accent": d["accent"]}
    apply_terminal(tt)
    if ok(d.get("vscode_theme")):
        vscode_set(d["vscode_theme"]); tint = d.get("vscode_tint")
        vscode_tint(d.get("accent") if tint is True else tint, "light" in str(d["vscode_theme"]).lower())
    for k, sk in KEYS.items():
        if ok(d.get(k)): gs_set(*sk, d[k])
    if ok(d.get("wallpaper")):
        uri = "file://" + str(d["wallpaper"])
        gs_set(BG, "picture-uri", uri); gs_set(BG, "picture-uri-dark", uri)

def themes():
    out = {}
    for f in sorted(THEMES.glob("*.yaml")):
        if f.stem.startswith("_"): continue
        try: t = yaml.safe_load(f.read_text())
        except yaml.YAMLError as e: t = None; print(f"themer: cannot read {f.name}: {e}", file=sys.stderr)
        if not isinstance(t, dict):
            print(f"themer: skipping {f.name} (empty or invalid)", file=sys.stderr); continue
        t["id"] = f.stem; t["group"] = t.get("group") or "other"
        d = THEMES / f.stem
        t["shots"] = sorted(p.name for p in (d / "screenshots").glob("*")) if (d / "screenshots").is_dir() else []
        m = next(iter(sorted(d.glob('music.*'))), None); t['music'] = m.name if m else None
        wp = next(iter(sorted(d.glob("wallpaper.*"))), None)
        if not wp and ok(t.get("wallpaper")):
            c = (ROOT / Path(str(t["wallpaper"])).expanduser()).resolve(); wp = c if c.is_file() else None
        ic = next(iter(sorted(d.glob("icon.*"))), None)
        url = lambda x: "/file?p=" + urllib.parse.quote(str(x.resolve())) if x else None
        t["wp_path"] = str(wp.resolve()) if wp else None; t["wp_url"] = url(wp); t["icon_url"] = url(ic)
        t["bg_url"] = "/bg?p=" + urllib.parse.quote(str(wp.resolve())) if wp else None
        t["icon_path"] = str(ic.resolve()) if ic else None
        out[f.stem] = t
    try: order = json.loads((THEMES / "_order.json").read_text())
    except Exception: order = []
    rank = {k: i for i, k in enumerate(order)}
    return dict(sorted(out.items(), key=lambda kv: (rank.get(kv[0], len(rank)), kv[0])))   # saved order, new themes last

ACC = ["gdbus", "call", "--system", "--dest", "org.freedesktop.Accounts", "--object-path"]

def set_avatar(path):
    """Account picture shown on the login and lock screens (via AccountsService, no root needed)."""
    try:
        r = subprocess.run(ACC + [f"/org/freedesktop/Accounts/User{os.getuid()}", "--method",
                           "org.freedesktop.Accounts.User.SetIconFile", str(path or "")], capture_output=True)
        return r.returncode == 0
    except OSError: return False

def save_avatar_original():
    o = STATE / "avatar-original"
    if o.exists(): return
    try:
        r = subprocess.run(ACC + [f"/org/freedesktop/Accounts/User{os.getuid()}", "--method", "org.freedesktop.DBus.Properties.Get",
                           "org.freedesktop.Accounts.User", "IconFile"], capture_output=True, text=True)
        m = re.search(r"'([^']+)'", r.stdout); src = Path(m.group(1)) if m else Path.home() / ".face"
        if src.is_file(): shutil.copy(src, o)
    except OSError: pass

def restore_avatar():
    o = STATE / "avatar-original"; set_avatar(o if o.exists() else "")

def current_id():
    """Last theme applied through themer; if none yet, the theme that best matches the live settings."""
    p = STATE / "current.json"
    if p.exists():
        try: return json.loads(p.read_text())["id"]
        except Exception: pass
    snap, best, score = snapshot(), None, 0
    for i, t in themes().items():
        sc = sum(1 for k in ("gtk_theme", "icon_theme", "cursor_theme") if ok(t.get(k)) and t.get(k) == snap.get(k))
        if sc > score: best, score = i, sc
    return best

def group_file():
    p = THEMES / "_groups.yaml"
    return (yaml.safe_load(p.read_text()) if p.exists() else None) or {}

def groups():
    g = group_file(); order = [(k, (v or {}).get("name", k.title())) for k, v in g.items()]; seen = {k for k, _ in order}
    for t in themes().values():
        if t["group"] not in seen: order.append((t["group"], t["group"].title())); seen.add(t["group"])
    return [{"id": k, "name": n} for k, n in sorted(order, key=lambda x: x[0] == "other")]

def apply(tid):
    t = themes()[tid]
    gd = group_file().get(t.get("group")) or {}      # font and cursor shared across a group
    for k in ("font", "cursor_theme"):
        if not ok(t.get(k)) and ok(gd.get(k)): t[k] = gd[k]
    (STATE / "previous.json").write_text(json.dumps({**snapshot(), "_id": current_id()}))
    if t.get("wp_path"): t["wallpaper"] = t["wp_path"]
    snd = t.get("notification_sound"); nf = next(iter(sorted((THEMES / tid).glob("notification.*"))), None)
    if (ok(snd) or nf) and install_sound(snd if ok(snd) else nf): t["sound_theme"] = "themer"
    apply_values(t)
    (STATE / "current.json").write_text(json.dumps({"id": tid}))
    if t.get("icon_path"): save_avatar_original(); set_avatar(t["icon_path"])

def undo():
    p = STATE / "previous.json"
    if p.exists():
        d = json.loads(p.read_text()); apply_values(d)
        c = STATE / "current.json"
        if d.get("_id"): c.write_text(json.dumps({"id": d["_id"]}))
        else: c.unlink(missing_ok=True)
        prev = themes().get(d.get("_id") or "", {})
        set_avatar(prev["icon_path"]) if prev.get("icon_path") else restore_avatar()

def save(tid, extra=None):
    t = {"name": tid, **snapshot(), **(extra or {})}
    (THEMES / tid).mkdir(exist_ok=True)
    (THEMES / f"{tid}.yaml").write_text(yaml.safe_dump(t, sort_keys=False))

REV = 0   # id of the newest "Revert" notification; older ones are ignored

def seen_ids():
    """Themes whose first Apply you already confirmed. Existing themes count as confirmed the first time this runs."""
    p = STATE / "confirmed.json"
    if not p.exists(): p.write_text(json.dumps(list(themes())))
    try: return set(json.loads(p.read_text()))
    except Exception: return set()

def confirm(tid, yes=True):
    s = seen_ids(); (s.add if yes else s.discard)(tid); (STATE / "confirmed.json").write_text(json.dumps(sorted(s)))

def after_apply(tid, n):
    """Quiet flow for themes you already trust: minimise the window and offer Revert in a notification."""
    try: WIN.minimize()
    except Exception: pass
    name = themes().get(tid, {}).get("name", tid)
    try:
        r = subprocess.run(["notify-send", "-a", "Themer", "-i", "themer", "-A", "revert=Revert", "-w", "-t", "15000",
                            f"{name} applied", "Click Revert to go back to your previous look."], capture_output=True, text=True, timeout=1800)
        if r.stdout.strip() == "revert" and n == REV: undo()
    except (OSError, subprocess.TimeoutExpired): pass

def reset():
    """Back to stock Ubuntu look (previous look is saved first, so Undo works)."""
    (STATE / "previous.json").write_text(json.dumps({**snapshot(), "_id": current_id()}))
    (STATE / "current.json").unlink(missing_ok=True)
    for sk in KEYS.values(): subprocess.run(["gsettings", "reset", *sk], capture_output=True)
    for k in ("picture-uri", "picture-uri-dark"): subprocess.run(["gsettings", "reset", BG, k], capture_output=True)
    ts = term_path()
    for k in ("use-theme-colors", "background-color", "foreground-color", "cursor-colors-set", "cursor-background-color", "cursor-foreground-color", "palette"):
        if ts: subprocess.run(["gsettings", "reset", ts, k], capture_output=True)
    restore_avatar()

def install_shortcut():
    """Super+Shift+Up -> run themer (a second launch just raises the open window)."""
    base = "org.gnome.settings-daemon.plugins.media-keys"
    path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/themer/"
    r = subprocess.run(["gsettings", "get", base, "custom-keybindings"], capture_output=True, text=True).stdout
    lst = ast.literal_eval(r.replace("@as", "").strip() or "[]")
    if path not in lst: lst.append(path)
    gs_set(base, "custom-keybindings", str(lst))
    s = f"{base}.custom-keybinding:{path}"; script = ROOT / "themer.py"
    gs_set(s, "name", "themer"); gs_set(s, "command", f"sh -c '{sys.executable} \"{script}\" ui >> {STATE}/shortcut.log 2>&1'"); gs_set(s, "binding", "<Super><Shift>Up")
    gs_set("org.gnome.desktop.wm.keybindings", "move-to-monitor-up", "[]")  # frees the default Super+Shift+Up
    print("Shortcut set: Super+Shift+Up. If it does nothing, read", STATE / "shortcut.log")

def trash(*paths):
    """Move to the desktop Trash (recoverable) instead of deleting."""
    for p in paths:
        if Path(p).exists():
            try: ok_ = subprocess.run(["gio", "trash", str(p)], capture_output=True).returncode == 0
            except OSError: ok_ = False
            if not ok_: raise RuntimeError(f"Could not move {Path(p).name} to Trash")

def installed():
    def names(dirs, need=None):
        s = set()
        for d in dirs:
            p = Path(d).expanduser()
            if p.is_dir():
                s |= {x.name for x in p.iterdir() if x.is_dir() and (not need or (x / need).exists())}
        return sorted(s)
    ic = ["~/.icons", "~/.local/share/icons", "/usr/share/icons"]
    return {"gtk": names(["~/.themes", "~/.local/share/themes", "/usr/share/themes"], "gtk-3.0"),
            "icons": names(ic, "index.theme"), "cursors": names(ic, "cursors"),
            "shell": names(["~/.themes", "~/.local/share/themes", "/usr/share/themes"], "gnome-shell")}

def autofill(img_path):
    """Dominant colour -> accent hex + nearest Tela folder colour."""
    from PIL import Image
    im = Image.open(img_path).convert("RGB"); im.thumbnail((120, 120))
    best, score = (128, 128, 128), -1
    for n, c in im.quantize(8).convert("RGB").getcolors(10000) or []:
        pass
    for n, c in im.quantize(8).convert("RGB").getcolors(10000):
        h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
        sc = n * s * (0.3 + v)          # favour frequent, saturated, not-too-dark
        if sc > score: best, score = c, sc
    h = colorsys.rgb_to_hsv(*(x / 255 for x in best))[0] * 360
    col = min(TELA, key=lambda a: min(abs(a - h), 360 - abs(a - h)))
    return {"accent": "#%02x%02x%02x" % best, "icon_theme": f"Tela-{TELA[col]}"}

def data_file(url, dest):
    dest.write_bytes(base64.b64decode(url.split(",", 1)[1]))

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, ctype="application/json", code=200):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def send_file(self, f):
        """Serve a file with HTTP Range support (needed for audio looping/seeking in the web view)."""
        data = f.read_bytes(); n = len(data); code, start, end = 200, 0, n - 1
        r = self.headers.get("Range", "")
        if r.startswith("bytes="):
            a, _, b = r[6:].partition("-")
            start, end = (n - int(b), n - 1) if not a else (int(a), min(int(b), n - 1) if b else n - 1)
            code = 206
        chunk = data[start:end + 1]
        try:
            self.send_response(code)
            self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
            self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", str(len(chunk)))
            if code == 206: self.send_header("Content-Range", f"bytes {start}-{end}/{n}")
            self.end_headers(); self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError): pass

    def do_GET(self):
        p = self.path.split("?")[0]
        if self.path.startswith("/bg?p="):
            f = Path(urllib.parse.unquote(self.path[6:])).resolve()
            if f.is_file() and Path.home() in f.parents and f.suffix.lower() in IMG:
                try: return self.send(blurred(f), "image/jpeg")
                except Exception: return self.send(f.read_bytes(), mimetypes.guess_type(f.name)[0])
            return self.send({"error": "not found"}, code=404)
        if self.path.startswith("/file?p="):
            f = Path(urllib.parse.unquote(self.path[8:])).resolve()
            if f.is_file() and Path.home() in f.parents and f.suffix.lower() in IMG:
                return self.send(f.read_bytes(), mimetypes.guess_type(f.name)[0])
            return self.send({"error": "not found"}, code=404)
        if p == "/": return self.send((ROOT / "ui/index.html").read_bytes(), "text/html")
        if p == "/api/themes":
            inst = installed(); return self.send({k: {**v, "issues": issues(v, inst)} for k, v in themes().items()})
        if p == "/api/current": return self.send({"id": current_id()})
        if p == "/api/installed": return self.send(installed())
        if p == "/api/groups": return self.send(groups())
        if p == "/api/raise":
            try: WIN.restore(); WIN.show(); WIN.on_top = True; WIN.on_top = False
            except Exception: pass
            return self.send({"ok": True})
        if p.startswith("/fonts/") and (ROOT / "ui" / p[1:]).is_file():
            return self.send((ROOT / "ui" / p[1:]).read_bytes(), "font/woff2")
        f = (THEMES / p.removeprefix("/assets/")).resolve()
        if p.startswith("/assets/") and THEMES in f.parents and f.is_file():
            return self.send_file(f)
        self.send({"error": "not found"}, code=404)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        p = self.path
        if p == "/api/apply":
            global REV
            first = body["id"] not in seen_ids(); apply(body["id"]); REV += 1
            if not first: threading.Timer(.4, after_apply, (body["id"], REV)).start()
            return self.send({"ok": True, "first": first})
        if p == "/api/confirm": confirm(body.get("id")); return self.send({"ok": True})
        if p == "/api/undo": undo(); return self.send({"ok": True})
        if p == "/api/cursor":
            try: return self.send({"names": import_cursor(base64.b64decode(body["file"].split(",", 1)[1]), body.get("name", "cursor.tar.xz"))})
            except Exception as e: return self.send({"error": str(e)})
        if p == "/api/order":
            known = themes(); ids = [i for i in body.get("order", []) if isinstance(i, str) and i in known]
            (THEMES / "_order.json").write_text(json.dumps(ids)); return self.send({"ok": True})
        if p == "/api/reset": reset(); return self.send({"ok": True})
        if p == "/api/quit":
            self.send({"ok": True}); threading.Timer(0.2, lambda: os._exit(0)).start(); return
        if p == "/api/autofill":
            tmp = STATE / "wp.tmp"; data_file(body["wallpaper"], tmp)
            try: return self.send(autofill(tmp))
            except Exception as e: return self.send({"error": str(e)})
        if p == "/api/delete":
            tid = body.get("id")
            if tid not in themes(): return self.send({"error": "Unknown theme"}, code=404)
            if tid == current_id(): return self.send({"error": "That theme is currently applied."}, code=409)
            try: trash(THEMES / f"{tid}.yaml", THEMES / tid); return self.send({"ok": True})
            except Exception as e: return self.send({"error": str(e)}, code=500)
        if p == "/api/save":
            try:
                tid = body.get("id") or "".join(c for c in body["name"].lower().replace(" ", "-") if c.isalnum() or c == "-")
                if body.get("id") and tid not in themes(): return self.send({"error": "Unknown theme"}, code=404)
                d = THEMES / tid; d.mkdir(exist_ok=True); yf = THEMES / f"{tid}.yaml"
                t = yaml.safe_load(yf.read_text()) if yf.exists() else {"wallpaper": "TODO", "color_scheme": "prefer-dark"}
                for key, pat, name in (("wallpaper", "wallpaper.*", "wallpaper.jpg"), ("icon", "icon.*", "icon.png")):
                    if body.get(key): trash(*d.glob(pat)); data_file(body[key], d / name)
                t["name"] = body["name"]
                if not yf.exists() and body.get("group"): t["group"] = body["group"]
                for k in ("accent", "gtk_theme", "icon_theme", "cursor_theme", "shell_theme"):
                    if body.get(k): t[k] = body[k]
                yf.write_text(yaml.safe_dump(t, sort_keys=False)); confirm(tid, False); return self.send({"id": tid})   # edited or new: ask "Keep?" again
            except Exception as e: return self.send({"error": str(e)}, code=500)
        self.send({"error": "not found"}, code=404)

def main(a):
    global WIN
    c = a[0] if a else "ui"
    if c == "list": print(*themes(), sep="\n")
    elif c == "apply": apply(a[1])
    elif c == "save": save(a[1])
    elif c == "undo": undo()
    elif c == "reset": reset()
    elif c == "install": install_launcher()
    elif c == "cursor":
        for f in a[1:]: print(*import_cursor(Path(f).expanduser().read_bytes(), f), sep="\n")
    elif c == "check":
        inst, bad = installed(), 0
        for i, t in themes().items():
            iss = issues(t, inst); bad += bool(iss); print("OK  " if not iss else "WARN", i); [print("      -", x) for x in iss]
        sys.exit(1 if bad else 0)
    elif c == "shortcut": install_shortcut()
    elif c == "ui":
        try: urllib.request.urlopen(URL + "/api/raise", timeout=1); return   # already running: raise it
        except Exception: pass
        srv = ThreadingHTTPServer(("127.0.0.1", 8765), H)
        try: import webview
        except ImportError:
            threading.Timer(0.5, lambda: webbrowser.open(URL)).start()
            print("pywebview not installed, opening in browser:", URL); srv.serve_forever(); return
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try: WIN = webview.create_window("themer", URL, maximized=True)
        except TypeError: WIN = webview.create_window("themer", URL, width=1400, height=850)
        webview.start()
    else: print(__doc__)

if __name__ == "__main__": main(sys.argv[1:])