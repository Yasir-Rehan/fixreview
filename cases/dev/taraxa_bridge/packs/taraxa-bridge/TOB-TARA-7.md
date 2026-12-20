# TOB-TARA-7: Confusing application of settlementFee to locking native assets

**Replay status: POC_NEEDS_UPDATE** (needs attention)

> The PoC demonstrated the issue on the audited commit but does not compile or set up on the fix commit (interfaces changed). Adapt the PoC; no conclusion about the fix.

Reason: fix: compile_error: Error: Compiler run failed: | Error (6160): Wrong argument count for function call: 0 arguments given but expected 1.

## Disclosures

- FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy (forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. Tests that need ffi fail at both commits.

## Inputs

| | |
|---|---|
| Project | taraxa-bridge |
| Severity (report) | Informational |
| Audited commit | `f82dd87c7e23358c74f7dc37451ca61110b60942` |
| Replay (fix) commit | `cc6b08fddfeebe9395bee3c27470dff140f845ee` |
| Diff A (this fix's own change) | `7580b01426`..`cc6b08fddf` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64 |
| Declared scope files | src/connectors/NativeConnectorLogic.sol |
| Declared scope functions | lock |
| PoC | `pocs/TARA7_NativeLockAmount.t.sol` (sha256 9f9f46be7bb5), test `test_exploit` |
| Expected mitigation reverts | (none) |

## Build

| Commit | Setup | Build |
|---|---|---|
| audited | cached | ok (29 s)  |
| fix | cached | ok (31 s)  |

## PoC replay

| Commit | Result | Reason |
|---|---|---|
| audited | pass |  |
| fix | compile_error | Error: Compiler run failed: / Error (6160): Wrong argument count for function call: 0 arguments given but expected 1. |

## Scoped diff A: this fix's own change

`7580b01426`..`cc6b08fddf`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| src/connectors/NativeConnectorLogic.sol | source | yes | 13/4 | NativeConnectorLogic.lock |

**Flags (for review, exploitability not assessed)**

- none

Test files changed: 5 (`test/ConnectorAccess.t.sol`, `test/CustomTokenTransfers.t.sol`, `test/Fees.t.sol`, `test/OneSidedTokenRegistration.t.sol`, `test/StateTransfers.t.sol`)

## Slither delta (audited to fix commit range; heuristic; for review, exploitability not assessed)

Excludes informational and optimization detectors; lib/, test/ and script/ filtered. The target repo's own Slither triage file (slither.db.json), if any, is ignored.

Detector results: 8 at audited, 6 at fix. Introduced: 1. Removed: 3.

**Introduced by the fix range**

- [Low/Medium] reentrancy-events: Reentrancy in NativeConnectorLogic.lock(uint256):
	External calls:
	- (success,None) = msg.sender.call{value: lockingValue - amount}()
	- state.addAmount(msg.sender,amount)
	External calls sending eth:
	- (success,None) 

**No longer reported**

- [High/Medium] unchecked-transfer: ERC20LockingConnectorLogic.applyState(bytes) ignores return value by IERC20(token).transfer(transfers[i].account,transfers[i].amount)
- [Low/Medium] calls-loop: ERC20LockingConnectorLogic.applyState(bytes) has external calls inside a loop: IERC20(token).transfer(transfers[i].account,transfers[i].amount)
- [Low/Medium] reentrancy-events: Reentrancy in NativeConnectorLogic.lock():
	External calls:
	- state.addAmount(msg.sender,lockingValue)
	Event emitted after the call(s):
	- Locked(msg.sender,lockingValue)

## Reference (not used by the engine)

Fix status published in the audit report: **resolved**. Shown for dev-set evaluation only.

## Limits

- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.
- Every flag and Slither item is for review, exploitability not assessed. None of them implies a missed issue.
- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.
- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.

Tools: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64. Generated 2026-12-10T15:33:32.
