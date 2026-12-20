"""Embedded in the executable. Only the optional JetBrains command needs Python."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

NAME = "XWayland No Middle Paste"
PREF = "myPasteOnMiddleMouseButton"


def read_xml(path, tag="application"):
    if path.is_symlink():
        raise ValueError(f"refusing to replace symlink {path}")
    if not path.exists():
        return ET.Element(tag)
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    root = ET.parse(path, parser).getroot()
    if root.tag != tag:
        raise ValueError(f"unexpected root in {path}")
    return root


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        try:
            file.write(data)
            file.close()
            os.replace(file.name, path)
        finally:
            Path(file.name).unlink(missing_ok=True)


def xml(root):
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8")


def child(root, tag, name):
    node = root.find(f"./{tag}[@name='{name}']")
    return node if node is not None else ET.SubElement(root, tag, name=name)


def default_keymap():
    desktop = os.getenv("XDG_CURRENT_DESKTOP", "").upper().split(":")
    for name in ("KDE", "GNOME"):
        if name in desktop:
            return "Default for " + name
    return "Default for XWin"


def make_scheme(folder, previous):
    # Copy a custom scheme so its shortcuts and bundled parent stay intact.
    scheme = ET.Element("keymap", version="1", parent=previous or default_keymap())
    for path in folder.glob("*.xml"):
        other = read_xml(path, "keymap")
        if other.get("name") == NAME:
            raise ValueError(f"keymap name already in use in {path}")
        if previous and other.get("name") == previous:
            scheme = other
    scheme.set("name", NAME)
    action = scheme.find("./action[@id='EditorPasteFromX11']")
    if action is None:
        ET.SubElement(scheme, "action", id="EditorPasteFromX11")
    # Preserve keyboard shortcuts and modified clicks in copied schemes.
    for action in scheme.findall("action"):
        if action.get("id") in ("EditorPasteFromX11", "$Paste", "EditorPaste", "Terminal.PasteSelection", "Terminal.Paste"):
            for shortcut in action.findall("mouse-shortcut"):
                if shortcut.get("keystroke", "").lower() == "button2":
                    action.remove(shortcut)
    return scheme


def configure(profile, block):
    options = profile / "options"
    if not options.is_dir():
        raise ValueError("expected an IDE config directory containing options/")
    state = profile / ".xwayland-middle-click-block.json"
    if not block and not state.exists():
        return "no changes to restore"
    if (profile / ".lock").exists():
        raise ValueError("close the IDE first")
    terminal = options / "terminal.xml"
    keymap = options / "linux/keymap.xml"
    if not keymap.exists() and (options / "keymap.xml").exists():
        keymap = options / "keymap.xml"
    scheme = profile / "keymaps" / (NAME + ".xml")
    term = read_xml(terminal)
    keys = read_xml(keymap)
    provider = child(term, "component", "TerminalOptionsProvider")
    paste = child(provider, "option", PREF)
    manager = child(keys, "component", "KeymapManager")
    active = manager.find("active_keymap")
    if active is None and block:
        active = ET.SubElement(manager, "active_keymap")
    if state.exists():
        original = json.loads(state.read_text())
    else:
        if scheme.exists() or scheme.is_symlink() or active.get("name") == NAME:
            raise ValueError("existing keymap conflicts with the blocker")
        original = {"keymap": active.get("name"), "terminal": paste.get("value")}
        new_scheme = make_scheme(scheme.parent, original["keymap"])
        data = xml(new_scheme)
        original["digest"] = hashlib.sha256(data).hexdigest()
        save(state, json.dumps(original).encode())
        save(scheme, data)
    if block:
        if active.get("name") not in (NAME, original["keymap"]):
            raise ValueError("keymap changed since blocking. Run --jetbrains allow first")
        if not scheme.is_file():
            save(scheme, xml(make_scheme(scheme.parent, original["keymap"])))
        active.set("name", NAME)
        paste.set("value", "false")
    else:
        if active is not None and active.get("name") == NAME:
            if original["keymap"] is None:
                manager.remove(active)
            else:
                active.set("name", original["keymap"])
        if original["terminal"] is None:
            provider.remove(paste)
        else:
            paste.set("value", original["terminal"])
    save(terminal, xml(term))
    save(keymap, xml(keys))
    if not block:
        if scheme.exists() and not scheme.is_symlink():
            data = scheme.read_bytes()
            if hashlib.sha256(data).hexdigest() != original["digest"]:
                # Keep edits made in the IDE while the temporary map was active.
                with tempfile.NamedTemporaryFile(dir=scheme.parent, prefix=NAME,
                                                 suffix=".bak", delete=False) as backup:
                    backup.write(data)
                    print(f"Saved edited keymap to {backup.name}")
            scheme.unlink()
        state.unlink()
    return "blocked" if block else "restored"


def profiles():
    if len(sys.argv) == 3:
        return [Path(sys.argv[2])]
    home = Path.home()
    roots = [Path(os.getenv("XDG_CONFIG_HOME") or home / ".config") / "JetBrains"]
    roots.extend(home.glob(".var/app/com.jetbrains.*/config/JetBrains"))
    roots.extend(home.glob("snap/*/current/.config/JetBrains"))
    return sorted({d.resolve() for root in roots for d in root.glob("*")
                   if (d / "options").is_dir() and not d.is_symlink()})


targets = profiles()
if not targets:
    sys.exit("No IDE settings found. Supply an IDE config directory after block or allow.")
failed = False
for target in targets:
    try:
        print(f"{target}: {configure(target, sys.argv[1] == 'block')}")
    except (OSError, ValueError, KeyError, ET.ParseError) as error:
        print(f"{target}: {error}", file=sys.stderr)
        failed = True
sys.exit(int(failed))
