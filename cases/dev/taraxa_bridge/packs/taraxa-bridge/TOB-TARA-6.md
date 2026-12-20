# TOB-TARA-6: Reentrancy in applyState can lead to breaking the contract and stealing hook-enabled tokens

**Replay status: not evaluated (no PoC supplied)**

> No PoC was supplied for this finding, so only the build, diff and Slither evidence below applies.

Reason: no PoC supplied

## Disclosures

- FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy (forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. Tests that need ffi fail at both commits.

## Inputs

| | |
|---|---|
| Project | taraxa-bridge |
| Severity (report) | High |
| Audited commit | `f82dd87c7e23358c74f7dc37451ca61110b60942` |
| Replay (fix) commit | `df9e7f3303f59b0fb62938980754db890830283d` |
| Diff A (this fix's own change) | `cc6b08fddf`..`df9e7f3303` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64 |
| Declared scope files | src/lib/BridgeBase.sol |
| Declared scope functions | applyState |

## Build

| Commit | Setup | Build |
|---|---|---|
| audited | cached | ok (29 s)  |
| fix | cached | ok (29 s)  |

## Scoped diff A: this fix's own change

`cc6b08fddf`..`df9e7f3303`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| src/connectors/NativeConnectorLogic.sol | source | no | 3/1 | NativeConnectorLogic.lock |
| src/lib/BridgeBase.sol | source | yes | 2/1 | BridgeBase.applyState |

**Flags (for review, exploitability not assessed)**

- UNRELATED_FILE: `src/connectors/NativeConnectorLogic.sol`: source file changed outside the finding's declared scope

## Slither delta (audited to fix commit range; heuristic; for review, exploitability not assessed)

Excludes informational and optimization detectors; lib/, test/ and script/ filtered. The target repo's own Slither triage file (slither.db.json), if any, is ignored.

Detector results: 8 at audited, 6 at fix. Introduced: 1. Removed: 3.

**Introduced by the fix range**

- [Low/Medium] reentrancy-events: Reentrancy in NativeConnectorLogic.lock(uint256):
	External calls:
	- state.addAmount(msg.sender,amount)
	- (success,None) = msg.sender.call{value: lockingValue - amount}()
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
