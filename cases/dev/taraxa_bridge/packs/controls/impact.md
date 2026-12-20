# Fix impact report: taraxa-bridge

Everything in this report is flagged for review, exploitability not assessed. It describes what changed between the audited commit and each fix commit, beyond the findings. It is evidence for the auditor, not a verdict on any fix.

## Summary

| Check | Result |
|---|---|
| Test-suite diff | **0 newly failing**, 0 newly passing, 159 failing at both, 4 added (**2 of them failing at the fix commit**), 0 removed, 0 renamed or moved; 3 of 3 commit pair(s) compared |
| Diff coverage | 8 changed line(s), 6 executable, 4 covered, **2 uncovered** in 2 range(s) |
| Attack surface | 4 change(s): 2 in a finding's scope, 2 outside finding scope, 0 involving access-control-like modifiers |
| Storage layout | 19 contract(s) compared; 0 with flagged changes (0 change(s)), 0 with appended variables only |
| PoC replay | 2 NOT_MITIGATED, 1 POC_INVALID, 1 REVERT_UNEXPECTED |
| Scoped-diff flags | 2 |
| Slither delta | 0 introduced, 4 no longer reported (3 commit pair(s)) |

## Toolchain and overrides

- Toolchain: fixreview 0.2.0, forge 1.10.1, slither 0.11.3, Python 3.13.5, Windows AMD64
- FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy (forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. Tests that need ffi fail at both commits.
- Network: the test suite and coverage ran with HTTP(S)_PROXY pointing at a closed local port and RPC environment variables blanked, so fork tests cannot reach any chain; they fail at both commits.
- Fuzz seed fixed to 0x1 for the test suite and coverage (repeatable fuzz and invariant runs).

Effective Foundry settings per commit (`forge config`):

| Commit | solc | EVM | via-IR | optimizer | isolate | ffi |
|---|---|---|---|---|---|---|
| `8897359bbd` | 0.8.24 | berlin | False | True | True | False |
| `987c122894` | 0.8.24 | berlin | False | True | True | False |
| `c905118c95` | 0.8.24 | berlin | False | True | True | False |
| `f82dd87c7e` | 0.8.24 | berlin | False | True | True | False |

## Commit pairs

| Pair | Audited | Fix (replay) | Findings |
|---|---|---|---|
| P1 | `f82dd87c7e` | `987c122894` | CTRL-1-prefix |
| P2 | `f82dd87c7e` | `c905118c95` | CTRL-4-prefix, CTRL-2-invalid |
| P3 | `f82dd87c7e` | `8897359bbd` | CTRL-1-unlisted |

## 1. Test-suite diff (flagged for review, exploitability not assessed)

The project's own `forge test` at the audited commit and at the fix commit. NOT_RUN means the test's contract failed in setUp, so the test itself never ran; it counts as failing. TESTS_UNAVAILABLE is never a pass.

### P1: `f82dd87c7e` -> `987c122894`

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

### P3: `f82dd87c7e` -> `8897359bbd`

Tests: 54 at audited (53 NOT_RUN), 54 at fix (53 NOT_RUN).
An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.

| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |
|---|---|---|---|---|---|---|---|
| **0** | 0 | 53 | 1 | 0 | 0 (0 failing) | 0 | 0 |

Failing at both commits, grouped by the reason at the fix commit:

- 53 test(s): setUp failed: vm.tryFfi: FFI is disabled; add the `--ffi` flag to allow tests to call external commands

## 2. Changed-but-untested lines (flagged for review, exploitability not assessed)

`forge coverage --report lcov` at the fix commit, intersected with the lines each fix added or changed (scoped diff A). Uncovered = no test executes the line. A line is executable when lcov reports it.

### P1: fix commit `987c122894`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| CTRL-1-prefix | `src/tara/EthClient.sol` | no | 1 | 1 | 0 | 42 |

### P2: fix commit `c905118c95`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| CTRL-4-prefix | `src/lib/Maths.sol` | no | 3 | 2 | 2 | - |
| CTRL-2-invalid | `src/lib/Maths.sol` | yes | 3 | 2 | 2 | - |

### P3: fix commit `8897359bbd`

Some tests failed during the coverage run, so lines they would reach may show as uncovered.

| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |
|---|---|---|---|---|---|---|
| CTRL-1-unlisted | `src/connectors/ERC20LockingConnectorLogic.sol` | yes | 1 | 1 | 0 | 26 |

## 3. Attack-surface diff (flagged for review, exploitability not assessed)

From Slither printers at both commits: externally callable functions of the most-derived source contracts, their direct modifiers, direct external and low-level calls, delegatecall, selfdestruct and payable. Each change is mapped to the findings whose declared scope (files and functions) covers it; otherwise it is marked outside finding scope. Access-control-like modifiers (only*, auth*, *Owner*, *Role*, *Admin*, ...) are marked AC.

### P1: `f82dd87c7e` -> `987c122894`

No change in the compared attack surface.

### P2: `f82dd87c7e` -> `c905118c95`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | outside finding scope |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | outside finding scope |

### P3: `f82dd87c7e` -> `8897359bbd`

| Change | Function | Detail | Contracts | Mapped to |
|---|---|---|---|---|
| external_call_added | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).safeTransfer | ERC20LockingConnector | CTRL-1-unlisted |
| external_call_removed | `ERC20LockingConnectorLogic.applyState(bytes)` | IERC20(token).transfer | ERC20LockingConnector | CTRL-1-unlisted |

## 4. Storage-layout diff (flagged for review, exploitability not assessed; relevant mainly for upgradeable contracts)

`forge inspect <contract> storageLayout` at both commits, for deployable source contracts that compile a changed Solidity file. Flags removed variables, inserted-before-existing variables, shifted or reordered slots, type changes and storage-gap changes. Appended variables are listed but not counted as flagged. Upgradeable markers come from the contract's compiled sources.

### P1: `f82dd87c7e` -> `987c122894`

Contracts compared: 6.
No storage-layout change in the compared contracts.

### P2: `f82dd87c7e` -> `c905118c95`

Contracts compared: 7.
No storage-layout change in the compared contracts.

### P3: `f82dd87c7e` -> `8897359bbd`

Contracts compared: 6.
No storage-layout change in the compared contracts.

## 5. PoC replay (existing check)

| Finding | Severity | Replay status | Reason |
|---|---|---|---|
| [CTRL-1-prefix](CTRL-1-prefix.md) |  | NOT_MITIGATED | fix: PoC still passes |
| [CTRL-4-prefix](CTRL-4-prefix.md) |  | NOT_MITIGATED | fix: PoC still passes |
| [CTRL-2-invalid](CTRL-2-invalid.md) |  | POC_INVALID | audited: PoC failed: FIXREVIEW_ASSERT: Maths.add(a, int256.min) reverts or returns a wrong value |
| [CTRL-1-unlisted](CTRL-1-unlisted.md) |  | REVERT_UNEXPECTED | fix: reverted with unlisted reason: SafeERC20FailedOperation(0x5615dEB798BB3E4dFa0139dFa1b3D433Cc23b72f) |

## 6. Scoped-diff flags (existing check; flagged for review, exploitability not assessed)

- CTRL-1-prefix: UNRELATED_FILE: `src/tara/EthClient.sol`
- CTRL-4-prefix: UNRELATED_FILE: `src/lib/Maths.sol`

## 7. Slither delta (existing check; heuristic; flagged for review, exploitability not assessed)

| Commit pair | At audited | At fix | Introduced | No longer reported |
|---|---|---|---|---|
| `f82dd87c7e`..`987c122894` | 8 | 8 | 0: - | 0: - |
| `f82dd87c7e`..`c905118c95` | 8 | 6 | 0: - | 2: unchecked-transfer; calls-loop |
| `f82dd87c7e`..`8897359bbd` | 8 | 6 | 0: - | 2: unchecked-transfer; calls-loop |

## Limits

- Every item above is flagged for review, exploitability not assessed. None of it says that a fix is right or wrong, or that anything was missed.
- Test-suite diff: only the project's own tests, with ffi off and no network unless the manifest allows ffi. Tests that need ffi or a fork fail at both commits. Rename detection is limited to identical bodies or same name in another file.
- Diff coverage: line coverage from forge's lcov report; a covered line was executed, not necessarily checked by an assertion. Lines changed again before the replay commit are not counted.
- Attack surface: direct modifiers and direct calls only (not through internal helpers); access control done inside a function body is not seen; library and interface calls are listed as written. Functions overridden in a contract are merged with the version they override.
- Storage layout: compares compiler layouts only. It does not know which contracts are deployed behind a proxy, and namespaced storage is compared only where the compiler reports it.
- PoC replay: MITIGATED means this PoC no longer succeeds; other exploit paths are not tested.

