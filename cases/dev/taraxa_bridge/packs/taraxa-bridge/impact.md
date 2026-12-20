# Fix impact report: taraxa-bridge

Everything in this report is flagged for review, exploitability not assessed. It describes what changed between the audited commit and each fix commit, beyond the findings. It is evidence for the auditor, not a verdict on any fix.

## Summary

| Check | Result |
|---|---|
| Test-suite diff | **0 newly failing**, 0 newly passing, 318 failing at both, 28 added (**18 of them failing at the fix commit**), 0 removed, 0 renamed or moved; 6 of 6 commit pair(s) compared |
| Diff coverage | 41 changed line(s), 21 executable, 2 covered, **19 uncovered** in 7 range(s) |
| Attack surface | 16 change(s): 4 in a finding's scope, 12 outside finding scope, 0 involving access-control-like modifiers |
| Storage layout | 41 contract(s) compared; 0 with flagged changes (0 change(s)), 0 with appended variables only |
| PoC replay | 3 MITIGATED, 1 POC_NEEDS_UPDATE, 2 not evaluated (no PoC) |
| Scoped-diff flags | 3 |
| Slither delta | 2 introduced, 14 no longer reported (6 commit pair(s)) |

## Toolchain and overrides

- Toolchain: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.18, Linux x86_64
- FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy (forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. Tests that need ffi fail at both commits.
- Network: the test suite and coverage ran with HTTP(S)_PROXY pointing at a closed local port and RPC environment variables blanked, so fork tests cannot reach any chain; they fail at both commits.
- Fuzz seed fixed to 0x1 for the test suite and coverage (repeatable fuzz and invariant runs).

Effective Foundry settings per commit (`forge config`):

| Commit | solc | EVM | via-IR | optimizer | isolate | ffi |
|---|---|---|---|---|---|---|
| `43292b0da0` | 0.8.24 | berlin | False | True | True | False |
| `8897359bbd` | 0.8.24 | berlin | False | True | True | False |
| `c905118c95` | 0.8.24 | berlin | False | True | True | False |
| `cc6b08fddf` | 0.8.24 | berlin | False | True | True | False |
| `dd50260783` | 0.8.24 | berlin | False | True | True | False |
| `df9e7f3303` | 0.8.24 | berlin | False | True | True | False |
| `f82dd87c7e` | 0.8.24 | berlin | False | True | True | False |

## Commit pairs

| Pair | Audited | Fix (replay) | Findings |
|---|---|---|---|
| P1 | `f82dd87c7e` | `8897359bbd` | TOB-TARA-1 |
| P2 | `f82dd87c7e` | `c905118c95` | TOB-TARA-2 |
| P3 | `f82dd87c7e` | `dd50260783` | TOB-TARA-4 |
| P4 | `f82dd87c7e` | `43292b0da0` | TOB-TARA-5 |
| P5 | `f82dd87c7e` | `df9e7f3303` | TOB-TARA-6 |
| P6 | `f82dd87c7e` | `cc6b08fddf` | TOB-TARA-7 |

## 1. Test-suite diff (flagged for review, exploitability not assessed)

The project's own `forge test` at the audited commit and at the fix commit. NOT_RUN means the test's contract failed in setUp, so the test itself never ran; it counts as failing. TESTS_UNAVAILABLE is never a pass.

### P1: `f82dd87c7e` -> `8897359bbd`

Tests: 54 at audited (53 NOT_RUN), 54 at fix (53 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 0 (0 failing) | 0 | 0 |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

### P2: `f82dd87c7e` -> `c905118c95`

Tests: 54 at audited (53 NOT_RUN), 58 at fix (53 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 4 (2 failing) | 0 | 0 |

| Test | Audited | Fix | Category | Reason at fix |
|---|---|---|---|---|
| `test/Math.t.sol:MathsTest.test_basicMaths` | - | PASS | added |  |
| `test/Math.t.sol:MathsTest.test_failOnOverflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_failOnUnderflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_minMax` | - | PASS | added |  |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

### P3: `f82dd87c7e` -> `dd50260783`

Tests: 54 at audited (53 NOT_RUN), 60 at fix (55 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 6 (4 failing) | 0 | 0 |

| Test | Audited | Fix | Category | Reason at fix |
|---|---|---|---|---|
| `test/Math.t.sol:MathsTest.test_basicMaths` | - | PASS | added |  |
| `test/Math.t.sol:MathsTest.test_failOnOverflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_failOnUnderflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_minMax` | - | PASS | added |  |
| `test/TaraClient.t.sol:TaraClientTest.test_DuplicateSignatures` | - | NOT_RUN | added | setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands |
| `test/TaraClient.t.sol:TaraClientTest.test_SignaturesNotSorted` | - | NOT_RUN | added | setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

### P4: `f82dd87c7e` -> `43292b0da0`

Tests: 54 at audited (53 NOT_RUN), 60 at fix (55 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 6 (4 failing) | 0 | 0 |

| Test | Audited | Fix | Category | Reason at fix |
|---|---|---|---|---|
| `test/Math.t.sol:MathsTest.test_basicMaths` | - | PASS | added |  |
| `test/Math.t.sol:MathsTest.test_failOnOverflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_failOnUnderflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_minMax` | - | PASS | added |  |
| `test/TaraClient.t.sol:TaraClientTest.test_DuplicateSignatures` | - | NOT_RUN | added | setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands |
| `test/TaraClient.t.sol:TaraClientTest.test_SignaturesNotSorted` | - | NOT_RUN | added | setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

### P5: `f82dd87c7e` -> `df9e7f3303`

Tests: 54 at audited (53 NOT_RUN), 60 at fix (55 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 6 (4 failing) | 0 | 0 |

| Test | Audited | Fix | Category | Reason at fix |
|---|---|---|---|---|
| `test/Math.t.sol:MathsTest.test_basicMaths` | - | PASS | added |  |
| `test/Math.t.sol:MathsTest.test_failOnOverflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_failOnUnderflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_minMax` | - | PASS | added |  |
| `test/TaraClient.t.sol:TaraClientTest.test_DuplicateSignatures` | - | NOT_RUN | added | setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands |
| `test/TaraClient.t.sol:TaraClientTest.test_SignaturesNotSorted` | - | NOT_RUN | added | setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

### P6: `f82dd87c7e` -> `cc6b08fddf`

Tests: 54 at audited (53 NOT_RUN), 60 at fix (55 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 6 (4 failing) | 0 | 0 |

| Test | Audited | Fix | Category | Reason at fix |
|---|---|---|---|---|
| `test/Math.t.sol:MathsTest.test_basicMaths` | - | PASS | added |  |
| `test/Math.t.sol:MathsTest.test_failOnOverflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_failOnUnderflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_minMax` | - | PASS | added |  |
| `test/TaraClient.t.sol:TaraClientTest.test_DuplicateSignatures` | - | NOT_RUN | added | setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands |
| `test/TaraClient.t.sol:TaraClientTest.test_SignaturesNotSorted` | - | NOT_RUN | added | setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

## 2. Changed-but-untested lines (flagged for review, exploitability not assessed)

`forge coverage --report lcov` at the fix commit, intersected with the lines each fix added or changed (scoped diff A). Uncovered = no test executes the line. A line is executable when lcov reports it.

### P1: fix commit `8897359bbd`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| TOB-TARA-1 | `src/connectors/ERC20LockingConnectorLogic.sol` | yes | 1 | 1 | 0 | 26 |

### P2: fix commit `c905118c95`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| TOB-TARA-2 | `src/lib/Maths.sol` | yes | 3 | 2 | 2 | - |

### P3: fix commit `dd50260783`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| TOB-TARA-4 | `src/errors/ClientErrors.sol` | no | 2 | n/a | n/a | n/a (no coverage data for this file (not compiled into any tested contract, or excluded)) |
| TOB-TARA-4 | `src/eth/TaraClient.sol` | yes | 17 | 6 | 0 | 140-146 |

### P4: fix commit `43292b0da0`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| TOB-TARA-5 | (no Solidity source lines changed) | | | | | |

### P5: fix commit `df9e7f3303`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| TOB-TARA-6 | `src/connectors/NativeConnectorLogic.sol` | no | 3 | 1 | 0 | 53 |
| TOB-TARA-6 | `src/lib/BridgeBase.sol` | yes | 2 | 1 | 0 | 188 |

### P6: fix commit `cc6b08fddf`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| TOB-TARA-7 | `src/connectors/NativeConnectorLogic.sol` | yes | 13 | 10 | 0 | 37, 43, 52-62 |

## 3. Attack-surface diff (flagged for review, exploitability not assessed)

From Slither printers at both commits: externally callable functions of the most-derived source contracts, their direct modifiers, direct external and low-level calls, delegatecall, selfdestruct and payable. Each change is mapped to the findings whose declared scope (files and functions) covers it; otherwise it is marked outside finding scope. Access-control-like modifiers (only*, auth*, *Owner*, *Role*, *Admin*, ...) are marked AC.

### P1: `f82dd87c7e` -> `8897359bbd`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | TOB-TARA-1 |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | TOB-TARA-1 |

### P2: `f82dd87c7e` -> `c905118c95`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

### P3: `f82dd87c7e` -> `dd50260783`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

### P4: `f82dd87c7e` -> `43292b0da0`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

### P5: `f82dd87c7e` -> `df9e7f3303`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| signature_changed | `NativeConnectorLogic.lock(uint256)` | lock() -> lock(uint256) | NativeConnector | outside finding scope |
| low_level_call_added | `NativeConnectorLogic.lock(uint256)` | msg.sender.call{value} | NativeConnector | outside finding scope |
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

### P6: `f82dd87c7e` -> `cc6b08fddf`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| signature_changed | `NativeConnectorLogic.lock(uint256)` | lock() -> lock(uint256) | NativeConnector | TOB-TARA-7 |
| low_level_call_added | `NativeConnectorLogic.lock(uint256)` | msg.sender.call{value} | NativeConnector | TOB-TARA-7 |
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

## 4. Storage-layout diff (flagged for review, exploitability not assessed; relevant mainly for upgradeable contracts)

`forge inspect <contract> storageLayout` at both commits, for deployable source contracts that compile a changed Solidity file. Flags removed variables, inserted-before-existing variables, shifted or reordered slots, type changes and storage-gap changes. Appended variables are listed but not counted as flagged. Upgradeable markers come from the contract's compiled sources.

### P1: `f82dd87c7e` -> `8897359bbd`

Contracts compared: 6.
No storage-layout change in the compared contracts.

### P2: `f82dd87c7e` -> `c905118c95`

Contracts compared: 7.
No storage-layout change in the compared contracts.

### P3: `f82dd87c7e` -> `dd50260783`

Contracts compared: 7.
No storage-layout change in the compared contracts.

### P4: `f82dd87c7e` -> `43292b0da0`

Contracts compared: 7.
No storage-layout change in the compared contracts.

### P5: `f82dd87c7e` -> `df9e7f3303`

Contracts compared: 7.
No storage-layout change in the compared contracts.

### P6: `f82dd87c7e` -> `cc6b08fddf`

Contracts compared: 7.
No storage-layout change in the compared contracts.

## 5. PoC replay (existing check)

| Finding | Severity | Replay status | Reason |
|---|---|---|---|
| [TOB-TARA-1](TOB-TARA-1.md) | High | MITIGATED | fix: reverts with expected mitigation error SafeERC20FailedOperation (SafeERC20FailedOperation(0x5615dEB798BB3E4dFa0139dFa1b3D433Cc23b72f)) |
| [TOB-TARA-2](TOB-TARA-2.md) | Informational | MITIGATED | fix: exploit assertion no longer holds (FIXREVIEW_ASSERT: Maths.add(a, int256.min) reverts or returns a wrong value) |
| [TOB-TARA-4](TOB-TARA-4.md) | High | MITIGATED | fix: reverts with expected mitigation error DuplicateSignatures (DuplicateSignatures(0xF80999DCaF1cd7eE68F8b72C4e9451581A92bb56)) |
| [TOB-TARA-5](TOB-TARA-5.md) | Informational | not evaluated (no PoC) | no PoC supplied |
| [TOB-TARA-6](TOB-TARA-6.md) | High | not evaluated (no PoC) | no PoC supplied |
| [TOB-TARA-7](TOB-TARA-7.md) | Informational | POC_NEEDS_UPDATE | fix: compile_error: Error: Compiler run failed: \| Error (6160): Wrong argument count for function call: 0 arguments given but expected 1. |

## 6. Scoped-diff flags (existing check; flagged for review, exploitability not assessed)

- TOB-TARA-4: UNRELATED_FILE: `src/errors/ClientErrors.sol`
- TOB-TARA-4: CONTRACT_LEVEL_CHANGE: `src/eth/TaraClient.sol`
- TOB-TARA-6: UNRELATED_FILE: `src/connectors/NativeConnectorLogic.sol`

## 7. Slither delta (existing check; heuristic; flagged for review, exploitability not assessed)

| Commit pair | At audited | At fix | Introduced | No longer reported |
|---|---|---|---|---|
| `f82dd87c7e`..`8897359bbd` | 8 | 6 | 0: - | 2: unchecked-transfer; calls-loop |
| `f82dd87c7e`..`c905118c95` | 8 | 6 | 0: - | 2: unchecked-transfer; calls-loop |
| `f82dd87c7e`..`dd50260783` | 8 | 6 | 0: - | 2: unchecked-transfer; calls-loop |
| `f82dd87c7e`..`43292b0da0` | 8 | 6 | 0: - | 2: unchecked-transfer; calls-loop |
| `f82dd87c7e`..`df9e7f3303` | 8 | 6 | 1: reentrancy-events | 3: unchecked-transfer; calls-loop; reentrancy-events |
| `f82dd87c7e`..`cc6b08fddf` | 8 | 6 | 1: reentrancy-events | 3: unchecked-transfer; calls-loop; reentrancy-events |

## Limits

- Every item above is flagged for review, exploitability not assessed. None of it says that a fix is right or wrong, or that anything was missed.
- Test-suite diff: only the project's own tests, with ffi off and no network unless the manifest allows ffi. Tests that need ffi or a fork fail at both commits. Rename detection is limited to identical bodies or same name in another file.
- Diff coverage: line coverage from forge's lcov report; a covered line was executed, not necessarily checked by an assertion. Lines changed again before the replay commit are not counted.
- Attack surface: direct modifiers and direct calls only (not through internal helpers); access control done inside a function body is not seen; library and interface calls are listed as written. Functions overridden in a contract are merged with the version they override.
- Storage layout: compares compiler layouts only. It does not know which contracts are deployed behind a proxy, and namespaced storage is compared only where the compiler reports it.
- PoC replay: MITIGATED means this PoC no longer succeeds; other exploit paths are not tested.

