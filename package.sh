#!/bin/sh
set -eu
cd "$(dirname "$0")"
name=xwayland-middle-click-block
cargo build --locked --release --offline --target-dir target
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
install -Dm755 "target/release/$name" "$stage/$name/bin/$name"
cp README.md install.sh "$name.service" "$name.desktop" "$stage/$name/"
archive="target/$name-linux-$(uname -m).tar.gz"
tar -C "$stage" -czf "$archive" "$name"
echo "$archive"
