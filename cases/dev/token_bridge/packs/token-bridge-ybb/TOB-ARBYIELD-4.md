# TOB-ARBYIELD-4: Incomplete supportsInterface function

**Replay status: MITIGATED** (pass)

> The PoC demonstrated the issue on the audited commit, and on the fix commit the exploit assertion fails or the call reverts with a listed mitigation error.

Reason: fix: exploit assertion no longer holds (Error: FIXREVIEW_ASSERT: supportsInterface does not advertise the slippage-tolerance entrypoint | Error: Assertion Failed)

## Disclosures

- FFI: off. The repo's foundry.toml does not enable ffi; `forge config` confirms ffi = false.

## Inputs

| | |
|---|---|
| Project | token-bridge-ybb |
| Severity (report) | Informational |
| Audited commit | `cdbd23820e0d746e1b505cc8a4463d282a5f36d3` |
| Replay (fix) commit | `6813a97a66c54c16a3d1a5692b45569ffae5fa22` |
| Diff A (this fix's own change) | `cdbd23820e`..`a1c4aacf6f` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64 |
| Declared scope files | contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol, contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol, contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol, contracts/tokenbridge/ethereum/gateway/L1YbbCustomGateway.sol, contracts/tokenbridge/ethereum/gateway/L1YbbERC20Gateway.sol |
| Declared scope functions | supportsInterface |
| PoC | `pocs/YBB4_SupportsInterface.t.sol` (sha256 b4664f24c7c2), test `test_exploit` |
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
| fix | fail | Error: FIXREVIEW_ASSERT: supportsInterface does not advertise the slippage-tolerance entrypoint; Error: Assertion Failed |

## Scoped diff A: this fix's own change

`cdbd23820e`..`a1c4aacf6f`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol | source | yes | 14/1 | AbsYbbGateway.outboundEscrowTransfer, AbsYbbGateway.supportsInterface |
| contracts/tokenbridge/ethereum/gateway/L1ArbitrumGateway.sol | source | no | 2/7 | L1ArbitrumGateway._outboundTransferCustomRefund, L1ArbitrumGateway.outboundEscrowTransfer |
| contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol | source | yes | 16/0 | L1OrbitYbbCustomGateway._outboundTransferCustomRefund, L1OrbitYbbCustomGateway.supportsInterface |
| contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol | source | yes | 12/0 | L1OrbitYbbERC20Gateway._outboundTransferCustomRefund, L1OrbitYbbERC20Gateway.supportsInterface |
| contracts/tokenbridge/ethereum/gateway/L1WethGateway.sol | source | no | 2/0 | L1WethGateway.inboundEscrowTransfer, L1WethGateway.outboundEscrowTransfer |
| contracts/tokenbridge/ethereum/gateway/L1YbbCustomGateway.sol | source | yes | 10/0 | L1YbbCustomGateway.supportsInterface |
| contracts/tokenbridge/ethereum/gateway/L1YbbERC20Gateway.sol | source | yes | 10/0 | L1YbbERC20Gateway.supportsInterface |
| contracts/tokenbridge/libraries/vault/MasterVault.sol | source | no | 5/0 | MasterVault._distributePerformanceFee |

**Flags (for review, exploitability not assessed)**

- UNRELATED_FUNCTION: `contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol::AbsYbbGateway.outboundEscrowTransfer`: function changed in a scope file but not in the finding's functions
- CONTRACT_LEVEL_CHANGE: `contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol`: change outside any function body (state variables, events, errors, imports, inheritance)
- UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1ArbitrumGateway.sol`: source file changed outside the finding's declared scope
- UNRELATED_FUNCTION: `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol::L1OrbitYbbCustomGateway._outboundTransferCustomRefund`: function changed in a scope file but not in the finding's functions
- CONTRACT_LEVEL_CHANGE: `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol`: change outside any function body (state variables, events, errors, imports, inheritance)
- UNRELATED_FUNCTION: `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol::L1OrbitYbbERC20Gateway._outboundTransferCustomRefund`: function changed in a scope file but not in the finding's functions
- UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1WethGateway.sol`: source file changed outside the finding's declared scope
- UNRELATED_FILE: `contracts/tokenbridge/libraries/vault/MasterVault.sol`: source file changed outside the finding's declared scope

Test files changed: 5 (`test-foundry/L1OrbitYbbCustomGateway.t.sol`, `test-foundry/L1OrbitYbbERC20Gateway.t.sol`, `test-foundry/L1YbbCustomGateway.t.sol`, `test-foundry/L1YbbERC20Gateway.t.sol`, `test-foundry/libraries/vault/mutation/MasterVaultFees.t.sol`)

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
