# TOB-TARA-4: Missing validation allows signatures to be duplicated to finalize any PillarBlock

**Replay status: MITIGATED** (pass)

> The PoC demonstrated the issue on the audited commit, and on the fix commit the exploit assertion fails or the call reverts with a listed mitigation error.

Reason: fix: reverts with expected mitigation error DuplicateSignatures (DuplicateSignatures(0xF80999DCaF1cd7eE68F8b72C4e9451581A92bb56))

## Disclosures

- FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy (forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. Tests that need ffi fail at both commits.

## Inputs

| | |
|---|---|
| Project | taraxa-bridge |
| Severity (report) | High |
| Audited commit | `f82dd87c7e23358c74f7dc37451ca61110b60942` |
| Replay (fix) commit | `dd5026078377212ff350a9bf0ed4519d0c880155` |
| Diff A (this fix's own change) | `c905118c95`..`dd50260783` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64 |
| Declared scope files | src/eth/TaraClient.sol |
| Declared scope functions | finalizeBlocks, getSignaturesWeight |
| PoC | `pocs/TARA4_DuplicateSignatures.t.sol` (sha256 77431ff2e7a4), test `test_exploit` |
| Expected mitigation reverts | DuplicateSignatures, SignaturesNotSorted |

## Build

| Commit | Setup | Build |
|---|---|---|
| audited | cached | ok (29 s)  |
| fix | cached | ok (31 s)  |

## PoC replay

| Commit | Result | Reason |
|---|---|---|
| audited | pass |  |
| fix | fail | DuplicateSignatures(0xF80999DCaF1cd7eE68F8b72C4e9451581A92bb56) |

## Scoped diff A: this fix's own change

`c905118c95`..`dd50260783`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| src/errors/ClientErrors.sol | source | no | 2/0 |  |
| src/eth/TaraClient.sol | source | yes | 17/1 | TaraClient.getSignaturesWeight |

**Flags (for review, exploitability not assessed)**

- UNRELATED_FILE: `src/errors/ClientErrors.sol`: source file changed outside the finding's declared scope
- CONTRACT_LEVEL_CHANGE: `src/eth/TaraClient.sol`: change outside any function body (state variables, events, errors, imports, inheritance)

Test files changed: 1 (`test/TaraClient.t.sol`)

## Slither delta (audited to fix commit range; heuristic; for review, exploitability not assessed)

Excludes informational and optimization detectors; lib/, test/ and script/ filtered. The target repo's own Slither triage file (slither.db.json), if any, is ignored.

Detector results: 8 at audited, 6 at fix. Introduced: 0. Removed: 2.

**No longer reported**

- [High/Medium] unchecked-transfer: ERC20LockingConnectorLogic.applyState(bytes) ignores return value by IERC20(token).transfer(transfers[i].account,transfers[i].amount)
- [Low/Medium] calls-loop: ERC20LockingConnectorLogic.applyState(bytes) has external calls inside a loop: IERC20(token).transfer(transfers[i].account,transfers[i].amount)

## Reference (not used by the engine)

Fix status published in the audit report: **resolved**. Shown for dev-set evaluation only.

## Limits

- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.
- Every flag and Slither item is for review, exploitability not assessed. None of them implies a missed issue.
- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.
- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.

Tools: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64. Generated 2026-12-10T15:33:32.
