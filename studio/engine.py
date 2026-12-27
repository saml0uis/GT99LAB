"""Pack persistence and loader-v1 bridge. All paths are local to this installation."""

import json, os, re, secrets, shutil, sys, threading, time
from pathlib import Path

import portable
from portable import USER as BASE,RT
from contract import (
    GRID_SIZES,
    RM,
    BODY, BODY_SHA, player_for_game, CLASSES, kit_legal,
    compile_pack,
    read,
    must,
    unique,
    fields,
    choose,
    checkfile,
)

from compounds import GRADES, fitted
from contract import TYRE_CARS
import seed
import measured
from settings import new_config, read_cfg, validate as validate_physics, stock_pace

PROOF = read("proof.json")
KITS = read("kits.json")
for setup in read("rm-setups.json"):
    must(setup["body"] == RM[setup["car"]]["body"], "Wrong RM body in kit library")
    KITS.append({key: value for key, value in setup.items() if key != "setup"})
STOCK = (RT / "stock/league-events.tsv").read_bytes()
TRACKS = json.loads((RT / "data/tracks.json").read_text(encoding="utf8"))
TAGS = [x.split("\t")[1] for x in STOCK.decode().splitlines() if x.startswith("tag\t")]
COUNTRIES = sorted(
    {
        s
        for x in STOCK.decode().splitlines()
        if x.startswith("rule\tcountries\t")
        for s in x.split("\t")[2:]
    }
)
BODIES = [
    "Saloon / sedan",
    "Hatchback",
    "Coupe",
    "Wagon / estate",
    "Convertible",
    "Roadster",
    "SUV",
    "Pickup",
    "Van / MPV",
    "Other",
]
KEEP = "car_id source name maker model variant maker_country year drive rated_ps mass_kg length_mm width_mm height_mm displacement_cc aspiration stock_ps stock_kg rating_status theme_racecar theme_rally body_hints derived_tags hand_tags price_credits sha256".split()
CARS = []
# Optional reusable correction file. Local catalogue reviews take precedence in the UI.
corrections=BASE/'body-overrides.json'
overrides={}
if corrections.exists():
    obj=json.loads(corrections.read_text(encoding='utf-8-sig'),object_pairs_hook=unique)
    fields(obj,'version corrections')
    must(obj['version']==1 and isinstance(obj['corrections'],dict),'Expected body overrides v1.')
    for cid,entry in obj['corrections'].items():
        fields(entry,'body sha256 note')
        must(cid in BODY and entry['sha256']==BODY[cid]['sha256'] and entry['body'] in BODIES+['Unknown']
             and isinstance(entry['note'],str) and entry['note'].strip(), 'Invalid body correction for '+cid)
        overrides[cid]=entry
with (RT / "data/cars.jsonl").open(encoding="utf8") as f:
    for r in map(json.loads, f):
        item = {k: r[k] for k in KEEP}
        cid=r['car_id']
        item["rival_class"] = CLASSES.get(cid)
        if cid in BODY:
            record=BODY[cid]
            must(record['sha256']==r['sha256'],'Mismatched body-style record '+cid)
            item['inference']={k:record[k] for k in ('style','confidence','evidence','reference')}
            if cid in overrides:item['correction']=overrides[cid]
        mod = RM.get(r["car_id"])
        if mod:
            item["rm_body"] = mod["body"]
            item["rm_fee"] = mod["fee"]
        CARS.append(item)
BYID = {r["car_id"]: r for r in CARS}
FMT = "gt99-pack/1"
META = {"category", "page", "roundNames"}
LOCK = threading.RLock()
DRAFT = BASE / "data" / ("workspace-"+portable.KEY+".json")
BACKUPS = BASE / "backups"


def serial(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2).encode(
        "utf8"
    )


def atomic(path, data):
    tmp = path.with_suffix(".next")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def local_track():
    return 'gt2-short' if any(t['id']=='gt2-short' for t in TRACKS) else TRACKS[0]['id']

def local_prize():
    return 'gt2-brmcn' if 'gt2-brmcn' in BYID else next((r['car_id'] for r in CARS if r.get('stock_ps')),CARS[0]['car_id'])

def sample():
    events = portable.read(portable.APP/"studio/example.json")["events"]
    if len(portable.GAMES)<4 or portable.ADAPTIVE:
        track=local_track()
        event=events[0]
        event.update(player={},ai={'override':False},rounds=[dict(track=track,laps=1)],prize=local_prize(),
                     roundNames=['Opening race'],category='Club racing',page='Sprints')
        pack=dict(format=FMT,id='pack-local',name='Local Sprint',author='GT99',description='Installed sources only',events=[event])
        return dict(revision=0,packs=[pack],enabled=['pack-local'],active='pack-local',reviews={})
    for i, e in enumerate(events):
        e.update(
            category="Clubs" if i == 2 else "Street racing",
            page="Cups" if i == 2 else "Sprints",
            roundNames=[
                ["Grand Valley sprint"],
                ["Autumn challenge"],
                ["Opening race", "City finale"],
            ][i],
        )

    def pack(uid, title, desc, rows):
        return dict(
            format=FMT, id=uid, name=title, author="GT99", description=desc, events=rows
        )

    p = pack(
        "pack-midnight",
        "Midnight Series",
        "Two linked races. Win Midnight to unlock Autumn Finale.",
        events[:2],
    )
    q = pack(
        "pack-control",
        "Club Championships",
        "Two rounds with the original AI selector.",
        events[2:],
    )
    return dict(
        revision=0, packs=[p, q], enabled=[p["id"], q["id"]], active=p["id"], reviews={}
    )


def current():
    if DRAFT.exists():
        return json.loads(DRAFT.read_text(encoding="utf8"), object_pairs_hook=unique)
    return sample()


def shape(p):
    fields(p, "format id name author description events", where="Pack")
    must(p["format"] == FMT, "Expected format gt99-pack/1")
    must(
        type(p["id"]) == str and re.fullmatch("pack-[a-z0-9-]{1,64}", p["id"]),
        "Bad pack ID",
    )
    for key, cap in [("name", 90), ("author", 90), ("description", 1200)]:
        must(type(p[key]) == str and len(p[key]) <= cap, "Invalid " + key)
    must(type(p["events"]) == list and len(p["events"]) <= 100, "Invalid event list")
    for e in p["events"]:
        must(
            type(e) == dict
            and type(e.get("id")) == str
            and type(e.get("rounds")) == list,
            "Bad event structure",
        )
        must(
            all(
                k not in e or (type(e[k]) == str and len(e[k]) <= 80) for k in ("category", "page")
            ),
            "Legacy category and page must be text up to 80 characters",
        )
        must(
            type(e.get("roundNames")) == list
            and len(e["roundNames"]) == len(e["rounds"])
            and all(type(n) == str and len(n) <= 90 for n in e["roundNames"]),
            "Each round needs one name",
        )


def save(body):
    with LOCK:
        old = current()
        fields(body, "revision packs enabled active reviews")
        must(
            body["revision"] == old["revision"],
            "A newer save exists. Download your draft before reloading.",
        )
        ids = set()
        for p in body["packs"]:
            shape(p)
            must(p["id"] not in ids, "Duplicate pack ID")
            ids.add(p["id"])
        must(
            body["active"] in ids
            and set(body["enabled"]) <= ids
            and len(set(body["enabled"])) == len(body["enabled"]),
            "Invalid pack selection",
        )
        for cid, r in body["reviews"].items():
            must(
                cid in BYID
                and r["sha256"] == BYID[cid]["sha256"]
                and r["body"] in BODIES + ["Unknown"]
                and type(r["note"]) == str
                and len(r["note"]) <= 300,
                "Invalid classification for " + cid,
            )
        if DRAFT.exists():
            backup = BACKUPS / f"{time.time_ns()}-workspace.json"
            shutil.copyfile(DRAFT, backup)
        body["revision"] += 1
        raw = serial(body)
        must(len(raw) < 6000000, "Workspace exceeds 6 MB")
        atomic(DRAFT, raw)
        return dict(revision=body["revision"])


def layout_for(packs):
    layout = read("custom.json")
    submenu = layout["pages"][12]
    top = layout["pages"][1]["tiles"][-1]
    must(
        submenu["name"] == "Custom Events" and top["id"] == "custom-events",
        "Unexpected menu template",
    )
    top["sub"] = [f"{len(packs)} event pack" + ("s" if len(packs) != 1 else "")]
    tpl = submenu["tiles"][0]
    submenu["tiles"] = [
        dict(
            tpl,
            id=f"custom-pack-{i + 1}",
            name=p["name"],
            title=[p["name"]],
            sub=[f"{len(p['events'])} event" + ("s" if len(p["events"]) != 1 else "")],
            rect=[0, 128 * i, 1400, 110],
        )
        for i, p in enumerate(packs)
    ]
    return layout


def combine(packs, legacy=False):
    must(type(packs) == list and packs, "Enable at least one pack.")
    must(len(packs) <= 6, "Enable up to 6 named packs at once.")
    reserved = {
        line.split("\t")[4].casefold()
        for line in STOCK.decode().splitlines()
        if line.startswith("event\t") and "\topen\t" in line
    }
    pages = {}
    seen = set()
    packids = set()
    events = []
    for p in packs:
        shape(p)
        import compatibility
        compatibility.strict(p)
        must(p["name"].strip(), "Give the pack a name.")
        must(p["id"] not in packids, "Duplicate pack ID " + p["id"])
        packids.add(p["id"])
        must(p["events"], p["name"] + " has no events. Add one or disable the pack.")
        name = p["name"]
        must(
            re.fullmatch(r"[ -~]{1,24}", name) and name == name.strip(),
            "Pack menu name must use 1–24 printable ASCII characters without outer spaces.",
        )
        must(
            name.casefold() not in reserved,
            f"Pack name {name!r} duplicates a selected pack or stock Open page. Rename it.",
        )
        reserved.add(name.casefold())
        local = set()
        for e in p["events"]:
            eid = e["id"]
            must(eid not in seen, "Duplicate event ID across selected packs — " + eid)
            if "requires_win" in e:
                must(
                    e["requires_win"] in local,
                    eid
                    + " needs an earlier single race in this pack. Cross-pack links are not portable.",
                )
            events.append({k: v for k, v in e.items() if k not in META})
            pages[eid] = name
            local.add(eid)
            seen.add(eid)
    must(
        len(events) <= 12,
        f"{len(events)} events selected. Enable at most 12 per playtest.",
    )
    native = {"version": 1, "events": events}
    t, r, g = compile_pack(native, PROOF, KITS, None if legacy else pages, measured.resolve)
    if any(g.values()):
        offset = 0
        for eid, rows in g.items():
            if rows:
                # Native selection reverses incoming slots before construction.
                r[eid] = "".join(f"{i:03d}" for i in reversed(range(offset, offset+len(rows))))
                offset += len(rows)
    r["GT99_PAGES"] = "".join(p["events"][0]["id"].ljust(64) for p in packs)
    return native, t, r, g


def validate(packs):
    try:
        native, table, _, grids = combine(packs)
        return dict(
            ok=True, native=native, tsv=table[len(STOCK) :].decode(), grids=grids
        )
    except (ValueError, TypeError, KeyError, OverflowError, OSError) as exc:
        return dict(ok=False, error=str(exc))


def inspect(body):
    packs = body["packs"]
    enabled = [p for p in packs if p["id"] in body["enabled"]]
    active = next(p for p in packs if p["id"] == body["active"])
    result = validate([active])
    joined = validate(enabled)
    if not result["ok"]:
        result["grids"] = {}
        result["aiErrors"] = {}
        for e in active["events"]:
            try:
                result["grids"][e["id"]] = measured.resolve(e["ai"], KITS, e.get("grid", 6))[0]
            except (KeyError, ValueError, TypeError, OverflowError) as exc:
                result["aiErrors"][e["id"]] = str(exc)
    legal = {}
    for event in active["events"]:
        ai = event["ai"]
        if ai.get("override") and body.get("legalEvent",event["id"])==event["id"]:
            legal[event["id"]] = [k["id"] for k in KITS + measured.library() if kit_legal(k, ai)] + list(measured.ext.legal(ai))
    # Augment the UI response only. Old frozen grids remain byte-identical.
    for report in (result, joined):
        for key, rows in report.get("grids", {}).items():
            report["grids"][key] = [dict(k, front=fitted(k), rear=fitted(k)) for k in rows]
    return dict(active=result, joined=joined, legal=legal)


def editable(text):
    p = json.loads(text.lstrip("\ufeff"), object_pairs_hook=unique)
    if isinstance(p,dict) and "playback" in p:
        meta = p.pop("playback")
        must(isinstance(meta,dict) and meta.get("version")==1,"Unknown playback version")
    return p

def import_pack(text):
    p = editable(text)
    combine([p])
    return p


def verify_paints(grids):
    # Only check the body files whose paint tables the router will use.
    from collections import Counter
    tables = read("paints.json")
    repeats = set()
    for field in grids.values():
        counts = Counter(k.get("body", k["car"]) for k in field)
        repeats.update(cid for cid, count in counts.items() if count > 1 and cid in tables)
    for cid in sorted(repeats):
        checkfile(f"content/{cid[:3]}/{cid[:3]}/cars/{cid}.ovf", tables[cid]["hash"])


def verify_rm(packs):
    if any("body_v1" in ev[k] for pack in packs for ev in pack["events"] for k in ("ai","player")):
        checkfile("body-styles-v1.json",BODY_SHA)
    # Read each relevant OVol only once per prepare/launch, outside live preview.
    bases = set()
    for pack in packs:
        for row in pack["events"]:
            if row["ai"].get("rival_class") == "race":
                bases.update(k["car"] for k in row["ai"]["resolved"]["slots"] if k.get("rm_fitted"))
            if row["ai"].get("rm_fitted"):
                source = row["ai"].get("rm_source", "gt2")
                bases.update(k["car"] for k in KITS if k.get("rm_fitted") and source in ("mixed", k["car"][:3]))
            player = row["player"]
            if player.get("tuning") == "racing_modification":
                bases.update(player.get("cars", RM))
    for base in sorted(bases):
        pair = RM[base]
        for cid, digest in [(base, pair["hash"]), (pair["body"], pair["body_hash"])]:
            checkfile(f"content/{cid[:3]}/{cid[:3]}/cars/{cid}.ovf", digest)


def preflight(config=None):
    portable.assert_current()
    for name, digest in PROOF["files"].items():
        checkfile(name, digest)
    cfg = read_cfg((RT / "game.cfg").read_bytes() if config is None else config)
    must(
        cfg.get("debug-grid") == "standard",
        "Close GT99 and set debug-grid = standard in this test’s game.cfg. Choose Grid size under Opponents for each event.",
    )
    validate_physics(cfg)
    for k, v in {
        "difficulty": "hard",
        "mixed-fields": "on",
        "units": "km/h",
    }.items():
        must(cfg.get(k) == v, f"Runtime needs {k} = {v}")
    must(
        all(p.name == "README.txt" for p in (RT / "MODS").iterdir()),
        "Unexpected mods in playtest",
    )
    checkfile(
        "fresh.gtls", seed.DIGEST
    )


def body_menu(profile):
    return any('body_v1' in e['player'] and len(player_for_game(e['player'])['cars'])>8 for e in profile['events'])

def menu_image(data,profile):
    if not body_menu(profile):return data
    # Opt-in playtest only. Reuse the existing selected-model count formatter before
    # name lookups. No stock league uses rule cars. Short lists keep their names.
    marker=b' selected models'
    i=data.index(marker)+len(marker)
    must(data.count(marker)==1 and data[i:i+11]==bytes.fromhex('48837818080f86c8000000')
         and data[i+84:i+88]==bytes.fromhex('488b6818'),'Unrecognized compact display template')
    return data[:i+11]+bytes.fromhex('eb47')+data[i+13:]

def compact_menu(profile):
    if body_menu(profile):return True
    return any(row["player"].get("tuning") == "racing_modification" and
               len(row["player"].get("cars", RM)) > 8 for row in profile["events"])


def selected_runtime(profile, grids, compact=False):
    measured.validate_sources([k for slots in grids.values() for k in slots])
    data = measured.native.build(grids, measured.DB)
    return "slot-template.exe", measured.native.sha(menu_image(data,profile))

def artifact(packs, selection=None, credits=seed.DEFAULT):
    profile, table, _, grids = combine(packs)
    config, applied = new_config((RT / "game.cfg").read_bytes(), selection)
    preflight(config)
    portable.native_content()
    compact = compact_menu(profile)
    source, expected = selected_runtime(profile, grids, compact)
    career = seed.fresh_career((RT / "fresh.gtls").read_bytes(), credits)
    verify_rm(packs)
    verify_paints(grids)
    token = time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(4)
    folder = BASE / "playtests" / token
    (folder / "saves").mkdir(parents=True)
    if source == "slot-template.exe" or body_menu(profile):
        data = measured.native.build(grids, measured.DB) if source=="slot-template.exe" else (RT/source).read_bytes()
        data = menu_image(data,profile)
        must(measured.native.sha(data) == expected, "Grid template changed.")
        (folder/"career.exe").write_bytes(data)
    (folder / "game.cfg").write_bytes(config)
    meta = dict(sources=portable.KEY,version=1, initial=applied, startingCredits=credits)
    if compact:
        meta["compactRM"] = True
    (folder / "playtest.json").write_bytes(serial(meta))
    (folder / "saves/career.gtls").write_bytes(career)
    for name, value in [
        ("events", profile),
        ("source-packs", packs),
        ("menu", layout_for(packs)),
        ("resolved-grids", grids),
    ]:
        (folder / (name + ".json")).write_bytes(serial(value))
    (folder / "league-events.tsv").write_bytes(table)
    (folder / "Play.cmd").write_text(
        '@echo off\ncall "%~dp0..\\..\\..\\..\\GT99LAB Event Studio.cmd" --play '
        + token + "\n"
    )
    return dict(token=token, path=str(folder), settings=applied, startingCredits=credits)


def location(token):
    must(
        type(token) == str and re.fullmatch("[0-9]{8}-[0-9]{6}-[a-f0-9]{8}", token),
        "Bad playtest ID",
    )
    folder = BASE / "playtests" / token
    must(
        folder.resolve() == folder
        and (folder / "saves").resolve() == folder / "saves"
        and (folder / "saves/career.gtls").is_file(),
        "Unknown test folder",
    )
    return folder
