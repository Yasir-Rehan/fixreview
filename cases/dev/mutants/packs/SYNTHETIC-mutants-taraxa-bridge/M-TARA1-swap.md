# M-TARA1-swap: SYNTHETIC swap-revert mutant of the TOB-TARA-1 fix

**Replay status: REVERT_UNEXPECTED** (needs attention)

> On the fix commit the PoC reverts for a reason not listed as the expected mitigation. Could be the fix or an unrelated break; needs review.

Reason: fix: reverted with unlisted reason: TRANSFER_FAILED

## Disclosures

- FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy (forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. Tests that need ffi fail at both commits.

## Inputs

| | |
|---|---|
| Project | SYNTHETIC-mutants-taraxa-bridge |
| Severity (report) | synthetic |
| Audited commit | `f82dd87c7e23358c74f7dc37451ca61110b60942` |
| Replay (fix) commit | `accd1c36e33e09379111b2c5c5c0b43a7b8c27ee` |
| Diff A (this fix's own change) | `8897359bbd`..`accd1c36e3` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64 |
| Declared scope files | src/connectors/ERC20LockingConnectorLogic.sol |
| Declared scope functions | (not declared) |
| PoC | `../taraxa_bridge/pocs/TARA1_UncheckedTransfer.t.sol` (sha256 b46b341dcdc2), test `test_exploit` |
| Expected mitigation reverts | SafeERC20FailedOperation |

## Build

| Commit | Setup | Build |
|---|---|---|
| audited | cached | ok (50 s)  |
| fix | cached | ok (47 s)  |

## PoC replay

| Commit | Result | Reason |
|---|---|---|
| audited | pass |  |
| fix | fail | TRANSFER_FAILED |

## Scoped diff A: this fix's own change

`8897359bbd`..`accd1c36e3`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| src/connectors/ERC20LockingConnectorLogic.sol | source | yes | 1/1 | ERC20LockingConnectorLogic.applyState |

**Flags (for review, exploitability not assessed)**

- none

## Slither delta (audited to fix commit range; heuristic; for review, exploitability not assessed)

Excludes informational and optimization detectors; lib/, test/ and script/ filtered. The target repo's own Slither triage file (slither.db.json), if any, is ignored.

Detector results: 8 at audited, 7 at fix. Introduced: 1. Removed: 2.

**Introduced by the fix range**

- [Low/Medium] calls-loop: ERC20LockingConnectorLogic.applyState(bytes) has external calls inside a loop: require(bool,string)(IERC20(token).transfer(transfers[i].account,transfers[i].amount),TRANSFER_FAILED)

**No longer reported**

- [High/Medium] unchecked-transfer: ERC20LockingConnectorLogic.applyState(bytes) ignores return value by IERC20(token).transfer(transfers[i].account,transfers[i].amount)
- [Low/Medium] calls-loop: ERC20LockingConnectorLogic.applyState(bytes) has external calls inside a loop: IERC20(token).transfer(transfers[i].account,transfers[i].amount)

## Reference (not used by the engine)

Fix status published in the audit report: **SYNTHETIC; expected REVERT_UNEXPECTED**. Shown for dev-set evaluation only.

## Limits

- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.
- Every flag and Slither item is for review, exploitability not assessed. None of them implies a missed issue.
- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.
- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.

Tools: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64. Generated 2026-12-10T21:25:29.
