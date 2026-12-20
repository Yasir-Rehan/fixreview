# M-TARA1-remove: SYNTHETIC remove mutant of the TOB-TARA-1 fix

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
| Replay (fix) commit | `076de4f01e523a503b72fd033037bee30758cb8a` |
| Diff A (this fix's own change) | `8897359bbd`..`076de4f01e` |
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
| fix | cached | ok (46 s)  |

## PoC replay

| Commit | Result | Reason |
|---|---|---|
| audited | pass |  |
| fix | pass |  |

## Scoped diff A: this fix's own change

`8897359bbd`..`076de4f01e`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| src/connectors/ERC20LockingConnectorLogic.sol | source | yes | 1/1 | ERC20LockingConnectorLogic.applyState |

**Flags (for review, exploitability not assessed)**

- none

## Slither delta (audited to fix commit range; heuristic; for review, exploitability not assessed)

Excludes informational and optimization detectors; lib/, test/ and script/ filtered. The target repo's own Slither triage file (slither.db.json), if any, is ignored.

Detector results: 8 at audited, 8 at fix. Introduced: 0. Removed: 0.

## Reference (not used by the engine)

Fix status published in the audit report: **SYNTHETIC; expected NOT_MITIGATED**. Shown for dev-set evaluation only.

## Limits

- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.
- Every flag and Slither item is for review, exploitability not assessed. None of them implies a missed issue.
- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.
- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.

Tools: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64. Generated 2026-12-10T21:25:29.
