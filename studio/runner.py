import os, sys, json
from engine import (
    layout_for, selected_runtime,
    location,
    preflight,
    verify_rm,
    verify_paints,
    unique,
    combine,
    serial,
    must,
    RT,
    atomic,
)
import subprocess, msvcrt, hashlib
from settings import launch_files


def run(token, check=False):
    folder = location(token)
    isolated = (folder/"playtest.json").exists()
    cfg = folder/"game.cfg"
    exe = folder/"career.exe"
    must(isolated == cfg.is_file() and (isolated or not exe.exists()),
         "Incomplete isolated playtest. Prepare a fresh test.")
    packs = json.loads(
        (folder / "source-packs.json").read_text(encoding="utf8"),
        object_pairs_hook=unique,
    )
    native, table, routes, grids = combine(packs)
    compact = False
    if isolated:
        meta = json.loads((folder/"playtest.json").read_bytes(), object_pairs_hook=unique)
        must(meta.get("version") == 1 and not cfg.is_symlink(), "Invalid playtest settings")
        # Old snapshots, including unlaunched ones, keep their original executable.
        import portable
        must(meta.get("sources")==portable.KEY,"Different content set. Prepare a new test.")
        compact = meta.get("compactRM", False)
        must(type(compact) is bool, "Invalid RM menu setting.")
    source, expected = selected_runtime(native, grids, compact)
    must(isolated or source == "career.exe", "Exact tyres require a fresh isolated playtest.")
    if source=="slot-template.exe":
        must(isolated and exe.is_file(), "Calculated runtime missing. Prepare a new playtest.")
    if isolated:
        must(not exe.is_symlink() and (not exe.exists() or
             hashlib.sha256(exe.read_bytes()).hexdigest() == expected),
             "Playtest binary changed. Prepare a fresh test.")
    preflight(cfg.read_bytes() if isolated else None)
    verify_rm(packs)
    verify_paints(grids)
    layout = serial(layout_for(packs))
    saved = folder / "menu.json"
    snapshot = table
    if saved.exists():
        must(saved.read_bytes() == layout, "Changed menu. Prepare a fresh test.")
    else:
        # Old immutable snapshots used Sprints. Verify before regenerating in memory.
        snapshot = combine(packs, legacy=True)[1]
    for name, raw in [
        ("events.json", serial(native)),
        ("league-events.tsv", snapshot),
        ("resolved-grids.json", serial(grids)),
    ]:
        must(
            raw == (folder / name).read_bytes(),
            "Snapshot changed. Prepare another test from the editor.",
        )
    if check:
        return
    with (RT / "launch.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        must(isolated, "Prepare a fresh isolated playtest.")
        if isolated:
            args = launch_files(folder, RT, source)
            must(hashlib.sha256(exe.read_bytes()).hexdigest() == expected,
                 "Playtest executable differs from the verified runtime")
        else:
            atomic(RT / "active-menu.json", layout)
            args = [str(RT / "career.exe"), "--layout", "active-menu.json", "--saves", str(folder/"saves")]
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.lower().startswith("gtl-event-custom-")
        }
        env.update(routes)
        code = subprocess.run(
            args,
            cwd=folder if isolated else RT,
            env=env,
        ).returncode
        must(
            code != 67,
            "Pack routing mismatch. Prepare a fresh test and check pack names and installed events.",
        )
        must(
            code != 68,
            "Custom field rejected. Set debug-grid = standard and prepare a fresh test with a valid grid.",
        )
        must(code != 71, "Rival failed the native setup, body, aero or PS/kg check. Prepare a new test with the matching RM library.")
        must(not code, "Game stopped with code " + str(code))


if __name__ == "__main__":
    try:
        run(sys.argv[1], "--check" in sys.argv)
    except Exception as exc:
        sys.exit(str(exc))
