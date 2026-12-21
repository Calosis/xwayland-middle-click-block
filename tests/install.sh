#!/bin/sh
# Exercise the packaged installer without contacting a real session.
set -eu
cd "$(dirname "$0")/.."
name=xwayland-middle-click-block
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
tar -xzf "target/$name-linux-$(uname -m).tar.gz" -C "$tmp"
cd "$tmp/$name"
export HOME="$tmp/test user" XDG_CONFIG_HOME="$tmp/test config" PATH="$tmp:$PATH"
cat > "$tmp/systemctl" <<'MOCK'
#!/bin/sh
echo "$*" >> "$HOME/calls"
MOCK
printf '%s\n' '#!/bin/sh' 'exit "${CHECK_STATUS:-0}"' > "$tmp/systemd-run"
cat > "bin/$name" <<'MOCK'
#!/bin/sh
case "$*" in
    --check) ;;
    "--firefox block") touch "$HOME/firefox" ;;
    "--discord block") touch "$HOME/discord" ;;
    "--jetbrains block") touch "$HOME/jetbrains" ;;
    *) exit 1 ;;
esac
MOCK
chmod +x "$tmp/systemctl" "$tmp/systemd-run"
mkdir -p "$HOME" "$XDG_CONFIG_HOME/autostart"
desktop="$XDG_CONFIG_HOME/autostart/$name.desktop"
service="$XDG_CONFIG_HOME/systemd/user/$name.service"
binary="$HOME/.local/bin/$name"
cp "$name.desktop" "$desktop"
if CHECK_STATUS=1 ./install.sh; then exit 1; fi
test -f "$desktop"
test ! -e "$binary"
./install.sh
test ! -e "$desktop"
cmp "$name.service" "$service"
test -x "$binary"
grep -Fx -- "--user enable $name.service" "$HOME/calls"
test ! -e "$HOME/firefox"
test ! -e "$HOME/discord"
test ! -e "$HOME/jetbrains"
./install.sh --firefox --jetbrains --discord
test -f "$HOME/discord"
test -f "$HOME/jetbrains"
test -f "$HOME/firefox"
test "$(grep -Fxc -- "--user restart $name.service" "$HOME/calls")" = 2
./install.sh --uninstall
grep -Fx -- "--user disable --now $name.service" "$HOME/calls"
test ! -e "$service"
test ! -e "$binary"
