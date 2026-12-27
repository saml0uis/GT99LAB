# GT99LAB 0.1.0-rc.9 scope

Event Studio supports custom menus, fitted and game-selected AI, pinned opponents, calculated grids, native refinement, tyre targeting and RM conversion settings. A 16-car field is one player plus 15 opponents. The packaged tables represent earlier native trials, not every possible tune. Changing a tyre prescription does not establish a new measured power result. Unsupported or missing content needs review. Automatic substitution is disabled. Explicit event replacements create an adapted copy and must pass rule checks.

| Source | Measured models | RM choices | Observations |
| --- | ---: | ---: | ---: |
| GT1 | 178 | 158 | 29,609 |
| GT2 | 618 | 360 | 77,911 |
| GT3 | 270 | 0 | 12,149 |
| GT4 | 796 | 0 | 35,622 |
| Total | 1,862 | 518 | 155,291 |

The 880 fixed kits are a separate list. Only matching installed content enters the active index. GT2 is required for native evaluation and play. Two reference profiles were measured for the US Simulation Mode base game. The clean profile has 1,264 volumes. The prior profile has 1,271 and excludes A-Spec variants from authoring. Both have 1,110 base car IDs, 125 courses and 318 fixed kits. GT2-only setups omit GT1, GT3 and GT4 selections. A Peugeot 905 recipe still requires GT4. Other clean disc revisions and every possible combination of titles have not been tested. See BUILD.md for provenance and reconstruction.

The Windows executable must match SHA-256 21b71d34a7c3946bec9318a795dd2dc41867dbc88dd95f6ed786e3b9b989a599. Local native tests use independently copied volumes. Fingerprints verify compatibility, not authenticity. Never run an untrusted archive.

## Installed event packs

The Player path is opt-in and changes game.exe. Its gt99-pack/1 JSON contract with playback version 1 and validation boundaries are in PLAYER.txt. Installed play uses GT99's own saves. Keep backups. The private authoring test remains separate. Player can be stricter than Studio when an edition, selector or content index differs. Workshop never uses Player to patch a live career.

## Experimental local inventory

GT99 itself must first accept the disc and generate supported OVol files. This tool does not import discs. No other regional release has been certified. A different supported index may supply different cars, courses, parts and labels. Missing packs need review. Existing ID substitutions remain explicit. An unknown executable, damaged index, missing indexed file or failed native volume check stops the affected setup. Never treat a repair warning as permission to override validation.

The numbers above describe reference coverage. Local setup reuses matching vehicle measurements, then attempts a smaller Racing Hard matrix for each new or changed eligible vehicle. It nominates base, installed mass tiers, selected engine upgrades, and a limited set of combinations. Batches contain up to 15 jobs. Each result needs native power, race mass, tyre and body checks. An RM needs a supported base link, successful local purchase and matching selector and aero. No unverified legacy kit or hybrid calibration carries over to a changed model. Use Refine Grid to measure further eligible combinations.

Local measurements do not reproduce the historical catalogue's full search. They do not establish every compound, every donor, untested native layouts or a regional title's compatibility. GT2 is needed for native checks. Changed shared GT2 physics tables disable native operations. Models outside the recognized layouts, unsupported RM links and failed checks are reported or confined to comparison. A failed RM purchase may leave verified road configurations. The grade, body, licence, maker and shop decoders support the known 0.9.3 layouts. Unknown shared formats may prevent indexing.

Review Programs/Generated/093-win64-21b71d34/inventory.json for active sources, per-model offers, results and exclusions. The console shows progress. Interrupted work resumes by checked batch. To retry a failed model after fixing a transient problem, run the following from the extracted folder and select the game again.

~~~cmd
"1 - Setup GT99LAB.cmd" --retry-measurements
~~~

Native checks can take tens of seconds per model and many hours for a substantially different lineup. Never redistribute generated material. Setup uses a fast size and modification time cache for unchanged volumes. Use a new extraction if an external tool preserves timestamps. Keep each installation stable while the editors are open.

## Workshop



These are narrow test configurations for GT2 Honda NSX Type R '92
(gt2-hnsrn). The stock engine uses row 228. Castrol Mugen NSX GT
(gt2-h2cnr) supplies engine 177 or a calibrated six-speed 630.
Allowed setups are stock, Castrol engine only, Castrol gearbox only,
905 gearing alone on 630, or Castrol engine with 905 gearing on 630.
Peugeot 905 (gt4-peug0014) ratios are numerical values. All declared
sources must be installed. Custom values and other swaps remain drafts.

The last combination also supports an experimental runtime curve and/or
235/265 mm widths. A locally reconstructed executable uses a private
supervisor for the selected player and a transient copy of the engine
and tyre parameters. The exact profile, selected slot, receipt, setup
and current snapshot must match. Selection or garage changes, unexpected
writes, a failed save or a second race start disarm the supervisor.
Existing constructed values can remain until rebuilt. Exit and relaunch
for a fresh run. The native save alone only contains GT2 rows and gearing.
No continuous career persistence, prize proof or general donor support.

An earlier RC2 proof appended slot three to two identical stock entries.
Both native and managed copies reached Trial Mountain Race(Holding).
A private trace on the managed run measured 12,500 rpm, 1,230 kg, grip
codes 145/145, 235/265 mm tyres, six forward ratios and 3.600 final.
Instrumentation is excluded. This does not establish race completion,
interactive handling, AI isolation on all routes or all save variants.

Only use your own trusted, closed, unmanaged saves. The file picker reads
one snapshot through loopback. It cannot establish the original path,
identify renamed running executables, authenticate an edited file or
recover another profile's sidecars. This build accepts limited GTLS 13/17 shapes
with validated CRC, exact section layout, known licence and garage records
and no parts inventory. Maximum input 2 MB, 99 cars for append. Unknown
tuned records, progress sections and many real careers will be refused.
The copy keeps the selected slot and all non-garage section bytes.
A unique profile and per-slot UUIDs are local to each new receipt.
Matching input bytes and effective settings reuse a receipt even if
the recipe title or input filename differs. Only test sessions select
the appended car. Receipts and tests contain private save information.


## Release review

Builds use the pinned upstream Python distribution and maintained project sources. The owner should approve project distribution terms and the game's modding conditions before publication. Independently test clean Windows, interactive racing and installation variations. Race completion, prizes, long-term career use and all possible input saves are unverified.
