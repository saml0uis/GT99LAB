# GT99LAB 0.1.0-rc.3 scope

Event Studio supports custom menus, fitted and game-selected AI, pinned opponents, calculated grids, native refinement, tyre targeting and RM conversion settings. A 16-car field is one player plus 15 opponents. The packaged tables represent earlier native trials, not every possible tune. Changing a tyre prescription does not establish a new measured power result. Unsupported or missing content needs review. Automatic substitution is disabled. Explicit event replacements create an adapted copy and must pass rule checks.

| Source | Measured models | RM choices | Observations |
| --- | ---: | ---: | ---: |
| GT1 | 178 | 158 | 29,609 |
| GT2 | 618 | 360 | 77,911 |
| GT3 | 270 | 0 | 12,149 |
| GT4 | 796 | 0 | 35,622 |
| Total | 1,862 | 518 | 155,291 |

The 880 fixed kits are a separate list. Only matching installed content enters the active index. GT2 is required for native evaluation and play. Alternate editions and A-Spec are unverified. See BUILD.md for provenance and reconstruction.

The Windows executable must match SHA-256 21b71d34a7c3946bec9318a795dd2dc41867dbc88dd95f6ed786e3b9b989a599. Local native tests use independently copied volumes. Fingerprints verify compatibility, not authenticity. Never run an untrusted archive.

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
