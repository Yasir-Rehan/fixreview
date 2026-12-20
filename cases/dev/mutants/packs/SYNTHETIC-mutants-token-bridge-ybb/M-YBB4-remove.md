# M-YBB4-remove: SYNTHETIC remove mutant of the TOB-ARBYIELD-4 fix

**Replay status: NOT_MITIGATED** (needs attention)

> The PoC still passes on the fix commit: the demonstrated behaviour is still present.

Reason: fix: PoC still passes

## Inputs

| | |
|---|---|
| Project | SYNTHETIC-mutants-token-bridge-ybb |
| Severity (report) | synthetic |
| Audited commit | `cdbd23820e0d746e1b505cc8a4463d282a5f36d3` |
| Replay (fix) commit | `cc6b894ffd78c6690b10fcd7dbc4c47bd6a89581` |
| Diff A (this fix's own change) | `6813a97a66`..`cc6b894ffd` |
| Build overrides (disclosed) | none |
| Toolchain | fixreview 0.1.0, forge 1.10.1, slither 0.11.3 |
| Declared scope files | contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol |
| Declared scope functions | (not declared) |
| PoC | `../token_bridge/pocs/YBB4_SupportsInterface.t.sol` (sha256 b4664f24c7c2), test `test_exploit` |
| Expected mitigation reverts | (none) |

## Build

| Commit | Setup | Build |
|---|---|---|
| audited | cached | ok (36 s)  |
| fix | nested sub-submodule clone failed (top-level pins verified) | ok (36 s)  |

## PoC replay

| Commit | Result | Reason |
|---|---|---|
| audited | pass |  |
| fix | pass |  |

## Scoped diff A: this fix's own change

`6813a97a66`..`cc6b894ffd`: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).

| File | Kind | In scope | +/- | Functions changed |
|---|---|---|---|---|
| contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol | source | yes | 1/2 | AbsYbbGateway.supportsInterface |

**Flags (for review, exploitability not assessed)**

- none

## Slither delta (audited to fix commit range; heuristic; for review, exploitability not assessed)

Excludes informational and optimization detectors; lib/, test/ and script/ filtered.

Detector results: 26 at audited, 28 at fix. Introduced: 2. Removed: 0.

**Introduced by the fix range**

- [High/High] arbitrary-send-erc20: AbsYbbGateway.outboundEscrowTransfer(address,address,uint256) uses arbitrary from in transferFrom: IERC20(_l1Token).safeTransferFrom(_from,address(this),_amount)
- [High/High] arbitrary-send-erc20: L1WethGateway.outboundEscrowTransfer(address,address,uint256) uses arbitrary from in transferFrom: IERC20(_l1Token).safeTransferFrom(_from,address(this),_amount)

## Reference (not used by the engine)

Fix status published in the audit report: **SYNTHETIC; expected NOT_MITIGATED**. Shown for dev-set evaluation only.

## Limits

- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.
- Every flag and Slither item is for review, exploitability not assessed. None of them implies a missed issue.
- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.
- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.

Tools: fixreview 0.1.0, forge 1.10.1, slither 0.11.3. Generated 2026-12-10T15:57:35.
