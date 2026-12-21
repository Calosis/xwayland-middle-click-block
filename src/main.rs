mod firefox;

use std::ffi::{c_char, c_int, c_long, c_ulong, c_void};
use std::{env, process::ExitCode, ptr};

type Display = *mut c_void;
const PRIMARY: c_ulong = 1;
const NONE: c_ulong = 0;
const CURRENT_TIME: c_ulong = 0;
const OWNER_NOTIFY_MASK: c_ulong = 1;

// Xlib XEvent reserves 24 longs. Read the XFixes member only for
// XFixesSelectionNotify (event base + 0).
#[repr(C)]
union Event {
    kind: c_int,
    selection: SelectionNotify,
    pad: [c_long; 24],
}

#[repr(C)]
#[derive(Clone, Copy)]
struct SelectionNotify {
    kind: c_int,
    serial: c_ulong,
    synthetic: c_int,
    display: Display,
    window: c_ulong,
    subtype: c_int,
    owner: c_ulong,
    selection: c_ulong,
    timestamp: c_ulong,
    selection_timestamp: c_ulong,
}

#[link(name = "libX11.so.6", kind = "dylib", modifiers = "+verbatim")]
extern "C" {
    fn XOpenDisplay(name: *const c_char) -> Display;
    fn XCloseDisplay(d: Display) -> c_int;
    fn XDefaultRootWindow(d: Display) -> c_ulong;
    fn XQueryExtension(
        d: Display,
        name: *const c_char,
        opcode: *mut c_int,
        event: *mut c_int,
        error: *mut c_int,
    ) -> c_int;
    fn XGetSelectionOwner(d: Display, selection: c_ulong) -> c_ulong;
    fn XSetSelectionOwner(d: Display, selection: c_ulong, owner: c_ulong, time: c_ulong) -> c_int;
    fn XNextEvent(d: Display, event: *mut Event) -> c_int;
    fn XFlush(d: Display) -> c_int;
}

#[link(name = "libXfixes.so.3", kind = "dylib", modifiers = "+verbatim")]
extern "C" {
    fn XFixesQueryExtension(d: Display, event: *mut c_int, error: *mut c_int) -> c_int;
    fn XFixesSelectSelectionInput(d: Display, window: c_ulong, selection: c_ulong, mask: c_ulong);
}

fn should_clear(synthetic: c_int, selection: c_ulong, owner: c_ulong) -> bool {
    synthetic == 0 && selection == PRIMARY && owner != NONE
}

#[test]
fn clear_only_real_primary_claims() {
    assert!(should_clear(0, PRIMARY, 42));
    assert!(!should_clear(0, PRIMARY, NONE));
    assert!(!should_clear(1, PRIMARY, 42));
    assert!(!should_clear(0, 200, 42));
}

fn run(check: bool, allow_x11: bool) -> Result<(), &'static str> {
    // All Xlib calls use one live connection on this thread. No pointers
    // from an event are dereferenced or retained across XNextEvent calls.
    unsafe {
        let d = XOpenDisplay(ptr::null());
        if d.is_null() {
            return Err(
                "Cannot open DISPLAY. Run as the logged-in desktop user with XWayland enabled.",
            );
        }
        let (mut opcode, mut base, mut error) = (0, 0, 0);
        if !allow_x11
            && XQueryExtension(d, c"XWAYLAND".as_ptr(), &mut opcode, &mut base, &mut error) == 0
        {
            XCloseDisplay(d);
            return Err("DISPLAY does not advertise XWAYLAND. Use --allow-x11 only for a trusted X display.");
        }
        if XFixesQueryExtension(d, &mut base, &mut error) == 0 {
            XCloseDisplay(d);
            return Err("This display lacks XFixes.");
        }
        if check {
            XCloseDisplay(d);
            println!("Display check passed. No selections changed.");
            return Ok(());
        }

        // Subscribe before inspecting the initial owner so changes cannot be missed.
        XFixesSelectSelectionInput(d, XDefaultRootWindow(d), PRIMARY, OWNER_NOTIFY_MASK);
        if XGetSelectionOwner(d, PRIMARY) != NONE {
            XSetSelectionOwner(d, PRIMARY, NONE, CURRENT_TIME);
            XFlush(d);
        }
        eprintln!("Suppressing PRIMARY on DISPLAY. Press Ctrl+C to stop.");
        loop {
            let mut event = Event { pad: [0; 24] };
            XNextEvent(d, &mut event);
            if event.kind != base {
                continue;
            }
            let change = event.selection;
            // Ignore synthetic events and our own clears. The server rejects
            // stale timestamps if ownership has already advanced.
            if should_clear(change.synthetic, change.selection, change.owner) {
                XSetSelectionOwner(d, PRIMARY, NONE, change.selection_timestamp);
                XFlush(d);
            }
        }
    }
}

fn main() -> ExitCode {
    let (mut check, mut allow_x11) = (false, false);
    let args: Vec<_> = env::args().skip(1).collect();
    if matches!(
        args.first().map(String::as_str),
        Some("--jetbrains" | "--discord")
    ) {
        let discord = args[0] == "--discord";
        let script = if discord {
            include_str!("discord.py")
        } else {
            include_str!("jetbrains.py")
        };
        if !(2..=3).contains(&args.len())
            || (discord && args.len() != 2)
            || !matches!(args[1].as_str(), "block" | "allow")
        {
            if discord {
                eprintln!("Usage: --discord block|allow");
            } else {
                eprintln!("Usage: --jetbrains block|allow [IDE_CONFIG_DIR]");
            }
            return ExitCode::from(2);
        }
        return match std::process::Command::new("python3")
            .args(["-I", "-c", script])
            .args(&args[1..])
            .status()
        {
            Ok(status) if status.success() => ExitCode::SUCCESS,
            Ok(_) => ExitCode::FAILURE,
            Err(e) => {
                eprintln!("These settings require Python 3.9 or newer: {e}");
                ExitCode::FAILURE
            }
        };
    }
    if args.first().is_some_and(|arg| arg == "--firefox") {
        return match firefox::configure(&args[1..]) {
            Ok(()) => ExitCode::SUCCESS,
            Err(error) => {
                eprintln!("Firefox: {error}");
                ExitCode::FAILURE
            }
        };
    }
    for arg in args {
        match arg.as_str() {
            "--check" => check = true,
            "--allow-x11" => allow_x11 = true,
            "-h" | "--help" => {
                println!(
                    "Usage: xwayland-middle-click-block [--check] [--allow-x11]\n\
                    Clears PRIMARY whenever it is claimed. Middle clicks still reach apps.\n\
                    --check      Verify display support without changing selections\n\
                    --allow-x11  Also permit displays without the XWAYLAND extension\n\
                    --firefox block|allow [PROFILE_DIR]  Set Firefox paste on startup and exit\n\
                    --discord block|allow  Configure native Wayland Discord launchers and exit\n\
                    --jetbrains block|allow [IDE_CONFIG_DIR]  Change IDE editor and terminal paste and exit"
                );
                return ExitCode::SUCCESS;
            }
            _ => {
                eprintln!("Unknown option {arg}. Try --help.");
                return ExitCode::from(2);
            }
        }
    }
    match run(check, allow_x11) {
        Ok(()) => ExitCode::SUCCESS,
        Err(message) => {
            eprintln!("{message}");
            ExitCode::FAILURE
        }
    }
}
