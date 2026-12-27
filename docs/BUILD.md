# Build GT99LAB 0.1.0-rc.3

For maintainers only. End users run the three CMD files with the included interpreter. Use Windows x64, Node 24.18.0, npm with lockfile v3, Python 3.10.9 for packaging and VS 2022 x64 Developer PowerShell with MASM 14.44.35207. Run from the checkout root. This is the complete dependency acquisition step.

~~~powershell
New-Item -ItemType Directory -Force build | Out-Null
$url = 'https://www.python.org/ftp/python/3.14.4/python-3.14.4-embed-amd64.zip'
$zip = 'build/python-3.14.4-embed-amd64.zip'
Invoke-WebRequest -Uri $url -OutFile $zip
if ((Get-FileHash -Algorithm SHA256 $zip).Hash -ne 'cda80a9b1e75c0f1b4f9872ca1b417f0d19bce32facc811aea9180e70fad5fb9') { throw 'Unexpected Python archive' }
npm.cmd ci --ignore-scripts --no-fund --no-audit
if ($LASTEXITCODE) { throw 'Install failed' }
python -B tools/package.py --out build
~~~

The packager verifies the official upstream ZIP before extracting every member unmodified. Pass --python-zip to use an offline copy. No previous GT99LAB release, game, native cache, private lab, save or local measurement run is needed to build.
 
The lockfile selects package versions and integrity hashes. Offline maintainers with the exact packages cached can add --offline. If ml64.exe is outside PATH pass --assembler with its full path. The packager verifies generated x64 helper hashes and writes a ZIP and a separate SHA-256. File checksums are relative to the GT99LAB folder. Use START HERE for a fresh extraction and smoke check both launchers.

For reproducibility, do not change the pinned executable or accept another index by replacing a hash. studio/pins.py contains aggregate content fingerprints for each title. Setup takes the SHA-256 of sorted-key Python JSON mapping relative content paths to byte length and SHA-256 for each .ovi and .ovf excluding tilde variants. studio/events_native.py and native/ implement project-owned adapters. Setup constructs the complete event image from locally supplied code and checks the output digest. The Workshop adapter validates the selected build separately. These adapters are specific to this exact build.


## Fitted opponent data

The reviewed sources are benchmarks/index.ndjson plus gt1 through gt4.ndjson. Keep these five files in source control. tools/measurements.py RUN OUTPUT is the optional importer for the original measurement run format. It records run input hashes, checks conversion templates and cardinalities, and writes the five tables. It cannot repeat the experiment by itself. The checkout provides its results. Normal packaging verifies and XZ-compresses them per title. No binary cache is required to build.

Each title starts with supported tyre grades, paint lookup IDs and fixed kit descriptors. Each subsequent row stores order, car ID, conversion ID, optional selector and two aero readings, grip, mass and power package choices, observations, stock metrics and fee. Each observation records the two package indices, measured PS, kg and front/rear aero. The shared index identifies part serials and seed membership. The 132-byte constructor and paint data are excluded. Local setup resolves content hashes and colour choices and supplies just the selector and aero inputs at offsets 28, 82 and 83. GT99 constructs the actual setup.

At setup, studio/bench.py checks only the installed title tables and shared index. studio/materialize.py combines the measurements with local game records, validates native outputs and writes the fitted cache. A ready stamp is published after successful generation. Rerun setup to retry an interrupted index build. Verified native file copies resume at checkpoints. Refine uses studio/grid_native.py and the locally constructed worker to measure selected additional combinations and validate PS, mass, grip and conversion constraints before accepting results. User refinements remain private.

## Optional independent measurement

After setup, a maintainer can replay the nominated combinations on their own supported installation with the same native evaluator as Refine. From the checkout, set $p to the full path of the extracted Programs directory and run the following command.

~~~powershell
& "$p/python/python.exe" -I -B tools/remeasure.py "$p" --models gt1-car-009 gt2-t-rdn --plan-only
~~~

Remove --plan-only to measure. Replace --models and its list with --all-installed for a long full run. This is never part of setup. Verified chunks resume under Programs/StudioData/test-artifacts. The output identifies model, observation offset, mass and motor indices, PS, kg and both aero values. It stops on differences and leaves the active tables intact. Original input selection, fixed kits and calibration choices remain maintained metadata.
