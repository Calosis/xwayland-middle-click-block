#!/bin/sh
set -eu
cd "$(dirname "$0")"
name=xwayland-middle-click-block
unit=$name.service
config=${XDG_CONFIG_HOME:-"$HOME/.config"}
service=$config/systemd/user/$unit
desktop=$config/autostart/$name.desktop
binary=$HOME/.local/bin/$name

fail() {
    echo "$*" >&2
    exit 1
}

case ${1:-install} in
    install|--firefox|--discord|--jetbrains) ;;
    --uninstall)
        if [ -f "$service" ]; then
            systemctl --user disable --now "$unit"
            rm -f "$service"
            systemctl --user daemon-reload
        fi
        if [ -f "$desktop" ] && cmp -s "$name.desktop" "$desktop"; then
            rm -f "$desktop"
        fi
        rm -f "$binary"
        echo "Removed $name. Any manually launched copy will exit at logout."
        exit 0 ;;
    -h|--help) echo "Usage: ./install.sh [--firefox] [--discord] [--jetbrains] or ./install.sh --uninstall"; exit 0 ;;
    *) fail "Usage: ./install.sh [--firefox] [--discord] [--jetbrains] or ./install.sh --uninstall" ;;
esac

for option in "$@"; do
    case "$option" in
        --firefox|--discord|--jetbrains|install) ;;
        *) fail "Unknown option: $option" ;;
    esac
done

systemctl --user is-active --quiet graphical-session.target ||
    fail "Run from your graphical desktop without sudo. See README.md for XDG autostart."
if [ -f "$desktop" ] && ! cmp -s "$name.desktop" "$desktop"; then
    fail "Move the customized $desktop aside before switching to systemd."
fi

if [ -f Cargo.toml ]; then
    if ! command -v cargo >/dev/null && [ -f "$HOME/.cargo/env" ]; then
        . "$HOME/.cargo/env"
    fi
    command -v cargo >/dev/null || fail "Install Rust and Cargo first. See README.md."
    cargo build --locked --release --offline --target-dir target
    source_bin=$PWD/target/release/$name
else
    source_bin=$PWD/bin/$name
fi

# Check both environments without changing the user's selection.
"$source_bin" --check
systemd-run --user --quiet --wait --pipe --collect "$source_bin" --check ||
    fail "The user service cannot access XWayland. See README.md for XDG autostart."

for option in "$@"; do
    if [ "$option" != install ]; then
        "$source_bin" "$option" block
    fi
done

install -Dm755 "$source_bin" "$binary"
install -Dm644 "$unit" "$service"
systemctl --user daemon-reload
systemctl --user enable "$unit"
systemctl --user restart "$unit"
systemctl --user is-active --quiet "$unit" ||
    fail "Startup failed. Check journalctl --user -u $unit"
if [ -f "$desktop" ]; then
    rm -f "$desktop"
    echo "Removed the old login launcher. An existing launcher process may remain until logout."
fi
echo "Running and enabled at graphical login. Check with systemctl --user status $unit"
