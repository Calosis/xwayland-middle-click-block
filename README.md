# XWayland Middle Click Block

Stops standard middle-click paste in XWayland apps on KDE Plasma and GNOME.
Middle-click still opens links and closes tabs. Ctrl+C and Ctrl+V work as usual.

## Install the Fedora RPM (x86_64)

Download the Fedora 44 RPM from [GitHub Releases](https://github.com/Calosis/xwayland-middle-click-block/releases/latest).
If switching from the per-user installer, run `./install.sh --uninstall` from
that installation first. From the download folder in your Wayland session, run

```sh
sudo dnf install ./xwayland-middle-click-block-*.x86_64.rpm
systemctl --user daemon-reload
/usr/bin/xwayland-middle-click-block --check
systemctl --user enable --now xwayland-middle-click-block.service
```

Enable the service separately for each user. For the optional settings below,
replace `~/.local/bin/` with `/usr/bin/`. Restore any JetBrains settings before
removing the RPM. Each user should disable the service before removal.

```sh
systemctl --user disable --now xwayland-middle-click-block.service
sudo dnf remove xwayland-middle-click-block
```

## Build and release

On Fedora, install the build tools and run the script as your regular user.

```sh
sudo dnf install rpm-build rust cargo gcc tar gzip libX11 libXfixes
./rpm.sh
```

Find the RPM under `target/rpm/<architecture>/`. Use `./package.sh` for the
portable archive. [GitHub Actions](https://github.com/Calosis/xwayland-middle-click-block/actions)
builds both on pushes and pull requests. To publish, update the version in
`Cargo.toml` and `Cargo.lock`, commit, and push a matching tag such as `v0.1.0`.
After both jobs pass, GitHub Releases publishes the unsigned RPM, archive and
`SHA256SUMS`. Run `sha256sum -c SHA256SUMS` with all three files together.

## Install or update without an RPM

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

## Discord (optional)

Run `./install.sh --discord` to disable middle-click paste in native
Wayland Discord. Combine options with `./install.sh --firefox --discord --jetbrains`.
This option requires Python 3.9+ and a native `discord.desktop` launcher.
Flatpak and wrapper commands are unsupported.

| Action | Command |
| --- | --- |
| Apply or refresh the patch | `~/.local/bin/xwayland-middle-click-block --discord block` |
| Undo the patch before uninstalling | `~/.local/bin/xwayland-middle-click-block --discord allow` |

**Quit Discord from the tray and reopen it from the app menu** after changes.
The patch sets `--ozone-platform=wayland` and
`--blink-settings=middleClickPasteAllowed=false` in your user launcher
and existing login entry. It leaves system files and login preferences alone.
Run `block` again if Discord rewrites its login entry. The `allow` command
restores commands changed by the patch and removes an unchanged user copy
created by it. Flags you already set manually remain in place.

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
