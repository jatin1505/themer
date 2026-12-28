#!/usr/bin/env bash
# One-time (re-runnable) setup: installs GTK themes, Tela icons, cursors and the shell-theme extension
# into your user folders, so themer's dropdowns have everything ready. Safe to run again.
set -e
sudo apt update
sudo apt install -y git sassc gnome-themes-extra gtk2-engines-murrine gnome-shell-extensions python3-pil python3-yaml
mkdir -p ~/themer-assets/cursors && cd ~/themer-assets

# --- GTK + shell themes (Colloid): installs to ~/.themes ---
# Pinned: newer releases use CSS that GTK 4.14 (Ubuntu 24.04) can't parse, which floods syslog.
COLLOID_TAG=2024-06-18
[ -d Colloid-gtk-theme ] || git clone --depth 1 https://github.com/vinceliuice/Colloid-gtk-theme
( cd Colloid-gtk-theme
  git fetch --depth 1 origin tag "$COLLOID_TAG"
  git checkout -f -q "$COLLOID_TAG"
  ./install.sh -t default red green yellow grey -c dark       # dark variants of five colours
  ./install.sh -t green -c light                              # light green for Maomao
  ./install.sh -t grey -c dark --tweaks nord float                  # cold grey-blue for Hollow Knight
  ./install.sh -n hornet -t red -c dark                      # Silksong and Kaguya
)

# --- Icons (Tela folder colours): installs to ~/.local/share/icons ---
[ -d Tela-icon-theme ] || git clone --depth 1 https://github.com/vinceliuice/Tela-icon-theme
( cd Tela-icon-theme && ./install.sh red green yellow grey blue black )

# --- Cursors: download Bibata (or any) .tar.xz into ~/themer-assets/cursors, they get unpacked here ---
mkdir -p ~/.icons
for f in cursors/*.tar.xz; do [ -e "$f" ] && tar -xf "$f" -C ~/.icons; done

# --- Let themer change the shell theme ---
gnome-extensions enable user-theme@gnome-shell-extensions.gcampax.github.com || true
echo "Done. Log out and back in once, then run: python3 themer.py ui"