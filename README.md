# XWayland Middle Click Block

Stops standard middle-click paste in XWayland apps on KDE Plasma and GNOME.
Middle-click still opens links and closes tabs. Ctrl+C and Ctrl+V work as usual.

## Install or update

Run from this folder in a Wayland desktop terminal, without sudo.

```sh
./install.sh
```

The installer builds the program from source or uses the bundled binary.
It starts a systemd user service immediately and enables it at login.

If you need build tools on Fedora, run this first. Skip `rust cargo` if you use rustup.

```sh
sudo dnf install rust cargo gcc glibc-devel libX11 libXfixes xorg-x11-server-Xwayland
```

## Firefox (optional)

Run `./install.sh --firefox` to also disable paste in Firefox, including native Wayland.
**Restart Firefox** after changing this setting.

```sh
~/.local/bin/xwayland-middle-click-block --firefox block
~/.local/bin/xwayland-middle-click-block --firefox allow
```

Choose one command. It sets `middlemouse.paste` in the profile’s `user.js` and
persists after uninstall. For multiple profiles, append the **Root Directory**
from `about:profiles` to the command.

## JetBrains IDEs (optional)

Close all IDEs, then run `./install.sh --jetbrains` to disable middle-click paste
in editors and terminals. Use `./install.sh --firefox --jetbrains` for both.
This option needs Python 3.9+.

| Action | Command |
| --- | --- |
| Block in all detected IDEs | `~/.local/bin/xwayland-middle-click-block --jetbrains block` |
| Restore previous settings | `~/.local/bin/xwayland-middle-click-block --jetbrains allow` |

The blocker selects a separate keymap. Run `allow` before uninstalling to
switch back. Run `block` again after adding a new IDE or version.

## Manage

| Action | Command |
| --- | --- |
| Check status | `systemctl --user status xwayland-middle-click-block` |
| Pause until next login | `systemctl --user stop xwayland-middle-click-block` |
| Resume | `systemctl --user start xwayland-middle-click-block` |
| Uninstall | `./install.sh --uninstall` |

The blocker clears the X11 PRIMARY selection. This can also affect Shift+Insert
and apps that share selections with Wayland. Apps with their own paste handling
may still paste.

## If systemd can't access XWayland

Use XDG autostart instead. From the source folder, run these commands and log back in.

```sh
cargo build --release --locked
install -Dm755 target/release/xwayland-middle-click-block "$HOME/.local/bin/xwayland-middle-click-block"
install -Dm644 xwayland-middle-click-block.desktop "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/xwayland-middle-click-block.desktop"
```
