# fixreview

Local, deterministic fix-review evidence for Solidity/Foundry projects. You give it an audited commit, a fix commit and an auditor-written PoC per finding, and it produces a markdown evidence pack. It does not find bugs, judge severity or certify fixes. The auditor decides.

It makes no LLM calls and sends no telemetry. The only network access is git, submodule and package fetches needed to build the target's own repo.

> **Warning: running fixreview on a repository executes that repository's code on your machine.**
> `forge build`, `forge test` and Slither compile and run the target's contracts and tests. Many Foundry projects set `ffi = true`, which lets a test run arbitrary shell commands. Install steps (`npm`/`yarn`), git submodule URLs and solc downloads are all controlled by the target repo.
> Run it only on repos you trust, or inside a disposable VM or container with no credentials, wallets, SSH keys or cloud tokens in reach. fixreview turns ffi off by default: it sets `ffi = false` in its own workspace copy of `foundry.toml` and checks the result with `forge config` (Forge ignores `FOUNDRY_FFI` in the environment). A manifest can allow ffi with `allow_ffi = true`. Turning ffi off breaks tests that need it. It also refuses or overrides repo settings that would run the repo's own programs or write outside the workspace. That narrows the risk but is not a sandbox. See [SECURITY.md](SECURITY.md).

## Quick start: without Docker

You need Python 3.11+, Git and [Foundry](https://getfoundry.sh). Slither is optional. From the repo root (on Windows use `python` instead of `python3`):

```
python3 -I fixreview/cli.py doctor
git clone https://github.com/Taraxa-project/bridge clones/Taraxa-project_bridge
python3 -I fixreview/cli.py run cases/dev/taraxa_bridge/manifest.toml --finding TOB-TARA-2 --no-slither --no-impact
```

`doctor` lists anything that is missing and how to get it. The last command replays one finding and should end with `TOB-TARA-2 MITIGATED`; the evidence is in `cases/dev/taraxa_bridge/packs/`. For the full report, [install Slither](#install-natively-without-docker) and drop the last three options.

## Quick start: Docker (recommended for repos you don't trust)

The Docker image has pinned versions of everything (Python 3.13, Foundry 1.10.1, Slither 0.11.3, Node), so you install nothing else. It also keeps the target repo's code inside a throwaway container, away from your files and credentials. You only need [Docker](https://docs.docker.com/get-docker/) and this repo.

Build the image once, from the repo root:

```
docker build -t fixreview .
```

Clone the target repos into a Docker volume, then run a case. The commands are the same on macOS, Linux and Windows (PowerShell):

```
docker run --rm -v fixreview-clones:/clones fixreview clone https://github.com/Taraxa-project/bridge Taraxa-project_bridge
docker run --rm -v "${PWD}:/work" -v fixreview-clones:/clones -v fixreview-ws:/ws fixreview run cases/dev/taraxa_bridge/manifest.toml
```

The evidence pack is written to `cases/dev/taraxa_bridge/packs/` in your checkout. Your checkout is mounted at `/work`, so a manifest you write yourself works the same way: put it and its PoCs anywhere in the checkout and pass its path.

Other commands: `fixreview test` (unit tests), `fixreview versions`, `fixreview mutants` (SYNTHETIC mutant commits), and `fixreview help`.

Notes:
- **FFI is off by default**, in the image and natively: fixreview sets `ffi = false` in its workspace copy of the target's `foundry.toml` and confirms it with `forge config`. Every pack records this. Set `allow_ffi = true` in a manifest only for repos you trust. (`-e FOUNDRY_FFI=...` has no effect: Forge ignores that variable.)
- **The image is always `linux/amd64`**, to use the official solc and Foundry builds. On Apple Silicon Docker runs it under emulation: it works, but builds are slower.
- **Clones and workspaces live in the named volumes** `fixreview-clones` and `fixreview-ws`. Remove them with `docker volume rm fixreview-clones fixreview-ws`.

## Platform support

**Linux is the reference platform.** The Docker image above is exactly the stack the reference results were produced on (Debian 12, x86-64).

| Platform | Status |
|---|---|
| **Linux (Debian 12, x86-64) / Docker image** | **Reference.** Tested 2026-12-10: 15/15 unit tests (v0.1); v0.2 (fix impact report): 39/39 unit tests, and the Taraxa and token-bridge packs in `cases/` were generated in the image. On all 28 findings in the included cases (v0.1), status, PoC results, scoped diffs and flags match the Windows packs. Mutant commit hashes reproduce exactly on fresh clones |
| Windows 11, native (PowerShell, no WSL) | Tested: the Taraxa mutant and control packs in `cases/` were generated here (v0.2); the Taraxa fix impact report matches Linux apart from the platform line. **Slither counts may differ from Linux** (see Honest limits and BACKLOG 14) |
| macOS (Intel or Apple Silicon), native | **Not tested yet.** No OS-specific code paths remain. Use the Docker image until a native Mac run is confirmed |

Tested versions:

| Tool | Version | Needed for |
|---|---|---|
| Python | 3.13 (3.11+ required: `tomllib`) | fixreview itself (standard library only) |
| Git | 2.55 (Windows), 2.39 (Linux) | worktrees, submodules, diffs |
| Foundry (`forge`) | 1.10.1 | build and PoC runs |
| Slither / crytic-compile | 0.11.3 / 0.3.11 | Slither delta (optional, `--no-slither` skips it) |
| Node.js | 24 (Windows), 18 (Linux) | only the token-bridge case's `yarn` install step |
| pytest | 8.4 | unit tests only |

## Install natively (without Docker)

fixreview looks for its tools in this order:
- **forge:** `$FOUNDRY_DIR/bin`, then `$XDG_CONFIG_HOME/.foundry/bin`, then `~/.foundry/bin` (where `foundryup` puts it), then `forge` on your `PATH`. A case can pin its own binary with `forge = "<path>"` in its manifest.
- **Slither:** `$FIXREVIEW_SLITHER`, then the repo's own venv (`tools/slither-venv`), then `slither` on your `PATH`.

`tools/` is git-ignored. fixreview runs Slither only as an external process and never imports it (it is AGPL-3.0; see [NOTICE](NOTICE)).

### macOS

1. **Python 3.11 or newer.** The `python3` that ships with macOS is 3.9 and is too old. Install a newer one, for example with Homebrew: `brew install python@3.13`. Check it with `python3 --version`.
2. **Git:** `xcode-select --install` (or `brew install git`).
3. **Foundry 1.10.1:** install `foundryup` from the [Foundry docs](https://getfoundry.sh), then install version 1.10.1 with it. Check it with `~/.foundry/bin/forge --version`.
4. **Apple Silicon only:** solc releases before 0.8.24 have no native Apple Silicon build, so Foundry runs them through Rosetta 2. Install it once with `softwareupdate --install-rosetta`.
5. **Slither**, in its own venv inside the repo:
   ```sh
   python3 -m venv tools/slither-venv
   tools/slither-venv/bin/pip install slither-analyzer==0.11.3 crytic-compile==0.3.11
   ```
6. **Node.js** (only for the token-bridge case): `brew install node`.
7. **pytest** (only for the unit tests): `python3 -m pip install pytest`.

### Linux

1. **Python 3.11 or newer, Git, Node.js.** On Debian 12 or Ubuntu 24.04:
   ```sh
   sudo apt install python3 python3-venv git nodejs npm
   ```
2. **Foundry 1.10.1:** use `foundryup` (see the [Foundry docs](https://getfoundry.sh)), or unpack the official release asset into `~/.foundry/bin`:
   ```sh
   mkdir -p ~/.foundry/bin
   curl -fsSL https://github.com/foundry-rs/foundry/releases/download/v1.10.1/foundry_v1.10.1_linux_amd64.tar.gz | tar -xz -C ~/.foundry/bin
   ~/.foundry/bin/forge --version
   ```
   On ARM machines use the `linux_arm64` asset.
3. **Slither**, in its own venv inside the repo:
   ```sh
   python3 -m venv tools/slither-venv
   tools/slither-venv/bin/pip install slither-analyzer==0.11.3 crytic-compile==0.3.11
   ```
4. **pytest** (only for the unit tests): `python3 -m pip install pytest`, or install it into a venv.

### Windows (native)

Run these in PowerShell from the folder you want the repo in.

1. **Python 3.11 or newer** from python.org, with "Add to PATH" ticked. Check it with `python --version`.
2. **Git for Windows.** Turn on long paths, because some targets have deep submodule trees:
   ```powershell
   git config --global core.longpaths true
   ```
3. **Foundry 1.10.1.** Install it so that `forge.exe` sits in `%USERPROFILE%\.foundry\bin\`. You can run `foundryup` from Git Bash, or unzip the Windows asset from the official [Foundry v1.10.1 release](https://github.com/foundry-rs/foundry/releases) into that folder. Check it with `& "$env:USERPROFILE\.foundry\bin\forge.exe" --version`.
4. **Slither**, in its own venv inside the repo:
   ```powershell
   python -m venv tools\slither-venv
   ```
   ```powershell
   tools\slither-venv\Scripts\python.exe -m pip install slither-analyzer==0.11.3 crytic-compile==0.3.11
   ```
5. **Node.js** (only for the token-bridge case, whose manifest runs `npx yarn install --ignore-scripts`).
6. **pytest** (only for the unit tests): `python -m pip install pytest`.

### Get the target repos

The manifests look for each target clone in `clones/` in this repo, or in the folder named by the `FIXREVIEW_CLONES` environment variable. If a clone is missing, fixreview prints the `git clone` command for it. Workspaces (one git worktree per commit) go to `FIXREVIEW_WS`, or by default to `_ws/` next to the manifest. Both locations are outside git tracking. To keep the clones somewhere else:

macOS and Linux:

```sh
export FIXREVIEW_CLONES=~/fixreview-clones
git clone https://github.com/Taraxa-project/bridge "$FIXREVIEW_CLONES/Taraxa-project_bridge"
git clone https://github.com/OffchainLabs/token-bridge-contracts "$FIXREVIEW_CLONES/OffchainLabs_token-bridge-contracts"
```

Windows (PowerShell):

```powershell
$env:FIXREVIEW_CLONES = "C:\fixreview-clones"
```
```powershell
git clone https://github.com/Taraxa-project/bridge "$env:FIXREVIEW_CLONES\Taraxa-project_bridge"
```
```powershell
git clone https://github.com/OffchainLabs/token-bridge-contracts "$env:FIXREVIEW_CLONES\OffchainLabs_token-bridge-contracts"
```

Read each target's `foundry.toml`, `.gitmodules` and install scripts before the first run (see [SECURITY.md](SECURITY.md)).

## Run

From the repo root. The commands below work as written in a macOS/Linux shell and in PowerShell (use `python` instead of `python3` on Windows):

```
python3 -I fixreview/cli.py run <manifest.toml> [--finding ID ...] [--no-slither] [--no-impact] [--no-cache] [--out DIR]
```

The included cases:

```
python3 -I fixreview/cli.py run cases/dev/taraxa_bridge/manifest.toml
python3 -I fixreview/cli.py run cases/dev/taraxa_bridge/controls.toml --out cases/dev/taraxa_bridge/packs/controls
python3 -I fixreview/cli.py run cases/dev/token_bridge/manifest.toml
```

The SYNTHETIC mutant cases need their mutant commits first. `make_mutants.py` writes them into your local clones as `refs/fixreview/mutants/<id>`, using git plumbing with a fixed author, date and message and the file's exact bytes, so the commit hashes match the manifests on every OS (checked on fresh clones on Linux). It never pushes anything.

```
python3 -I cases/dev/mutants/make_mutants.py
python3 -I fixreview/cli.py run cases/dev/mutants/taraxa_mutants.toml
python3 -I fixreview/cli.py run cases/dev/mutants/token_bridge_mutants.toml
```

Unit tests (no network; tests that need forge, Slither or an already-downloaded solc 0.8.x are skipped without them):

```
python3 -m pytest tests -q
```

A run overwrites the committed packs for that case. Expect differing timestamps and build times; statuses should not change.

## Per finding

1. **Workspace:** a cached git worktree per commit, with submodules initialised and an optional install step (e.g. yarn). Top-level submodules must sit at their pinned commits, and the repo's settings must pass the [safety checks](SECURITY.md#what-fixreview-limits); otherwise the result is `SETUP_FAILED`.
2. **Build:** `forge build` at the audited and fix commits.
3. **PoC baseline:** the PoC is injected into `poc_dir` and run on the audited commit.
4. **Replay:** the same PoC runs on the fix commit (`replay`, defaulting to `fix`).
5. **Scoped diff:** `diff_base..fix` (default: the fix commit's parent). It lists changed files and Solidity functions, and raises these flags:
   - `UNRELATED_FILE`
   - `UNRELATED_FUNCTION`
   - `CONTRACT_LEVEL_CHANGE`
   - `DEPENDENCY_CHANGE`
6. **Slither delta:** audited vs replay commit, excluding informational and optimization detectors, with `lib/`, `test/` and `script/` filtered. Slither runs as an external process, so its AGPL code is never imported.
7. **Evidence pack:** `<FINDING>.md`, plus `index.md`, `impact.md` (the [fix impact report](#fix-impact-report)), `results.json` and `timings.json`.

## Fix impact report

For each (audited commit, fix commit) pair, fixreview also shows what the fix changed or broke **beyond the findings**. The PoC replay stays as a supporting check. All four checks are free, local and deterministic, use no LLM, and are on by default. Each can be turned off in the manifest (`[impact.<check>] enabled = false`), and `--no-impact` skips all four.

1. **Test-suite diff.** The project's own `forge test --json` at both commits, with the same toolchain, ffi off and a fixed fuzz seed. Each test is classified as PASS->FAIL (the headline: **newly failing**), FAIL->PASS, FAIL->FAIL, PASS->PASS, added, removed, or renamed/moved (when detectable). A test whose contract fails in `setUp` is NOT_RUN and counts as failing. If the suite does not build or run at either commit, the result is **TESTS_UNAVAILABLE** with the reason. That is never a pass.
2. **Changed-but-untested lines.** `forge coverage --report lcov` at the fix commit, intersected with the lines the fix added or modified (scoped diff A), per file and per finding: changed executable lines, covered, uncovered, and the exact uncovered line ranges. If coverage fails, the result is **COVERAGE_UNAVAILABLE** with the reason. `--ir-minimum` is used only if the manifest asks for it (it changes compilation), and it is then disclosed.
3. **Attack-surface diff.** Slither printers (`contract-summary`, `function-summary`, `entry-points`; external process) at both commits. Per contract it lists external/public functions added, removed or with a changed signature; visibility changes; modifiers added or removed (access-control-like names marked AC); new external calls, low-level calls, delegatecall and selfdestruct; and payable changes. Each change is mapped to the findings whose declared scope covers it, or marked "outside finding scope". If Slither fails at a commit, the result is **SURFACE_UNAVAILABLE**.
4. **Storage-layout diff.** `forge inspect <contract> storageLayout` at both commits, for deployable contracts that compile a changed file. It flags removed variables, variables inserted before existing ones, shifted or reordered slots, type changes (struct members included) and storage-gap changes; appended variables are listed separately. Upgradeable markers (Initializable, UUPSUpgradeable, ERC1967, ERC-7201 namespaces) are shown, and the section is labelled "relevant mainly for upgradeable contracts". If inspect fails, the result is **LAYOUT_UNAVAILABLE**.

Output, next to the per-finding packs:
- `impact.md`: summary counts per check, then each check, then the PoC statuses, scoped-diff flags and Slither delta.
- `results.json`: the same data, machine-readable.
- `timings.json`: run times per check and commit.

`impact.md` and `results.json` contain no timestamps or durations, so the same inputs give byte-identical files. Everything is worded "flagged for review, exploitability not assessed". Every UNAVAILABLE state shows its reason. The toolchain versions, the effective `forge config` of each commit, and every override (ffi, solc, isolate, fuzz seed, network block, ir-minimum) are disclosed at the top.

Limits on the target's own tests: ffi is off unless `allow_ffi = true`, tests cannot write files unless `trust_repo = true`, and the test suite and coverage run with every HTTP(S) proxy variable pointing at a closed local port, so fork tests over HTTP cannot reach a chain (WebSocket URLs written into a test are not blocked). Tests that need ffi or a fork therefore fail at both commits.

Example, from the Taraxa dev case (excerpts from `cases/dev/taraxa_bridge/packs/taraxa-bridge/impact.md`):

```
| Check | Result |
|---|---|
| Test-suite diff | 0 newly failing, 0 newly passing, 318 failing at both, 28 added (18 of them failing at the fix commit), 0 removed, 0 renamed or moved; 6 of 6 commit pair(s) compared |
| Diff coverage | 41 changed line(s), 21 executable, 2 covered, 19 uncovered in 7 range(s) |
| Attack surface | 16 change(s): 4 in a finding's scope, 12 outside finding scope, 0 involving access-control-like modifiers |
| Storage layout | 41 contract(s) compared; 0 with flagged changes (0 change(s)), 0 with appended variables only |

### P6: `f82dd87c7e` -> `cc6b08fddf`   (attack surface, TOB-TARA-7)
| signature_changed    | NativeConnectorLogic.lock(uint256) | lock() -> lock(uint256)  | NativeConnector | TOB-TARA-7 |
| low_level_call_added | NativeConnectorLogic.lock(uint256) | msg.sender.call{value}   | NativeConnector | TOB-TARA-7 |
```

What this example shows, and its limit: 53 of Taraxa's 54 tests deploy through the OpenZeppelin upgrades plugin, which validates through ffi, so with ffi off they fail in `setUp` at every commit. The test-suite diff therefore has almost nothing to compare, and almost every changed line counts as uncovered. The report says so rather than passing it.

## Replay statuses (only MITIGATED passes)

| Status | Meaning |
|---|---|
| SETUP_FAILED | Checkout, submodules (incl. pin check) or install failed at either commit |
| BUILD_FAILED | The project doesn't compile at either commit |
| BASELINE_BROKEN | The PoC doesn't compile, or its setUp fails, on the audited commit |
| POC_INVALID | The PoC runs on the audited commit but doesn't demonstrate the issue |
| POC_NEEDS_UPDATE | The PoC demonstrated the issue but doesn't compile or set up on the fix commit |
| REVERT_UNEXPECTED | On the fix commit the PoC reverts for a reason not listed in `mitigation_reverts` |
| MITIGATED | On the fix commit the exploit assertion fails, or it reverts with a listed mitigation error |
| NOT_MITIGATED | The PoC still passes on the fix commit |

A finding with no PoC is reported as "not evaluated", with build, diff and Slither evidence only.

## PoC convention

A PoC is a Foundry test (default name `test_exploit`) that **passes while the issue is exploitable**:
- The exploit assertion's message must start with `FIXREVIEW_ASSERT`. That's how an assertion failure (MITIGATED) is told apart from an unexpected revert.
- Setup checks must **not** carry the marker.
- Inheriting the project's own test fixture is encouraged.
- Old (<1.8) and new forge-std both work: the marker is read from the revert reason or from the `-vv` decoded logs.

## Manifest (TOML)

`[project]` fields:
- `name`, `repo`, `clone` (local clone path; `$VAR`, `${VAR}` and `%VAR%` are expanded), `audited`
- optional: `workspace_root`, `install`, `poc_dir`, `timebox_seconds`
- optional toolchain pin: `forge` (path to a pinned Foundry binary) and `solc` (passed as `--use`). Both are recorded in every pack.
- optional `allow_ffi = true`: let the target's tests and PoCs use ffi (off by default; disclosed in every pack).
- optional `trust_repo = true`: lift the limits in [SECURITY.md](SECURITY.md#what-fixreview-limits) (custom compiler programs, file writes, `.env`); disclosed in every pack.
- optional `[project.build_env]`: environment variables for every forge command (e.g. `FOUNDRY_ISOLATE = "false"`); disclosed.
- `[project.submodule_url_overrides]` (`path = url`): only for a dependency whose original host is gone. The pinned commit must still match, and the override is disclosed in the pack.

`[[finding]]` fields:
- `id`, `title`, `severity`, `fix`
- optional:
  - `replay`
  - `diff_base` (`"parent"` by default)
  - `scope_files`, `scope_functions`
  - `poc`, `poc_test`, `poc_fix` (a disclosed variant for the fix commit)
  - `mitigation_reverts`
  - `reference_status` (shown, never used)

`[impact.<check>]` tables (all optional; every check is on by default), see [Fix impact report](#fix-impact-report):
- `[impact.tests]`: `enabled`, `timeout_seconds` (1800), `fuzz_seed` (`"0x1"`), `filter` (a table with any of `match_path`, `no_match_path`, `match_contract`, `no_match_contract`, `match_test`, `no_match_test`)
- `[impact.coverage]`: `enabled`, `timeout_seconds` (2400), `filter` (defaults to the tests filter), `ir_minimum` (false; true passes `--ir-minimum`, which changes compilation and is disclosed)
- `[impact.surface]`: `enabled`, `timeout_seconds` (900)
- `[impact.layout]`: `enabled`, `timeout_seconds` (900), `all_contracts` (false: only contracts that compile a changed file)

## Included cases (dev set only)

| Case | Source | What's included |
|---|---|---|
| Taraxa bridge v2 | Trail of Bits public review, 2024-07 (CC BY-SA 4.0) | manifest, 4 PoCs, 4 negative controls (+1 control PoC), packs |
| OffchainLabs token bridge (yield-bearing bridge) | Trail of Bits public review, 2026-08 (CC BY-SA 4.0) | manifest, 4 PoCs, packs |
| SYNTHETIC mutants of those fixes | generated by `make_mutants.py` | generator, 2 manifests, packs |

These are development cases: the PoCs were written while the tool was being built, by its author, who knew the fixes. A frozen, held-out benchmark set exists outside this repo and has not been run.

## Results to date (dev set only)

| Measure | Result | Caveat |
|---|---|---|
| Agreement with the published fix status | **7 / 7** findings, 2 projects | PoCs written by the tool's author **with knowledge of the fixes** |
| **SYNTHETIC** remove and weaken mutants caught | **9 / 10** (Wilson 95% interval 0.60–0.98) | **SYNTHETIC** single-line mutants of the same fixes; not a real-world rate |
| **SYNTHETIC** swap-revert mutants flagged REVERT_UNEXPECTED | **3 / 3** | **SYNTHETIC**; still-effective fixes flagged for review by design; not counted as recall |
| Negative controls with the intended status | 4 / 4 | engine checks, not findings |

There is no benchmark result yet. See [DEMO.md](DEMO.md) for the Taraxa walk-through.

## Honest limits

- **This is not an accuracy estimate.** 7 PoC-evaluated findings in 2 projects show that the mechanics work. They don't measure how often fixreview is right on fixes it hasn't seen.
- **The PoCs are not independent.** The tool's author wrote every PoC with knowledge of the published fixes. A PoC written blind could fail in ways these didn't.
- **MITIGATED means *this* PoC no longer succeeds.** Other exploit paths, variants and the finding's root cause are not tested. One SYNTHETIC mutant (TARA-4 weakened `i > 0` → `i > 1`) passed as MITIGATED because the PoC repeats a single signature: a weak PoC gives a weak verdict.
- **The SYNTHETIC mutant numbers are not real-world recall.** They are single-line edits of fixes the PoCs were written against.
- **Token-bridge fix commits are inferred.** The report gives no per-finding commits, so the fix commits come from commit messages in PR #205, and every finding is replayed on the PR merge.
- **The Slither delta spans the whole audited→replay range**, not just the fix. Use the scoped diff for attribution. Slither is heuristic, and a reworded detector description can show up as one removed hit plus one introduced hit.
- **The project's own test suite runs with ffi off and no network.** Suites that need ffi (for example the OpenZeppelin upgrades plugin's validation) or a fork cannot run, and the test-suite diff then has little to say. See the fix impact report's own limits.
- **Function mapping uses regex and brace matching**, not a Solidity parser.
- **Tested on Windows (native) and Linux (Debian 12 container); not yet on macOS.** On Windows, git cannot place deeply nested submodules; fixreview fetches those through a short temporary folder at the same pinned commit. Keep the repo in a folder with a short path anyway.
- **Slither counts can differ between operating systems.** fixreview ignores a target's `slither.db.json` triage file on every OS, but Slither itself applies a target's `slither.config.json` path filters differently on Windows. On the token-bridge case Windows reports 26 → 28 hits and Linux 12 → 10. Replay statuses, diffs and flags are not affected.
- **It runs untrusted code.** See the warning above and [SECURITY.md](SECURITY.md).
- A third dev case (Bunni v2) did not build from public sources (its own solc and v4-core pins conflict). It is not included here, though [DEMO.md](DEMO.md) mentions one diff flag from it.

Planned work is in [BACKLOG.md](BACKLOG.md).

## Related work

- Sofia Bobadilla, Monica Jin and Martin Monperrus. **"Do Automated Fixes Truly Mitigate Smart Contract Exploits?"** *IEEE Transactions on Software Engineering*, 2025. [arXiv:2501.04600](https://arxiv.org/abs/2501.04600), doi:[10.1109/tse.2025.3618123](https://doi.org/10.1109/tse.2025.3618123).
  The paper evaluates 20 automated program repair tools on 143 vulnerable contracts. It replays 91 manually written, executable exploits against each patch and reports an exploit mitigation rate of 29–74%. fixreview uses the same core check (does the exploit still work after the patch?), at a far smaller scale, on human-written fix commits from audit fix reviews. It adds a scoped diff and a Slither delta for the auditor. It makes no claim about repair tools.

## Licence

Apache-2.0 (see [LICENSE](LICENSE)). Third-party tools and case-data attributions are listed in [NOTICE](NOTICE).
