# Fix impact report: token-bridge-ybb

Everything in this report is flagged for review, exploitability not assessed. It describes what changed between the audited commit and each fix commit, beyond the findings. It is evidence for the auditor, not a verdict on any fix.

## Summary

| Check | Result |
|---|---|
| Test-suite diff | **0 newly failing**, 0 newly passing, 11 failing at both, 7 added (**0 of them failing at the fix commit**), 0 removed, 0 renamed or moved; 1 of 1 commit pair(s) compared |
| Diff coverage | 137 changed line(s), 44 executable, 44 covered, **0 uncovered** in 0 range(s) |
| Attack surface | 1 change(s): 0 in a finding's scope, 1 outside finding scope, 0 involving access-control-like modifiers |
| Storage layout | 19 contract(s) compared; 0 with flagged changes (0 change(s)), 0 with appended variables only |
| PoC replay | 3 MITIGATED, 1 NOT_MITIGATED, 1 not evaluated (no PoC) |
| Scoped-diff flags | 17 |
| Slither delta | 0 introduced, 2 no longer reported (1 commit pair(s)) |

## Toolchain and overrides

- Toolchain: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64
- FFI: off. The repo's foundry.toml does not enable ffi; `forge config` confirms ffi = false.
- Network: the test suite and coverage ran with HTTP(S)_PROXY pointing at a closed local port and RPC environment variables blanked, so fork tests cannot reach any chain; they fail at both commits.
- Fuzz seed fixed to 0x1 for the test suite and coverage (repeatable fuzz and invariant runs).

Effective Foundry settings per commit (`forge config`):

| Commit | solc | EVM | via-IR | optimizer | isolate | ffi |
|---|---|---|---|---|---|---|
| `6813a97a66` | auto | osaka | False | True | True | False |
| `cdbd23820e` | auto | osaka | False | True | True | False |

## Commit pairs

| Pair | Audited | Fix (replay) | Findings |
|---|---|---|---|
| P1 | `cdbd23820e` | `6813a97a66` | TOB-ARBYIELD-1, TOB-ARBYIELD-2, TOB-ARBYIELD-3, TOB-ARBYIELD-4, TOB-ARBYIELD-5 |

## 1. Test-suite diff (flagged for review, exploitability not assessed)

The project's own `forge test` at the audited commit and at the fix commit. NOT_RUN means the test's contract failed in setUp, so the test itself never ran; it counts as failing. TESTS_UNAVAILABLE is never a pass.

### P1: `cdbd23820e` -> `6813a97a66`

Tests: 787 at audited (9 NOT_RUN), 794 at fix (9 NOT_RUN). Not counted: 48 / 48 tests that forge lists in abstract base contracts but runs only through their subclasses.
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 11 | 776 | 0 | 7 (0 failing) | 0 | 0 |

| Test | Audited | Fix | Category | Reason at fix |
|---|---|---|---|---|
| `test-foundry/L1OrbitYbbCustomGateway.t.sol:L1OrbitYbbCustomGatewayTest.test_supportsInterface_slippageTolerance` | - | PASS | added |  |
| `test-foundry/L1OrbitYbbERC20Gateway.t.sol:L1OrbitYbbERC20GatewayTest.test_outboundTransferCustomRefundWithSlippageTolerance_revert_NoValue` | - | PASS | added |  |
| `test-foundry/L1OrbitYbbERC20Gateway.t.sol:L1OrbitYbbERC20GatewayTest.test_outboundTransferCustomRefundWithSlippageTolerance_revert_NotAllowedToBridgeFeeToken` | - | PASS | added |  |
| `test-foundry/L1OrbitYbbERC20Gateway.t.sol:L1OrbitYbbERC20GatewayTest.test_supportsInterface_slippageTolerance` | - | PASS | added |  |
| `test-foundry/L1YbbCustomGateway.t.sol:L1YbbCustomGatewayTest.test_supportsInterface_slippageTolerance` | - | PASS | added |  |
| `test-foundry/L1YbbERC20Gateway.t.sol:L1YbbERC20GatewayTest.test_supportsInterface_slippageTolerance` | - | PASS | added |  |
| `test-foundry/libraries/vault/mutation/MasterVaultFees.t.sol:MasterVaultFeesTest.test_distributePerformanceFee_partialWhenSubVaultIlliquid` | - | PASS | added |  |

Failing at both commits, grouped by the reason at the fix commit:

- 9 test(s): listed by forge but no result returned
- 2 test(s): ERC20: transfer amount exceeds balance

## 2. Changed-but-untested lines (flagged for review, exploitability not assessed)

`forge coverage --report lcov` at the fix commit, intersected with the lines each fix added or changed (scoped diff A). Uncovered = no test executes the line. A line is executable when lcov reports it.

### P1: fix commit `6813a97a66`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| TOB-ARBYIELD-1 | `contracts/tokenbridge/ethereum/gateway/L1ArbitrumGateway.sol` | yes | 1 | 1 | 1 | - |
| TOB-ARBYIELD-2 | `contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol` | no | 14 | 3 | 3 | - |
| TOB-ARBYIELD-2 | `contracts/tokenbridge/ethereum/gateway/L1ArbitrumGateway.sol` | no | 2 | 1 | 1 | - |
| TOB-ARBYIELD-2 | `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol` | no | 10 | 3 | 3 | - |
| TOB-ARBYIELD-2 | `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol` | no | 12 | 5 | 5 | - |
| TOB-ARBYIELD-2 | `contracts/tokenbridge/ethereum/gateway/L1WethGateway.sol` | no | 2 | 0 | 0 | - |
| TOB-ARBYIELD-2 | `contracts/tokenbridge/ethereum/gateway/L1YbbCustomGateway.sol` | no | 10 | 3 | 3 | - |
| TOB-ARBYIELD-2 | `contracts/tokenbridge/ethereum/gateway/L1YbbERC20Gateway.sol` | no | 10 | 3 | 3 | - |
| TOB-ARBYIELD-2 | `contracts/tokenbridge/libraries/vault/MasterVault.sol` | yes | 5 | 2 | 2 | - |
| TOB-ARBYIELD-3 | `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol` | yes | 1 | 1 | 1 | - |
| TOB-ARBYIELD-4 | `contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol` | yes | 14 | 3 | 3 | - |
| TOB-ARBYIELD-4 | `contracts/tokenbridge/ethereum/gateway/L1ArbitrumGateway.sol` | no | 2 | 1 | 1 | - |
| TOB-ARBYIELD-4 | `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol` | yes | 10 | 3 | 3 | - (6 changed line(s) were changed again before the replay commit and are not counted) |
| TOB-ARBYIELD-4 | `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol` | yes | 12 | 5 | 5 | - |
| TOB-ARBYIELD-4 | `contracts/tokenbridge/ethereum/gateway/L1WethGateway.sol` | no | 2 | 0 | 0 | - |
| TOB-ARBYIELD-4 | `contracts/tokenbridge/ethereum/gateway/L1YbbCustomGateway.sol` | yes | 10 | 3 | 3 | - |
| TOB-ARBYIELD-4 | `contracts/tokenbridge/ethereum/gateway/L1YbbERC20Gateway.sol` | yes | 10 | 3 | 3 | - |
| TOB-ARBYIELD-4 | `contracts/tokenbridge/libraries/vault/MasterVault.sol` | no | 5 | 2 | 2 | - |
| TOB-ARBYIELD-5 | `contracts/tokenbridge/libraries/vault/MasterVault.sol` | yes | 5 | 2 | 2 | - |

## 3. Attack-surface diff (flagged for review, exploitability not assessed)

From Slither printers at both commits: externally callable functions of the most-derived source contracts, their direct modifiers, direct external and low-level calls, delegatecall, selfdestruct and payable. Each change is mapped to the findings whose declared scope (files and functions) covers it; otherwise it is marked outside finding scope. Access-control-like modifiers (only*, auth*, *Owner*, *Role*, *Admin*, ...) are marked AC.

### P1: `cdbd23820e` -> `6813a97a66`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `MasterVault._distributePerformanceFee()` | subVault.maxWithdraw | MasterVault | outside finding scope |
- Parser note: duplicate contract name IERC20Bridge (contracts/tokenbridge/libraries/IERC20Bridge.sol); the first one is used
- Parser note: duplicate contract name IERC20Inbox (contracts/tokenbridge/ethereum/L1TokenBridgeRetryableSender.sol); the first one is used

## 4. Storage-layout diff (flagged for review, exploitability not assessed; relevant mainly for upgradeable contracts)

`forge inspect <contract> storageLayout` at both commits, for deployable source contracts that compile a changed Solidity file. Flags removed variables, inserted-before-existing variables, shifted or reordered slots, type changes and storage-gap changes. Appended variables are listed but not counted as flagged. Upgradeable markers come from the contract's compiled sources.

### P1: `cdbd23820e` -> `6813a97a66`

Contracts compared: 19.
No storage-layout change in the compared contracts.

## 5. PoC replay (existing check)

| Finding | Severity | Replay status | Reason |
|---|---|---|---|
| [TOB-ARBYIELD-1](TOB-ARBYIELD-1.md) | Informational | not evaluated (no PoC) | no PoC supplied |
| [TOB-ARBYIELD-2](TOB-ARBYIELD-2.md) | Informational | NOT_MITIGATED | fix: PoC still passes |
| [TOB-ARBYIELD-3](TOB-ARBYIELD-3.md) | High | MITIGATED | fix: reverts with expected mitigation error NO_VALUE (NO_VALUE) |
| [TOB-ARBYIELD-4](TOB-ARBYIELD-4.md) | Informational | MITIGATED | fix: exploit assertion no longer holds (Error: FIXREVIEW_ASSERT: supportsInterface does not advertise the slippage-tolerance entrypoint | Error: Assertion Faile... |
| [TOB-ARBYIELD-5](TOB-ARBYIELD-5.md) | Informational | MITIGATED | fix: exploit assertion no longer holds (Error: FIXREVIEW_ASSERT: fee distribution reverts entirely when the subvault is temporarily illiquid | Error: Assertion ... |

## 6. Scoped-diff flags (existing check; flagged for review, exploitability not assessed)

- TOB-ARBYIELD-2: UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol`
- TOB-ARBYIELD-2: UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1ArbitrumGateway.sol`
- TOB-ARBYIELD-2: UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol`
- TOB-ARBYIELD-2: UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol`
- TOB-ARBYIELD-2: UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1WethGateway.sol`
- TOB-ARBYIELD-2: UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1YbbCustomGateway.sol`
- TOB-ARBYIELD-2: UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1YbbERC20Gateway.sol`
- TOB-ARBYIELD-2: UNRELATED_FUNCTION: `contracts/tokenbridge/libraries/vault/MasterVault.sol::MasterVault._distributePerformanceFee`
- TOB-ARBYIELD-4: UNRELATED_FUNCTION: `contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol::AbsYbbGateway.outboundEscrowTransfer`
- TOB-ARBYIELD-4: CONTRACT_LEVEL_CHANGE: `contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol`
- TOB-ARBYIELD-4: UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1ArbitrumGateway.sol`
- TOB-ARBYIELD-4: UNRELATED_FUNCTION: `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol::L1OrbitYbbCustomGateway._outboundTransferCustomRefund`
- TOB-ARBYIELD-4: CONTRACT_LEVEL_CHANGE: `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbCustomGateway.sol`
- TOB-ARBYIELD-4: UNRELATED_FUNCTION: `contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol::L1OrbitYbbERC20Gateway._outboundTransferCustomRefund`
- TOB-ARBYIELD-4: UNRELATED_FILE: `contracts/tokenbridge/ethereum/gateway/L1WethGateway.sol`
- TOB-ARBYIELD-4: UNRELATED_FILE: `contracts/tokenbridge/libraries/vault/MasterVault.sol`
- TOB-ARBYIELD-5: UNRELATED_FUNCTION: `contracts/tokenbridge/libraries/vault/MasterVault.sol::MasterVault._distributePerformanceFee`

## 7. Slither delta (existing check; heuristic; flagged for review, exploitability not assessed)

| Commit pair | At audited | At fix | Introduced | No longer reported |
|---|---|---|---|---|
| `cdbd23820e`..`6813a97a66` | 12 | 10 | 0: - | 2: arbitrary-send-erc20; arbitrary-send-eth |

## Limits

- Every item above is flagged for review, exploitability not assessed. None of it says that a fix is right or wrong, or that anything was missed.
- Test-suite diff: only the project's own tests, with ffi off and no network unless the manifest allows ffi. Tests that need ffi or a fork fail at both commits. Rename detection is limited to identical bodies or same name in another file.
- Diff coverage: line coverage from forge's lcov report; a covered line was executed, not necessarily checked by an assertion. Lines changed again before the replay commit are not counted.
- Attack surface: direct modifiers and direct calls only (not through internal helpers); access control done inside a function body is not seen; library and interface calls are listed as written. Functions overridden in a contract are merged with the version they override.
- Storage layout: compares compiler layouts only. It does not know which contracts are deployed behind a proxy, and namespaced storage is compared only where the compiler reports it.
- PoC replay: MITIGATED means this PoC no longer succeeds; other exploit paths are not tested.

