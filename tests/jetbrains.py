import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

binary = Path(__file__).resolve().parents[1] / "target/release/xwayland-middle-click-block"
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / ".config/JetBrains"
    env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=str(root.parent), XDG_CURRENT_DESKTOP="KDE")

    def run(*args, expected=0):
        result = subprocess.run([binary, "--jetbrains", *args], env=env)
        assert result.returncode == expected

    idea = root / "IntelliJIdea2026.3"
    web = root / "WebStorm2026.3"
    for profile in (idea, web):
        (profile / "options/linux").mkdir(parents=True)
    terminal = idea / "options/terminal.xml"
    terminal.write_text('<application><component name="TerminalOptionsProvider">'
                        '<option name="myPasteOnMiddleMouseButton" value="true"/>'
                        '<option name="myOther" value="123"/></component></application>')
    keys = idea / "options/linux/keymap.xml"
    keys.write_text('<application><component name="KeymapManager">'
                    '<active_keymap name="custom"/></component></application>')
    custom = idea / "keymaps/custom.xml"
    custom.parent.mkdir()
    source = '''<keymap version="1" name="custom" parent="Default for KDE">
        <action id="EditorPasteFromX11"><mouse-shortcut keystroke="button2"/>
        <keyboard-shortcut first-keystroke="shift INSERT"/></action>
        <action id="$Paste"><keyboard-shortcut first-keystroke="ctrl V"/></action>
    </keymap>'''
    custom.write_text(source)
    run("block")
    run("block")
    assert 'name="myPasteOnMiddleMouseButton" value="false"' in terminal.read_text()
    assert 'name="myOther" value="123"' in terminal.read_text()
    name = ET.parse(keys).find(".//active_keymap").get("name")
    scheme = Path("keymaps") / (name + ".xml")
    assert "button2" not in (idea / scheme).read_text()
    assert "shift INSERT" in (idea / scheme).read_text()
    assert "ctrl V" in (idea / scheme).read_text()
    assert ET.parse(web / scheme).getroot().get("parent") == "Default for KDE"
    run("allow")
    assert custom.read_text() == source
    assert 'active_keymap name="custom"' in keys.read_text()
    assert 'name="myPasteOnMiddleMouseButton" value="true"' in terminal.read_text()
    assert "myPasteOnMiddleMouseButton" not in (web / "options/terminal.xml").read_text()
    assert "active_keymap" not in (web / "options/linux/keymap.xml").read_text()
    (idea / ".lock").touch()
    run("block", idea, expected=1)
    assert not (idea / scheme).exists()
    terminal.write_text("<invalid")
    (idea / ".lock").unlink()
    run("block", idea, expected=1)
    assert terminal.read_text() == "<invalid"
