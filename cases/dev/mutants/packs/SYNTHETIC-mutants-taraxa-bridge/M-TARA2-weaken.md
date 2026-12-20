# M-TARA2-weaken: SYNTHETIC weaken mutant of the TOB-TARA-2 fix

**Replay status: NOT_MITIGATED** (needs attention)

> The PoC still passes on the fix commit: the demonstrated behaviour is still present.

Reason: fix: PoC still passes

## Disclosures

- FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy (forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. Tests that need ffi fail at both commits.

## Inputs

| | |
|---|---|
| Project | SYNTHETIC-mutants-taraxa-bridge |
| Severity (report) | synthetic |
| Audited commit | `f82dd87c7e23358c74f7dc37451ca61110b60942` |
| Replay (fix) commit | `a171db7f895ae0bd8f1eb1484b2f357f0b98b6e6` |
| Diff A (this fix's own change) | `c905118c95`..`a171db7f89` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64 |
| Declared scope files | src/lib/Maths.sol |
| Declared scope functions | (not declared) |
| PoC | `../taraxa_bridge/pocs/TARA2_MathsAddMin.t.sol` (sha256 4e6d4f637327), test `test_exploit` |
| Expected mitigation reverts | (none) |

## Build

| Commit | Setup | Build |
|---|---|---|
| audited | cached | ok (50 s)  |
| fix | cached | ok (37 s)  |

## PoC replay

| Commit | Result | Reason |
|---|---|---|
| audited | pass |  |
| fix | pass |  |

## Scoped diff A: this fix's own change

`c905118c95`..`a171db7f89`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| src/lib/Maths.sol | source | yes | 1/1 | Maths.add |

**Flags (for review, exploitability not assessed)**

- none

## Slither delta (audited to fix commit range; heuristic; for review, exploitability not assessed)

Excludes informational and optimization detectors; lib/, test/ and script/ filtered. The target repo's own Slither triage file (slither.db.json), if any, is ignored.

Detector results: 8 at audited, 6 at fix. Introduced: 0. Removed: 2.

**No longer reported**

- [High/Medium] unchecked-transfer: ERC20LockingConnectorLogic.applyState(bytes) ignores return value by IERC20(token).transfer(transfers[i].account,transfers[i].amount)
- [Low/Medium] calls-loop: ERC20LockingConnectorLogic.applyState(bytes) has external calls inside a loop: IERC20(token).transfer(transfers[i].account,transfers[i].amount)

## Reference (not used by the engine)

Fix status published in the audit report: **SYNTHETIC; expected NOT_MITIGATED**. Shown for dev-set evaluation only.

## Limits

- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.
- Every flag and Slither item is for review, exploitability not assessed. None of them implies a missed issue.
- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.
- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.

Tools: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64. Generated 2026-12-10T21:25:29.
