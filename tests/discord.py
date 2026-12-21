import os
from pathlib import Path
import subprocess
import tempfile

binary = Path(__file__).resolve().parents[1] / "target/release/xwayland-middle-click-block"
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp + "/config",
               XDG_DATA_HOME=tmp + "/user data", XDG_DATA_DIRS=tmp + "/system")

    def run(action, success=True):
        result = subprocess.run([binary, "--discord", action], env=env)
        assert (result.returncode == 0) == success

    menu = root / "user data/applications/discord.desktop"
    system = root / "system/applications/discord.desktop"
    login = root / "config/autostart/discord.desktop"
    header = "[Desktop Entry]\nName=Discord\nType=Application\nExec="
    original = header + "/usr/bin/discord --url -- %u\n[Desktop Action Extra]\nExec=extra\n"
    run("block", False)
    system.parent.mkdir(parents=True)
    system.write_text(original)
    run("block")
    assert not login.exists()
    assert system.read_text() == original
    patched = menu.read_text()
    assert " --ozone-platform=wayland --blink-settings=middleClickPasteAllowed=false --url -- %u" in patched
    assert "Exec=extra" in patched
    login.parent.mkdir(parents=True)
    auto = header + "/usr/share/discord/discord\nHidden=true\n"
    login.write_text(auto)
    run("block")
    assert menu.read_text() == patched
    assert "middleClickPasteAllowed=false" in login.read_text()
    assert "Hidden=true" in login.read_text()
    run("allow")
    assert not menu.exists()
    assert login.read_text() == auto
    custom = header + '"/opt/My App/Discord" --ozone-platform=x11 --blink-settings=foo=true,middleClickPasteAllowed=true'
    menu.write_text(custom)
    run("block")
    assert "--ozone-platform=wayland --blink-settings=foo=true,middleClickPasteAllowed=false" in menu.read_text()
    run("allow")
    assert menu.read_text() == custom
    menu.write_text(header + "flatpak run com.discordapp.Discord")
    run("block", False)
    assert login.read_text() == auto
