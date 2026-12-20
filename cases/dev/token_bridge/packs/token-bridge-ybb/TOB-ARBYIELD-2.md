# TOB-ARBYIELD-2: Undefined behavior when the vault has a loss

**Replay status: NOT_MITIGATED** (needs attention)

> The PoC still passes on the fix commit: the demonstrated behaviour is still present.

Reason: fix: PoC still passes

## Disclosures

- FFI: off. The repo's foundry.toml does not enable ffi; `forge config` confirms ffi = false.

## Inputs

| | |
|---|---|
| Project | token-bridge-ybb |
| Severity (report) | Informational |
| Audited commit | `cdbd23820e0d746e1b505cc8a4463d282a5f36d3` |
| Replay (fix) commit | `6813a97a66c54c16a3d1a5692b45569ffae5fa22` |
| Diff A (this fix's own change) | `cdbd23820e`..`6813a97a66` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64 |
| Declared scope files | contracts/tokenbridge/libraries/vault/MasterVault.sol |
| Declared scope functions | _convertToSharesRoundDown, deposit |
| PoC | `pocs/YBB2_DepositAfterLoss.t.sol` (sha256 07dcb4002166), test `test_exploit` |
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
| fix | pass |  |

## Scoped diff A: this fix's own change

`cdbd23820e`..`6813a97a66`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol | source | no | 14/1 | AbsYbbGateway.outboundEscrowTransfer, AbsYbbGateway.supportsInterface |
| contracts/tokenbridge/ethereum/gateway/L1ArbitrumGateway.sol | source | no | 2/7 | L1ArbitrumGateway._outboundTransferCustomRefund, L1ArbitrumGateway.outboundEscrowTransfer |
| contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol | source | no | 10/0 | L1OrbitYbbCustomGateway.supportsInterface |
| contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol | source | no | 12/0 | L1OrbitYbbERC20Gateway._outboundTransferCustomRefund, L1OrbitYbbERC20Gateway.supportsInterface |
| contracts/tokenbridge/ethereum/gateway/L1WethGateway.sol | source | no | 2/0 | L1WethGateway.inboundEscrowTransfer, L1WethGateway.outboundEscrowTransfer |
| contracts/tokenbridge/ethereum/gateway/L1YbbCustomGateway.sol | source | no | 10/0 | L1YbbCustomGateway.supportsInterface |
| contracts/tokenbridge/ethereum/gateway/L1YbbERC20Gateway.sol | source | no | 10/0 | L1YbbERC20Gateway.supportsInterface |
| contracts/tokenbridge/libraries/vault/MasterVault.sol | source | yes | 5/0 | MasterVault._distributePerformanceFee |

**Flags (for review, exploitability not assessed)**

- UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol`: source file changed outside the finding's declared scope
- UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1ArbitrumGateway.sol`: source file changed outside the finding's declared scope
- UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol`: source file changed outside the finding's declared scope
- UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol`: source file changed outside the finding's declared scope
- UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1WethGateway.sol`: source file changed outside the finding's declared scope
- UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1YbbCustomGateway.sol`: source file changed outside the finding's declared scope
- UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1YbbERC20Gateway.sol`: source file changed outside the finding's declared scope
- UNRELATED_FUNCTION: `contracts/tokenbridge/libraries/vault/MasterVault.sol::MasterVault._distributePerformanceFee`: function changed in a scope file but not in the finding's functions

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

Fix status published in the audit report: **risk accepted (unresolved)**. Shown for dev-set evaluation only.

## Limits

- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.
- Every flag and Slither item is for review, exploitability not assessed. None of them implies a missed issue.
- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.
- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.

Tools: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64. Generated 2026-12-10T15:43:37.
