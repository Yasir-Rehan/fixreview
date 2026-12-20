# Fix impact report: SYNTHETIC-mutants-taraxa-bridge

Everything in this report is flagged for review, exploitability not assessed. It describes what changed between the audited commit and each fix commit, beyond the findings. It is evidence for the auditor, not a verdict on any fix.

## Summary

| Check | Result |
|---|---|
| Test-suite diff | **0 newly failing**, 0 newly passing, 371 failing at both, 26 added (**18 of them failing at the fix commit**), 0 removed, 0 renamed or moved; 7 of 7 commit pair(s) compared |
| Diff coverage | 7 changed line(s), 7 executable, 2 covered, **5 uncovered** in 5 range(s) |
| Attack surface | 10 change(s): 0 in a finding's scope, 10 outside finding scope, 0 involving access-control-like modifiers |
| Storage layout | 47 contract(s) compared; 0 with flagged changes (0 change(s)), 0 with appended variables only |
| PoC replay | 1 MITIGATED, 4 NOT_MITIGATED, 2 REVERT_UNEXPECTED |
| Scoped-diff flags | 0 |
| Slither delta | 2 introduced, 12 no longer reported (7 commit pair(s)) |

## Toolchain and overrides

- Toolchain: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64
- FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy (forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. Tests that need ffi fail at both commits.
- Network: the test suite and coverage ran with HTTP(S)_PROXY pointing at a closed local port and RPC environment variables blanked, so fork tests cannot reach any chain; they fail at both commits.
- Fuzz seed fixed to 0x1 for the test suite and coverage (repeatable fuzz and invariant runs).

Effective Foundry settings per commit (`forge config`):

| Commit | solc | EVM | via-IR | optimizer | isolate | ffi |
|---|---|---|---|---|---|---|
| `076de4f01e` | 0.8.24 | berlin | False | True | True | False |
| `3b87b12565` | 0.8.24 | berlin | False | True | True | False |
| `5f836e1d52` | 0.8.24 | berlin | False | True | True | False |
| `7b6a083aba` | 0.8.24 | berlin | False | True | True | False |
| `a171db7f89` | 0.8.24 | berlin | False | True | True | False |
| `accd1c36e3` | 0.8.24 | berlin | False | True | True | False |
| `ea2600c10e` | 0.8.24 | berlin | False | True | True | False |
| `f82dd87c7e` | 0.8.24 | berlin | False | True | True | False |

## Commit pairs

| Pair | Audited | Fix (replay) | Findings |
|---|---|---|---|
| P1 | `f82dd87c7e` | `076de4f01e` | M-TARA1-remove |
| P2 | `f82dd87c7e` | `accd1c36e3` | M-TARA1-swap |
| P3 | `f82dd87c7e` | `3b87b12565` | M-TARA2-remove |
| P4 | `f82dd87c7e` | `a171db7f89` | M-TARA2-weaken |
| P5 | `f82dd87c7e` | `5f836e1d52` | M-TARA4-remove |
| P6 | `f82dd87c7e` | `ea2600c10e` | M-TARA4-weaken |
| P7 | `f82dd87c7e` | `7b6a083aba` | M-TARA4-swap |

## 1. Test-suite diff (flagged for review, exploitability not assessed)

The project's own `forge test` at the audited commit and at the fix commit. NOT_RUN means the test's contract failed in setUp, so the test itself never ran; it counts as failing. TESTS_UNAVAILABLE is never a pass.

### P1: `f82dd87c7e` -> `076de4f01e`

Tests: 54 at audited (53 NOT_RUN), 54 at fix (53 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 0 (0 failing) | 0 | 0 |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

### P2: `f82dd87c7e` -> `accd1c36e3`

Tests: 54 at audited (53 NOT_RUN), 54 at fix (53 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 0 (0 failing) | 0 | 0 |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

### P3: `f82dd87c7e` -> `3b87b12565`

Tests: 54 at audited (53 NOT_RUN), 58 at fix (53 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 4 (3 failing) | 0 | 0 |

| Test | Audited | Fix | Category | Reason at fix |
|---|---|---|---|---|
| `test/Math.t.sol:MathsTest.test_basicMaths` | - | PASS | added |  |
| `test/Math.t.sol:MathsTest.test_failOnOverflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_failOnUnderflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_minMax` | - | FAIL | added | panic: arithmetic underflow or overflow (0x11) |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

### P4: `f82dd87c7e` -> `a171db7f89`

Tests: 54 at audited (53 NOT_RUN), 58 at fix (53 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 4 (3 failing) | 0 | 0 |

| Test | Audited | Fix | Category | Reason at fix |
|---|---|---|---|---|
| `test/Math.t.sol:MathsTest.test_basicMaths` | - | PASS | added |  |
| `test/Math.t.sol:MathsTest.test_failOnOverflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_failOnUnderflow` | - | FAIL | added | call didn't revert at a lower depth than cheatcode call depth |
| `test/Math.t.sol:MathsTest.test_minMax` | - | FAIL | added | panic: arithmetic underflow or overflow (0x11) |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

### P5: `f82dd87c7e` -> `5f836e1d52`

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

### P6: `f82dd87c7e` -> `ea2600c10e`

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

### P7: `f82dd87c7e` -> `7b6a083aba`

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

### P1: fix commit `076de4f01e`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| M-TARA1-remove | `src/connectors/ERC20LockingConnectorLogic.sol` | yes | 1 | 1 | 0 | 26 |

### P2: fix commit `accd1c36e3`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| M-TARA1-swap | `src/connectors/ERC20LockingConnectorLogic.sol` | yes | 1 | 1 | 0 | 26 |

### P3: fix commit `3b87b12565`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| M-TARA2-remove | `src/lib/Maths.sol` | yes | 1 | 1 | 1 | - |

### P4: fix commit `a171db7f89`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| M-TARA2-weaken | `src/lib/Maths.sol` | yes | 1 | 1 | 1 | - |

### P5: fix commit `5f836e1d52`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| M-TARA4-remove | `src/eth/TaraClient.sol` | yes | 1 | 1 | 0 | 140 |

### P6: fix commit `ea2600c10e`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| M-TARA4-weaken | `src/eth/TaraClient.sol` | yes | 1 | 1 | 0 | 140 |

### P7: fix commit `7b6a083aba`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| M-TARA4-swap | `src/eth/TaraClient.sol` | yes | 1 | 1 | 0 | 144 |

## 3. Attack-surface diff (flagged for review, exploitability not assessed)

From Slither printers at both commits: externally callable functions of the most-derived source contracts, their direct modifiers, direct external and low-level calls, delegatecall, selfdestruct and payable. Each change is mapped to the findings whose declared scope (files and functions) covers it; otherwise it is marked outside finding scope. Access-control-like modifiers (only*, auth*, *Owner*, *Role*, *Admin*, ...) are marked AC.

### P1: `f82dd87c7e` -> `076de4f01e`

No change in the compared attack surface.

### P2: `f82dd87c7e` -> `accd1c36e3`

No change in the compared attack surface.

### P3: `f82dd87c7e` -> `3b87b12565`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

### P4: `f82dd87c7e` -> `a171db7f89`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

### P5: `f82dd87c7e` -> `5f836e1d52`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

### P6: `f82dd87c7e` -> `ea2600c10e`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

### P7: `f82dd87c7e` -> `7b6a083aba`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

## 4. Storage-layout diff (flagged for review, exploitability not assessed; relevant mainly for upgradeable contracts)

`forge inspect <contract> storageLayout` at both commits, for deployable source contracts that compile a changed Solidity file. Flags removed variables, inserted-before-existing variables, shifted or reordered slots, type changes and storage-gap changes. Appended variables are listed but not counted as flagged. Upgradeable markers come from the contract's compiled sources.

### P1: `f82dd87c7e` -> `076de4f01e`

Contracts compared: 6.
No storage-layout change in the compared contracts.

### P2: `f82dd87c7e` -> `accd1c36e3`

Contracts compared: 6.
No storage-layout change in the compared contracts.

### P3: `f82dd87c7e` -> `3b87b12565`

Contracts compared: 7.
No storage-layout change in the compared contracts.

### P4: `f82dd87c7e` -> `a171db7f89`

Contracts compared: 7.
No storage-layout change in the compared contracts.

### P5: `f82dd87c7e` -> `5f836e1d52`

Contracts compared: 7.
No storage-layout change in the compared contracts.

### P6: `f82dd87c7e` -> `ea2600c10e`

Contracts compared: 7.
No storage-layout change in the compared contracts.

### P7: `f82dd87c7e` -> `7b6a083aba`

Contracts compared: 7.
No storage-layout change in the compared contracts.

## 5. PoC replay (existing check)

| Finding | Severity | Replay status | Reason |
|---|---|---|---|
| [M-TARA1-remove](M-TARA1-remove.md) | synthetic | NOT_MITIGATED | fix: PoC still passes |
| [M-TARA1-swap](M-TARA1-swap.md) | synthetic | REVERT_UNEXPECTED | fix: reverted with unlisted reason: TRANSFER_FAILED |
| [M-TARA2-remove](M-TARA2-remove.md) | synthetic | NOT_MITIGATED | fix: PoC still passes |
| [M-TARA2-weaken](M-TARA2-weaken.md) | synthetic | NOT_MITIGATED | fix: PoC still passes |
| [M-TARA4-remove](M-TARA4-remove.md) | synthetic | NOT_MITIGATED | fix: PoC still passes |
| [M-TARA4-weaken](M-TARA4-weaken.md) | synthetic | MITIGATED | fix: reverts with expected mitigation error DuplicateSignatures (DuplicateSignatures(0xF80999DCaF1cd7eE68F8b72C4e9451581A92bb56)) |
| [M-TARA4-swap](M-TARA4-swap.md) | synthetic | REVERT_UNEXPECTED | fix: reverted with unlisted reason: DUPLICATE |

## 6. Scoped-diff flags (existing check; flagged for review, exploitability not assessed)

- none

## 7. Slither delta (existing check; heuristic; flagged for review, exploitability not assessed)

| Commit pair | At audited | At fix | Introduced | No longer reported |
|---|---|---|---|---|
| `f82dd87c7e`..`076de4f01e` | 8 | 8 | 0: - | 0: - |
| `f82dd87c7e`..`accd1c36e3` | 8 | 7 | 1: calls-loop | 2: unchecked-transfer; calls-loop |
| `f82dd87c7e`..`3b87b12565` | 8 | 6 | 0: - | 2: unchecked-transfer; calls-loop |
| `f82dd87c7e`..`a171db7f89` | 8 | 6 | 0: - | 2: unchecked-transfer; calls-loop |
| `f82dd87c7e`..`5f836e1d52` | 8 | 7 | 1: boolean-cst | 2: unchecked-transfer; calls-loop |
| `f82dd87c7e`..`ea2600c10e` | 8 | 6 | 0: - | 2: unchecked-transfer; calls-loop |
| `f82dd87c7e`..`7b6a083aba` | 8 | 6 | 0: - | 2: unchecked-transfer; calls-loop |

## Limits

- Every item above is flagged for review, exploitability not assessed. None of it says that a fix is right or wrong, or that anything was missed.
- Test-suite diff: only the project's own tests, with ffi off and no network unless the manifest allows ffi. Tests that need ffi or a fork fail at both commits. Rename detection is limited to identical bodies or same name in another file.
- Diff coverage: line coverage from forge's lcov report; a covered line was executed, not necessarily checked by an assertion. Lines changed again before the replay commit are not counted.
- Attack surface: direct modifiers and direct calls only (not through internal helpers); access control done inside a function body is not seen; library and interface calls are listed as written. Functions overridden in a contract are merged with the version they override.
- Storage layout: compares compiler layouts only. It does not know which contracts are deployed behind a proxy, and namespaced storage is compared only where the compiler reports it.
- PoC replay: MITIGATED means this PoC no longer succeeds; other exploit paths are not tested.

