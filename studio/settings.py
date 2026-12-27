"""Read the installed league settings and prepare isolated GT99 launches."""
from pathlib import Path
import re
import shutil
from portable import insist as must

PHYSICS = ("classic", "amateur", "professional", "master", "modern")
LEAGUE = ("own", "league")
CONFIG = {"physics": PHYSICS, "league-physics": LEAGUE}
HIGHLIGHTS = {
    "open-sunday": "Beginner",
    "open-clubman": "Clubman",
    "amateur-sports": "Sport road",
    "amateur-final": "Fast road",
    "end-rome": "Endurance",
    "pro-tuned-turbo": "Tuned road",
    "pro-gt300": "GT300",
    "pro-touring": "Touring",
    "end-nurburgring": "Nürburgring",
    "master-gt500": "GT500",
    "master-final": "Endgame",
}


def stock_pace(stock):
    presets = {}
    row = None
    for line in stock.decode("utf8").splitlines():
        tag, *cols = line.split("\t")
        if tag == "event":
            key, name, league, _ = cols
            row = dict(id=key, name=name, league=league)
            must(key not in presets, "Duplicate stock event " + key)
            presets[key] = row
        elif row and tag == "level":
            row["level"] = cols[0]
        elif row and tag == "pace":
            row["pace"] = [float(x) if "." in x else int(x) for x in cols]
    for key, item in presets.items():
        must(item.get("level") in ("b","a","ic","ib","ia","s") and
             len(item.get("pace", [])) == 2 and 1 <= item["pace"][0] <= item["pace"][1] <= 999,
             "Missing or invalid stock pace for " + key)
    for key, label in HIGHLIGHTS.items():
        presets[key]["highlight"] = label
    return list(presets.values())


def read_cfg(raw):
    values = {}
    for line in raw.decode("utf-8-sig").splitlines():
        if line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = [x.strip() for x in line.split("=", 1)]
        if key in CONFIG:
            must(key not in values, "Duplicate game.cfg key " + key)
        values[key] = value
    return values


def validate(cfg):
    for key, options in CONFIG.items():
        must(cfg.get(key) in options, f"game.cfg needs {key} set to one of {', '.join(options)}")
    return {key: cfg[key] for key in CONFIG}


def new_config(raw, selection):
    if selection is None:
        selection = {}
    from contract import fields
    fields(selection, "", "physics league-physics", "Playtest settings")
    cfg = validate(read_cfg(raw))
    for key, value in selection.items():
        if value == "inherit":
            continue
        must(value in CONFIG[key], f"Unknown {key} option")
        # Change just the chosen line. Keep the player's other settings, line
        # endings and any Modern custom parameters verbatim.
        if value != cfg[key]:
            pattern = rb"(?m)^((?:\xef\xbb\xbf)?[ \t]*" + key.encode() + rb"[ \t]*=[ \t]*)[^\r\n]*"
            raw, changed = re.subn(pattern, lambda m: m[1] + value.encode(), raw)
            must(changed == 1, f"Cannot isolate {key} in game.cfg")
    return raw, validate(read_cfg(raw))


def launch_files(folder, runtime, source="career.exe",content=None):
    # The native reader looks beside the executable even when cwd differs.
    # Keep one independent copy beside this playtest's modifiable game.cfg.
    exe = folder / "career.exe"
    if not exe.exists():
        import tempfile, os
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
            tmp = Path(f.name)
        try:
            shutil.copyfile(runtime / source, tmp)
            os.replace(tmp, exe)
        finally:
            tmp.unlink(missing_ok=True)
    import portable
    if content is None:content=portable.native_content()
    args = [str(exe), "--game", str(content/"game"), "--layout", str(folder/"menu.json"),
            "--saves", str(folder/"saves")]
    for game in ("gt2", "gt1", "gt3", "gt4"):
        if game not in portable.GAMES:continue
        args.extend(["--ovol-root", str(content/game)])
    if (runtime/"music").is_dir():
        args.extend(["--music-dir", str(runtime/"music")])
    return args

