#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
bin=target/release/xwayland-middle-click-block
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME=$tmp XDG_CONFIG_HOME=$tmp/.config
unset DISPLAY
root=$XDG_CONFIG_HOME/mozilla/firefox
profile="$root/my profile"
file=$profile/user.js
mkdir -p "$profile"
printf '[Profile0]\nPath=my profile\n' > "$root/profiles.ini"
touch "$profile/prefs.js"
printf 'user_pref("other", 1);' > "$file"
"$bin" --firefox block
"$bin" --firefox block
printf 'user_pref("other", 1);\nuser_pref("middlemouse.paste", false);\n' | cmp - "$file"
"$bin" --firefox allow
printf 'user_pref("other", 1);\nuser_pref("middlemouse.paste", true);\n' | cmp - "$file"

mkdir "$root/second"
touch "$root/second/prefs.js"
printf '[Profile1]\nPath=second\n' >> "$root/profiles.ini"
if "$bin" --firefox block; then exit 1; fi
test ! -e "$root/second/user.js"
"$bin" --firefox block "$root/second"
grep -Fx 'user_pref("middlemouse.paste", false);' "$root/second/user.js"
rm "$root/second/user.js"
ln -s "$file" "$root/second/user.js"
if "$bin" --firefox block "$root/second"; then exit 1; fi
grep -Fx 'user_pref("middlemouse.paste", true);' "$file"
