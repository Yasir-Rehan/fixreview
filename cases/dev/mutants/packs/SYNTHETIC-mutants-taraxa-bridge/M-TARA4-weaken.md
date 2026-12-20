# M-TARA4-weaken: SYNTHETIC weaken mutant of the TOB-TARA-4 fix

**Replay status: MITIGATED** (pass)

> The PoC demonstrated the issue on the audited commit, and on the fix commit the exploit assertion fails or the call reverts with a listed mitigation error.

Reason: fix: reverts with expected mitigation error DuplicateSignatures (DuplicateSignatures(0xF80999DCaF1cd7eE68F8b72C4e9451581A92bb56))

## Disclosures

- FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy (forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. Tests that need ffi fail at both commits.

## Inputs

| | |
|---|---|
| Project | SYNTHETIC-mutants-taraxa-bridge |
| Severity (report) | synthetic |
| Audited commit | `f82dd87c7e23358c74f7dc37451ca61110b60942` |
| Replay (fix) commit | `ea2600c10eb39be8f762a2803c34d17d13fc32bf` |
| Diff A (this fix's own change) | `dd50260783`..`ea2600c10e` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64 |
| Declared scope files | src/eth/TaraClient.sol |
| Declared scope functions | (not declared) |
| PoC | `../taraxa_bridge/pocs/TARA4_DuplicateSignatures.t.sol` (sha256 77431ff2e7a4), test `test_exploit` |
| Expected mitigation reverts | DuplicateSignatures, SignaturesNotSorted |

## Build

| Commit | Setup | Build |
|---|---|---|
| audited | cached | ok (50 s)  |
| fix | cached | ok (35 s)  |

## PoC replay

| Commit | Result | Reason |
|---|---|---|
| audited | pass |  |
| fix | fail | DuplicateSignatures(0xF80999DCaF1cd7eE68F8b72C4e9451581A92bb56) |

## Scoped diff A: this fix's own change

`dd50260783`..`ea2600c10e`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| src/eth/TaraClient.sol | source | yes | 1/1 | TaraClient.getSignaturesWeight |

**Flags (for review, exploitability not assessed)**

- none

## Slither delta (audited to fix commit range; heuristic; for review, exploitability not assessed)

Excludes informational and optimization detectors; lib/, test/ and script/ filtered. The target repo's own Slither triage file (slither.db.json), if any, is ignored.

Detector results: 8 at audited, 6 at fix. Introduced: 0. Removed: 2.

**No longer reported**

- [High/Medium] unchecked-transfer: ERC20LockingConnectorLogic.applyState(bytes) ignores return value by IERC20(token).transfer(transfers[i].account,transfers[i].amount)
- [Low/Medium] calls-loop: ERC20LockingConnectorLogic.applyState(bytes) has external calls inside a loop: IERC20(token).transfer(transfers[i].account,transfers[i].amount)

## Reference (not used by the engine)

Fix status published in the audit report: **SYNTHETIC; expected MITIGATED (PoC repeats one signature 6x, so skipping only the first pair is not caught)**. Shown for dev-set evaluation only.

## Limits

- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.
- Every flag and Slither item is for review, exploitability not assessed. None of them implies a missed issue.
- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.
- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.

Tools: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64. Generated 2026-12-10T21:25:29.
