"""Patch native Discord desktop entries without changing system files."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

MARK = "X-MiddleClickBlock-Discord="
PASTE = "middleClickPasteAllowed=false"


def patch(command):
    # Preserve the original quoting and field codes after the executable.
    match = re.fullmatch(r'("[^"]+"|\S+)(.*)', command)
    if not match or Path(match[1].strip('"')).name.lower() != "discord":
        raise ValueError("Expected a native Discord executable")
    exe, args = match.groups()
    for key, value in (("ozone-platform", "wayland"), ("blink-settings", PASTE)):
        prefix = "--" + key + "="
        options, sep, rest = args.partition(" -- ")
        found = re.findall(r'(?<!\S)' + prefix + r'([^\s"]+)(?=\s|$)', options)
        if options.count("--" + key + "=") != len(found) or len(found) > 1:
            raise ValueError(f"Unsupported {key} syntax")
        if found:
            if key == "blink-settings":
                settings = [s for s in found[0].split(",")
                            if not s.startswith("middleClickPasteAllowed=")]
                value = ",".join(settings + [PASTE])
            options = options.replace(prefix + found[0], prefix + value, 1)
            args = options + sep + rest
        else:
            exe += " " + prefix + value
    return exe + args


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def configure(path, source, block):
    if path.is_symlink():
        raise ValueError(f"Refusing to replace symlink {path}")
    text = source.read_bytes().decode()
    lines = text.splitlines(keepends=True)
    section = False
    commands, markers = [], []
    for i, line in enumerate(lines):
        if line.startswith("["):
            section = line.strip() == "[Desktop Entry]"
        if section and line.startswith("Exec="):
            commands.append(i)
        if section and line.startswith(MARK):
            markers.append(i)
    if not block and not markers:
        return
    if len(commands) != 1 or len(markers) > 1:
        raise ValueError(f"Expected one Discord desktop entry in {source}")
    i = commands[0]
    command = lines[i][5:].rstrip("\r\n")
    ending = lines[i][5 + len(command):]
    original = command
    created = digest(text) if source != path else None
    if markers:
        original, created = json.loads(base64.b64decode(lines[markers[0]][len(MARK):]))
        if command != patch(original):
            raise ValueError(f"Discord command changed since patching {path}")
        if block:
            return
        lines[markers[0]] = ""
        lines[i] = "Exec=" + original + ending
        if created == digest("".join(lines)):
            return path, None
    else:
        updated = patch(command)
        if command == updated:
            return
        metadata = base64.b64encode(json.dumps([original, created]).encode()).decode()
        lines[i] = MARK + metadata + "\nExec=" + updated + ending
    return path, "".join(lines)


def main():
    block = sys.argv[1] == "block"
    data = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
    config = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
    menu = data / "applications/discord.desktop"
    login = config / "autostart/discord.desktop"
    source = menu
    if block and not menu.exists():
        dirs = (os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
        source = next((p for d in dirs if d.startswith("/")
                       if (p := Path(d) / "applications/discord.desktop").is_file()), None)
        if not source:
            raise ValueError("No native discord.desktop found")
    changes = []
    for path, src in ((menu, source), (login, login)):
        if src.is_file():
            change = configure(path, src, block)
            if change:
                changes.append(change)
    for path, content in changes:
        if content is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp.write(content.encode())
        os.chmod(tmp.name, path.stat().st_mode & 0o777 if path.exists() else 0o644)
        os.replace(tmp.name, path)
    print("Quit Discord from the tray and reopen from the app menu." if changes
          else "No Discord launcher changes needed.")


try:
    main()
except (OSError, ValueError, TypeError) as error:
    sys.exit(f"Discord: {error}")
