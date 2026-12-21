# themer

Switch your whole Ubuntu GNOME look in one click: wallpaper, GTK and shell theme, icons, cursor, terminal colours, VS Code theme, and the account picture on your lock screen. Each look is a small YAML file plus a few images, so adding a new one takes minutes.

Built for stock Ubuntu 24.04 (GNOME 46, Wayland). No background service, no AI: it only runs while its window is open.

## Features

- One window with a blurred wallpaper background, a character icon per theme, **Preview** (screenshots) and **Apply**
- **Undo** and **Reset to Ubuntu default**
- The first Apply of a new or edited theme asks "Keep this theme?" and reverts by itself after 15 seconds. After that, Apply minimises the window and shows a notification with a **Revert** button (uses `notify-send`; GNOME keeps it in the notification list, so Revert stays available until you dismiss it)
- Theme Builder (the **+** button): upload a wallpaper and icon, pick installed themes from dropdowns, auto-fill the accent colour from the wallpaper
- Right-click an icon to **Edit** or **Delete** (Delete moves files to Trash and is blocked for the applied theme)
- Drag icons to reorder them, or use Alt+Left / Alt+Right
- Optional music per theme, played only while that theme is selected
- Optional notification sound per theme
- Import cursor themes from the Theme Builder or the command line
- `check` command and warning badges that spot missing images or themes that are not installed
- Super+Shift+Up opens the app (or brings the open window forward)

## Install

```bash
sudo apt install python3-yaml python3-pil python3-webview gstreamer1.0-plugins-bad gstreamer1.0-libav
git clone https://github.com/jatin1505/themer && cd themer
bash install_themes.sh          # Colloid themes, Tela icons, shell-theme extension (log out and in once afterwards)
python3 themer.py install       # adds Themer to Activities and binds Super+Shift+Up
python3 themer.py               # or just run it
```

Without `python3-webview` the app opens in your browser instead. Cursor themes such as Bibata are downloaded manually (put the `.tar.xz` in `~/themer-assets/cursors/` and re-run `install_themes.sh`, or import it from the Theme Builder).

## Adding a theme

Create `themes/<id>.yaml` and a folder `themes/<id>/`:

```
themes/
  silksong.yaml
  silksong/
    wallpaper.png        any image extension; also becomes your desktop wallpaper
    icon.png             square; used in the selector and as your account picture
    music.mp3            optional
    notification.wav     optional notification sound (.wav or .oga)
    screenshots/         optional; 1-desktop.png, 2-files.png ... shown by Preview
```

```yaml
name: Hornet
accent: '#c0503a'
gtk_theme: Colloid-Red-Dark
shell_theme: Colloid-Red-Dark     # needs the User Themes extension
icon_theme: Tela-red
cursor_theme: Bibata-Modern-Ice
color_scheme: prefer-dark         # or prefer-light
font: Cantarell 11                # optional
vscode_theme: Dracula Official    # optional, the VS Code theme must be installed
vscode_tint: true                 # optional: very slight tint of the accent on VS Code's panels
notification_sound: TODO          # optional path, or just add notification.* to the folder
terminal:
  bg: '#271d20'
  fg: '#fcdfc5'
  accent: '#c0503a'               # cursor colour; also becomes the matching ANSI colour
  palette: []                     # optional list of 16 colours; made automatically when left out
```

Any value left as `TODO` is skipped. Names must match what is installed (`ls ~/.themes ~/.local/share/icons`).

## Commands

| Command | What it does |
|---|---|
| `python3 themer.py` / `ui` | open the app |
| `apply <id>` | apply a theme from the terminal |
| `undo` | restore the look from before the last Apply |
| `reset` | back to stock Ubuntu (Undo can bring your theme back) |
| `save <id>` | write your current settings into a new theme file |
| `check` | report missing images and themes that are not installed |
| `cursor <archive>` | import a cursor theme into `~/.icons` |
| `install` | add the launcher and the Super+Shift+Up shortcut |
| `shortcut` | only the shortcut |
| `list` | list theme ids |

Keys in the app: Left / Right select, Alt+Left / Alt+Right move the selected theme, right-click or Menu key for Edit and Delete.

## Notes

- Terminal colours apply to the default GNOME Terminal profile.
- Shell themes can break after GNOME updates. If the top bar looks wrong, use Reset or run `python3 themer.py reset` from a terminal (Ctrl+Alt+T).
- The lock screen shows your account picture and wallpaper. A custom login-screen background is not supported (it needs root).
- Brave and other Chromium browsers may ignore GTK themes; use their Classic appearance mode.
- If an extension such as Blur my Shell overrides Quick Settings colours, disable its Quick Settings option.
- Wallpapers, icons and music you add belong to their owners. Do not publish them unless you have the rights.

## Credits

[Colloid GTK theme](https://github.com/vinceliuice/Colloid-gtk-theme) and [Tela icon theme](https://github.com/vinceliuice/Tela-icon-theme) by vinceliuice, [Bibata cursors](https://github.com/ful1e5/Bibata_Cursor) by ful1e5.