#!/bin/sh
set -eu
cd "$(dirname "$0")"
name=xwayland-middle-click-block
version=$(sed -n 's/^version = "\(.*\)"$/\1/p' Cargo.toml)
top=$(mktemp -d)
trap 'rm -rf "$top"' EXIT
mkdir -p "$top/SOURCES" target/rpm
tar --transform="s,^,$name-$version/," -czf "$top/SOURCES/$name-$version.tar.gz" \
    Cargo.toml Cargo.lock src README.md "$name.service"
rpmbuild -bb --define "_topdir $top" --define "app_version $version" \
    --define "_rpmdir $PWD/target/rpm" "$name.spec"
