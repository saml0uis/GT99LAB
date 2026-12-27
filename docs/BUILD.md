# Build GT99LAB 0.1.0-rc.9

For maintainers only. Player uses .NET Framework 4.8. The authoring tools include Python. Use Windows x64, Node 24.18.0, npm with lockfile v3, Python 3.10.9 for packaging and VS 2022 x64 Developer PowerShell with MASM 14.44.35207. Run from the checkout root. This is the complete dependency acquisition step.

~~~powershell
New-Item -ItemType Directory -Force build | Out-Null
$url = 'https://www.python.org/ftp/python/3.14.4/python-3.14.4-embed-amd64.zip'
$zip = 'build/python-3.14.4-embed-amd64.zip'
Invoke-WebRequest -Uri $url -OutFile $zip
if ((Get-FileHash -Algorithm SHA256 $zip).Hash -ne 'cda80a9b1e75c0f1b4f9872ca1b417f0d19bce32facc811aea9180e70fad5fb9') { throw 'Unexpected Python archive' }
npm.cmd ci --ignore-scripts --no-fund --no-audit
if ($LASTEXITCODE) { throw 'Install failed' }
$csc = Join-Path $env:VSINSTALLDIR 'MSBuild\Current\Bin\Roslyn\csc.exe'
python -B tools/package.py --csc $csc --out build
~~~

The packager verifies the official upstream ZIP before extracting every member unmodified. Pass --python-zip to use an offline copy. No previous GT99LAB release, game, native cache, private lab, save or local measurement run is needed to build.
 
The lockfile selects package versions and integrity hashes. Offline maintainers with the exact packages cached can add --offline. If ml64.exe is outside PATH pass --assembler with its full path. The packager verifies generated x64 helper hashes and writes a ZIP and a separate SHA-256. File checksums are relative to the GT99LAB folder. Use START HERE for a fresh extraction and smoke check both launchers.

## Player

Interactive full Setup calls the bundled installer after catalogue setup and user confirmation. The unattended --setup PATH option and explicit --authoring-only leave a clean game unchanged. Editor startup never installs Player. Native generation, GT Auto checks and Workshop builds use the verified original backup on patched installations. BUILD.json pins the bundled installer hash. RC7 compatibility hashes identify the previous build and require no RC7 build artifact.


Both archives use the same deterministic x64 WinForms build from player/*.cs, tools/player.py, studio/events_native.py and native/*.asm. Use the VS 2022 Roslyn compiler, not the older Framework csc. With Python and those build tools alone, run the following in a clean checkout for a standalone Player executable.

~~~powershell
python -B tools/player.py (Get-Command ml64.exe).Source $csc
~~~

Player reads the source benchmark identifiers to allow known serials and hash the supported RM selector, body and paint combinations. It contains no tune solver, per-car measurement matrix, saves, game program or volume. The supplied game is only required at install time. The installer verifies the original file and each changed instruction. The code section is project-generated. Variable event data resides in a separate non-executable section. A process-local flag shares one startup decision across menu and league readers. At installation Player saves a byte-identical copy of itself as EVENTS/GT99LAB/Reader.exe and embeds the exact expected image in a read-only reference section. On the first league or layout request, the adapter locates this fixed file relative to the running application, checks its bytes under a deny-write handle, and starts its windowless reader mode. Only a bounded anonymous data mapping is inherited. After successful completion the game takes a private copy and disposes of the mapping. No per-launch patching or persistent compiled bank is needed. The reader checks the pinned game volume before returning any custom data. Layout edits splice small new JSON fragments into GT99's own decoded menu in memory.

See PLAYER.txt for the wire format and limits. The two ZIPs and both SHA files go to the requested output folder. Do not distribute any installed or generated copy.

## Reference and installation boundaries

The original Windows executable, assembled helpers, output image hashes and base game resources remain pinned. The release uses no prior release archive or local game installation as a build input. The reference fingerprints in studio/pins.py identify known title combinations. A different title fingerprint triggers a local inventory. Never replace a pin with a user-supplied hash to force a match.

benchmarks/signatures.json is maintained source. It contains decoded vehicle identity hashes, the GT2 physics identity, evaluator fingerprints and 173 known RM paint selector mappings. Setup builds executable images exclusively with trusted adapters and these reference selectors. The hashes of those images must still match. Unknown local IDs, paint and tuning choices remain data. They never supply assembler code or patch offsets.

For a maintainer refresh only, use the shipped Python with tools/signatures.py PROGRAMS GAME OUTPUT against all four verified reference titles, then review the diff and the SIGNATURES pin. The importer rejects non-reference titles. No signature generation is needed for a normal release build. Input hashes establish compatibility only. They do not establish authorship.

studio/inventory.py checks index tables, object bounds, file lengths and digests. studio/materialize.py validates decoded records it consumes. The tuning signature covers stable content ID, non-localized descriptor metadata, catalogue ratings and layout, and the complete decoded structural vehicle section after its display header. Structural material or paint changes may cause conservative extra checks. Separate mesh buffers, texture payloads, sounds and localized labels are outside this signature. Both GT2 shared classic physics records must match. Other GT2 tables are outside this candidate's native coverage.

An installed car and its relevant RM link must match for reference measurements to apply. Local checkpoints bind the constructor and worker revision, tuning serial map, shared profile, model and optional RM signatures, expected grip and job inputs. Setup accepts a completed result only when its inputs and every saved batch agree. Missing or invalid results go back to measurement. The scripted GT Auto order uses a temporary GTLS 17 career and checks the GTLS 16 purchase output, CRC, selected car, body, selector range and aero. This reader is separate from the Workshop injector.

## Fitted opponent data

The reviewed sources are benchmarks/index.ndjson plus gt1 through gt4.ndjson. Keep these five files and signatures.json in source control. tools/measurements.py RUN OUTPUT is the optional importer for the original measurement run format. It records run input hashes, checks conversion templates and cardinalities, and writes the five tables. It cannot repeat the experiment by itself. The checkout provides its results. Normal packaging verifies and XZ-compresses them per title. No binary cache is required to build.

Each title starts with supported tyre grades, paint lookup IDs and fixed kit descriptors. Each subsequent row stores order, car ID, conversion ID, optional selector and two aero readings, grip, mass and power package choices, observations, stock metrics and fee. Each observation records the two package indices, measured PS, kg and front/rear aero. The shared index identifies part serials and seed membership. The 132-byte constructor and paint data are excluded. Local setup resolves content hashes and colour choices and supplies just the selector and aero inputs at offsets 28, 82 and 83. GT99 constructs the actual setup.

At setup, studio/bench.py checks only the installed title tables and shared index. studio/materialize.py combines the measurements with local game records, validates native outputs and writes the fitted cache. A ready stamp is published after successful generation. Rerun setup to retry an interrupted index build. Verified native file copies resume at checkpoints. Refine uses studio/grid_native.py and the locally constructed worker to measure selected additional combinations and validate PS, mass, grip and conversion constraints before accepting results. User refinements remain private.

## Optional independent measurement

After setup, a maintainer can replay the nominated combinations on their own supported installation with the same native evaluator as Refine. From the checkout, set $p to the full path of the extracted Programs directory and run the following command.

~~~powershell
& "$p/python/python.exe" -I -B tools/remeasure.py "$p" --models gt1-car-009 gt2-t-rdn --plan-only
~~~

Remove --plan-only to measure. Replace --models and its list with --all-installed for a long full run. This is never part of setup. Verified chunks resume under Programs/StudioData/test-artifacts. The output identifies model, observation offset, mass and motor indices, PS, kg and both aero values. It stops on differences and leaves the active tables intact. Original input selection, fixed kits and calibration choices remain maintained metadata.
