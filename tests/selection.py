"""Run with python3 tests/selection.py after cargo build --release."""
import ctypes as c
import os
from pathlib import Path
import subprocess as sp
import time

binary = Path(__file__).resolve().parents[1] / "target/release/xwayland-middle-click-block"
x = c.CDLL("libX11.so.6")
D, U, I = c.c_void_p, c.c_ulong, c.c_int


def bind(name, result, *args):
    fn = getattr(x, name)
    fn.restype, fn.argtypes = result, args
    return fn


connect = bind("XOpenDisplay", D, c.c_char_p)
root = bind("XDefaultRootWindow", U, D)
create = bind("XCreateSimpleWindow", U, D, U, I, I, I, I, I, U, U)
atom = bind("XInternAtom", U, D, c.c_char_p, I)
set_owner = bind("XSetSelectionOwner", I, D, U, U, U)
owner = bind("XGetSelectionOwner", U, D, U)
close = bind("XCloseDisplay", I, D)


def exercise(display):
    d = connect(display.encode())
    assert d
    env = dict(os.environ, DISPLAY=display)
    window = create(d, root(d), 0, 0, 10, 10, 0, 0, 0)
    clipboard = atom(d, b"CLIPBOARD", 0)
    primary = 1
    for selection in (primary, clipboard):
        set_owner(d, selection, window, 0)
        assert owner(d, selection) == window
    assert sp.run([binary, "--check"], env=env).returncode == 1
    sp.run([binary, "--allow-x11", "--check"], env=env, check=True)
    assert owner(d, primary) == window
    process = sp.Popen([binary, "--allow-x11"], env=env)
    try:
        for i in range(21):
            if i:
                set_owner(d, primary, window, 0)
            deadline = time.monotonic() + 2
            while owner(d, primary):
                assert time.monotonic() < deadline, "PRIMARY was not cleared"
                time.sleep(0.01)
            assert owner(d, clipboard) == window
            assert process.poll() is None
    finally:
        process.terminate()
        process.wait(timeout=3)
    set_owner(d, primary, window, 0)
    assert owner(d, primary) == window
    close(d)
    print("Selection tests passed")


with sp.Popen(["Xvfb", "-displayfd", "1", "-nolisten", "tcp"], stdout=sp.PIPE) as server:
    try:
        number = int(server.stdout.readline())
        exercise(f":{number}")
    finally:
        server.terminate()
