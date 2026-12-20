# TOB-ARBYIELD-5: Profit distribution can fail unexpectedly

**Replay status: MITIGATED** (pass)

> The PoC demonstrated the issue on the audited commit, and on the fix commit the exploit assertion fails or the call reverts with a listed mitigation error.

Reason: fix: exploit assertion no longer holds (Error: FIXREVIEW_ASSERT: fee distribution reverts entirely when the subvault is temporarily illiquid | Error: Assertion Failed)

## Disclosures

- FFI: off. The repo's foundry.toml does not enable ffi; `forge config` confirms ffi = false.

## Inputs

| | |
|---|---|
| Project | token-bridge-ybb |
| Severity (report) | Informational |
| Audited commit | `cdbd23820e0d746e1b505cc8a4463d282a5f36d3` |
| Replay (fix) commit | `6813a97a66c54c16a3d1a5692b45569ffae5fa22` |
| Diff A (this fix's own change) | `9f1bb174bb`..`1d2b7453c2` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64 |
| Declared scope files | contracts/tokenbridge/libraries/vault/MasterVault.sol |
| Declared scope functions | distributePerformanceFee |
| PoC | `pocs/YBB5_IlliquidFeeDistribution.t.sol` (sha256 7df551024654), test `test_exploit` |
| Expected mitigation reverts | (none) |

## Build

| Commit | Setup | Build |
|---|---|---|
| audited | ok | ok (53 s)  |
| fix | ok | ok (50 s)  |

## PoC replay

| Commit | Result | Reason |
|---|---|---|
| audited | pass |  |
| fix | fail | Error: FIXREVIEW_ASSERT: fee distribution reverts entirely when the subvault is temporarily illiquid; Error: Assertion Failed |

## Scoped diff A: this fix's own change

`9f1bb174bb`..`1d2b7453c2`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| contracts/tokenbridge/libraries/vault/MasterVault.sol | source | yes | 5/0 | MasterVault._distributePerformanceFee |

**Flags (for review, exploitability not assessed)**

- UNRELATED_FUNCTION: `contracts/tokenbridge/libraries/vault/MasterVault.sol::MasterVault._distributePerformanceFee`: function changed in a scope file but not in the finding's functions

Test files changed: 1 (`test-foundry/libraries/vault/mutation/MasterVaultFees.t.sol`)

## Slither delta (audited to fix commit range; heuristic; for review, exploitability not assessed)

Excludes informational and optimization detectors; lib/, test/ and script/ filtered. The target repo's own Slither triage file (slither.db.json), if any, is ignored.

Detector results: 12 at audited, 10 at fix. Introduced: 0. Removed: 2.

**No longer reported**

- [High/High] arbitrary-send-erc20: L1ArbitrumGateway.outboundEscrowTransfer(address,address,uint256) uses arbitrary from in transferFrom: IERC20(_l1Token).safeTransferFrom(_from,address(this),_amount)
- [High/Medium] arbitrary-send-eth: L1WethGateway.inboundEscrowTransfer(address,address,uint256) sends eth to arbitrary user
	Dangerous calls:
	- IWETH9(_l1Token).deposit{value: _amount}()

## Reference (not used by the engine)

Fix status published in the audit report: **resolved**. Shown for dev-set evaluation only.

## Limits

- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.
- Every flag and Slither item is for review, exploitability not assessed. None of them implies a missed issue.
- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.
- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.

Tools: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64. Generated 2026-12-10T15:43:37.
