# CTRL-2-invalid: TARA-2 PoC without the edge case (cannot demonstrate the issue)

**Replay status: POC_INVALID** (needs attention)

> The PoC runs on the audited commit but does not demonstrate the issue (exploit assertion fails or reverts).

Reason: audited: PoC failed: FIXREVIEW_ASSERT: Maths.add(a, int256.min) reverts or returns a wrong value

## Disclosures

- FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy (forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. Tests that need ffi fail at both commits.

## Inputs

| | |
|---|---|
| Project | taraxa-bridge |
| Severity (report) |  |
| Audited commit | `f82dd87c7e23358c74f7dc37451ca61110b60942` |
| Replay (fix) commit | `c905118c952d260a7da4b98be17711b94ea11254` |
| Diff A (this fix's own change) | `8897359bbd`..`c905118c95` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64 |
| Declared scope files | src/lib/Maths.sol |
| Declared scope functions | (not declared) |
| PoC | `pocs/CTRL_TARA2_NoEdgeCase.t.sol` (sha256 4d092f9c04e0), test `test_exploit` |
| Expected mitigation reverts | (none) |

## Build

| Commit | Setup | Build |
|---|---|---|
| audited | cached | ok (36 s)  |
| fix | cached | ok (35 s)  |

## PoC replay

| Commit | Result | Reason |
|---|---|---|
| audited | fail | FIXREVIEW_ASSERT: Maths.add(a, int256.min) reverts or returns a wrong value |
| fix | - |  |

## Scoped diff A: this fix's own change

`8897359bbd`..`c905118c95`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| src/lib/Maths.sol | source | yes | 3/0 | Maths.add |

**Flags (for review, exploitability not assessed)**

- none

Test files changed: 1 (`test/Math.t.sol`)

## Slither delta (audited to fix commit range; heuristic; for review, exploitability not assessed)

Excludes informational and optimization detectors; lib/, test/ and script/ filtered. The target repo's own Slither triage file (slither.db.json), if any, is ignored.

Detector results: 8 at audited, 6 at fix. Introduced: 0. Removed: 2.

**No longer reported**

- [High/Medium] unchecked-transfer: ERC20LockingConnectorLogic.applyState(bytes) ignores return value by IERC20(token).transfer(transfers[i].account,transfers[i].amount)
- [Low/Medium] calls-loop: ERC20LockingConnectorLogic.applyState(bytes) has external calls inside a loop: IERC20(token).transfer(transfers[i].account,transfers[i].amount)

## Reference (not used by the engine)

Fix status published in the audit report: **expect POC_INVALID**. Shown for dev-set evaluation only.

## Limits

- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.
- Every flag and Slither item is for review, exploitability not assessed. None of them implies a missed issue.
- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.
- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.

Tools: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64. Generated 2026-12-10T21:33:28.
