use std::collections::BTreeSet;
use std::env;
use std::fs::{self, OpenOptions};
use std::io::{self, Write};
use std::os::unix::fs::OpenOptionsExt;
use std::path::{Path, PathBuf};

fn find_profile() -> io::Result<PathBuf> {
    let home = PathBuf::from(env::var_os("HOME").ok_or(io::Error::other("HOME is unset"))?);
    let config = env::var_os("XDG_CONFIG_HOME")
        .map(PathBuf::from)
        .unwrap_or_else(|| home.join(".config"));
    let mut profiles = BTreeSet::new();
    for root in [
        config.join("mozilla/firefox"),
        home.join(".mozilla/firefox"),
        home.join(".var/app/org.mozilla.firefox/.mozilla/firefox"),
        home.join(".var/app/org.mozilla.firefox/config/mozilla/firefox"),
        home.join("snap/firefox/common/.mozilla/firefox"),
        home.join("snap/firefox/common/.config/mozilla/firefox"),
    ] {
        if !root.join("profiles.ini").is_file() {
            continue;
        }
        let mut in_profile = false;
        for line in fs::read_to_string(root.join("profiles.ini"))?.lines() {
            let line = line.trim();
            if line.starts_with('[') {
                in_profile = line.starts_with("[Profile");
                continue;
            }
            let Some(name) = line.strip_prefix("Path=").filter(|_| in_profile) else {
                continue;
            };
            let path = root.join(name);
            if path.join("prefs.js").is_file() {
                profiles.insert(path.canonicalize()?);
            }
        }
    }
    if profiles.len() != 1 {
        for path in profiles {
            eprintln!("  {}", path.display());
        }
        return Err(io::Error::other("Specify one profile folder after block or allow. Find the Root Directory in about:profiles."));
    }
    Ok(profiles.pop_first().unwrap())
}

fn update(profile: &Path, allow: bool) -> io::Result<()> {
    if !profile.join("prefs.js").is_file() {
        return Err(io::Error::other(
            "Missing prefs.js. Open Firefox once or select its profile folder.",
        ));
    }
    let path = profile.join("user.js");
    let old = match path.symlink_metadata() {
        Ok(info) if info.is_file() => fs::read_to_string(&path)?,
        Ok(_) => {
            return Err(io::Error::other(
                "Refusing to replace a symlink or special user.js file.",
            ))
        }
        Err(e) if e.kind() == io::ErrorKind::NotFound => String::new(),
        Err(e) => return Err(e),
    };
    let pref = format!("user_pref(\"middlemouse.paste\", {allow});");
    let mut new = String::new();
    let mut found = false;
    for line in old.split_inclusive('\n') {
        let trimmed = line.trim();
        if trimmed.contains("middlemouse.paste") && !trimmed.starts_with("//") {
            if !matches!(
                trimmed,
                "user_pref(\"middlemouse.paste\", false);"
                    | "user_pref(\"middlemouse.paste\", true);"
            ) {
                return Err(io::Error::other(
                    "Custom middlemouse.paste entry in user.js. Edit it manually.",
                ));
            }
            new.push_str(&pref);
            new.push('\n');
            found = true;
        } else {
            new.push_str(line);
        }
    }
    if !found {
        if !new.is_empty() && !new.ends_with('\n') {
            new.push('\n');
        }
        new.push_str(&pref);
        new.push('\n');
    }
    if new == old {
        return Ok(());
    }
    // Keep the previous file intact until the entire replacement is ready.
    let temp = profile.join(format!(".user.js.{}.tmp", std::process::id()));
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&temp)?;
    let result = file
        .write_all(new.as_bytes())
        .and_then(|_| file.sync_all())
        .and_then(|_| fs::rename(&temp, path));
    if result.is_err() {
        let _ = fs::remove_file(temp);
    }
    result
}

pub fn configure(args: &[String]) -> io::Result<()> {
    let allow = match args.first().map(String::as_str) {
        Some("block") if args.len() <= 2 => false,
        Some("allow") if args.len() <= 2 => true,
        _ => {
            return Err(io::Error::other(
                "Usage: --firefox block|allow [PROFILE_DIR]",
            ))
        }
    };
    let profile = match args.get(1) {
        Some(path) => PathBuf::from(path),
        None => find_profile()?,
    };
    update(&profile, allow)?;
    println!(
        "Set middlemouse.paste to {allow} in {}. Restart Firefox to apply.",
        profile.join("user.js").display()
    );
    Ok(())
}
