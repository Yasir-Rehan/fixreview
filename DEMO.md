# fixreview v0: demo on the Taraxa bridge fix review

**What it is.** A local, deterministic tool that produces evidence about whether a client's fix commit addresses an audit finding. It does not find bugs, judge severity or certify a fix. The auditor decides.

**Case.** Taraxa bridge v2, audited by Trail of Bits (2024-07, CC BY-SA 4.0). Audited commit `f82dd87`, with one public fix commit per finding.

## What v0 checked, per finding

1. **Workspace:** a clean checkout at the audited and fix commits, with dependencies pinned.
2. **Build:** `forge build` at both commits.
3. **PoC baseline:** an auditor-written PoC test must demonstrate the issue on the audited commit.
4. **Replay:** the same PoC runs on the fix commit and gets a status. Only **MITIGATED** passes.
5. **Scoped diff:** files and functions changed by the fix, plus changes outside the finding's declared scope.
6. **Slither delta:** detector hits that disappear or appear between the audited and fix commits.

## Results

| Finding | Severity | Report says | fixreview replay status | Evidence |
|---|---|---|---|---|
| TOB-TARA-1 Lack of safeTransfer | High | resolved | **MITIGATED** | fix reverts with `SafeERC20FailedOperation`; Slither's `unchecked-transfer` (High) disappears |
| TOB-TARA-2 `add` reverts on `int256.min` | Info | resolved | **MITIGATED** | the exploit assertion no longer holds |
| TOB-TARA-4 Duplicate signatures finalize blocks | High | resolved | **MITIGATED** | fix reverts with `DuplicateSignatures` |
| TOB-TARA-7 Confusing settlement fee | Info | resolved | **POC_NEEDS_UPDATE** | the fix changed `lock()` to `lock(uint256)`; the PoC must be adapted |
| TOB-TARA-5 / TARA-6 | Info / High | resolved | not evaluated | no PoC supplied; diff and Slither evidence only |

Four negative controls behaved as intended:
- 2× NOT_MITIGATED, from replaying on a commit *before* the fix;
- POC_INVALID;
- REVERT_UNEXPECTED.

Two identical reruns gave the same output.

## Flagged for review

These are pointers for the auditor, not findings.

1. **TARA-7: the fix adds an external call.** The fix makes `lock(uint256)` refund the excess with `msg.sender.call{value: …}`. Slither reports a **new** `reentrancy-events` (Low) on `NativeConnectorLogic.lock` that wasn't present at the audited commit. Flagged for review: is the event order after the refund call intended?
2. **TARA-6: the fix commit touches an unrelated file.** The reentrancy fix (`df9e7f3`) for `BridgeBase.applyState` also changes `NativeConnectorLogic.lock` (+3/−1), outside the finding's declared scope. Flagged for review: confirm this change is intended and was reviewed.
3. **BUNNI-11 (Bunni v2): the fix PR includes unrelated changes.** PR #66 merges `main` into the fix branch, so 28 files change. 22 are flagged UNRELATED_FILE, including `BunniHub.sol`, `BunniToken.sol`, `Constants.sol` and fuzzing files, plus a CONTRACT_LEVEL_CHANGE in `BunniHook.sol`. Flagged for review: the fix can't be assessed in isolation from this diff. (Bunni itself doesn't build with today's public sources, so no PoC replay was possible there.)

## Fix impact report (v0.2)

Since v0.2 every run also writes `impact.md`: what each fix changed beyond its finding. On Taraxa (`cases/dev/taraxa_bridge/packs/taraxa-bridge/impact.md`), all four checks ran on all 6 commit pairs. Everything here is flagged for review, exploitability not assessed.

- **Attack surface, TARA-7.** The fix turns `lock()` into `lock(uint256)` and adds a low-level `msg.sender.call{value}` refund in `NativeConnectorLogic.lock`. Both changes are mapped to TOB-TARA-7. The same two changes already appear in the TARA-6 fix commit (`df9e7f3`), where they are marked **outside finding scope**: the surface diff confirms flag 2 above independently of the scoped diff.
- **Attack surface, TARA-1.** `IERC20(token).transfer` is replaced by `safeTransfer` in `applyState`, mapped to TOB-TARA-1.
- **Diff coverage.** 41 changed lines, 21 executable, **19 executed by no test**, for example `TaraClient.sol` 140-146 (the TARA-4 duplicate-signature check) and `NativeConnectorLogic.sol` 37-62 (TARA-7). The reason is the next point.
- **Test-suite diff.** 0 newly failing. However, 53 of the 54 tests deploy through the OpenZeppelin upgrades plugin, which validates through ffi. With ffi off they fail in `setUp` at every commit, so the suite says almost nothing about these fixes. The TARA-4 fix adds `test_DuplicateSignatures` and `test_SignaturesNotSorted`, but both are NOT_RUN for the same reason. The report shows this instead of passing it.
- **Storage layout.** 6-7 upgradeable (UUPS, ERC-7201) contracts compared per pair. No layout change.

Two runs, one with every check recomputed (`--no-cache`), produced byte-identical `impact.md` and `results.json`.

**On the SYNTHETIC mutants**, what the new checks add beyond the PoC replay:
- **Token bridge (6 mutants):** on every mutant, the fix PR's own regression tests (`test_..._revert_NoValue`, `test_supportsInterface_slippageTolerance`, `test_distributePerformanceFee_partialWhenSubVaultIlliquid`) are **added and failing** at the mutated fix commit. They pass on the real fix. They are not "newly failing", because they did not exist at the audited commit, so look at the added-and-failing column, not only PASS->FAIL.
- **Taraxa TARA-2 remove/weaken:** the added `MathsTest.test_minMax` fails on both mutants but passes on the real fix.
- **M-TARA4-weaken (`i > 0` -> `i > 1`), the mutant the PoC missed:** neither new check catches it specifically. The fix's `test_DuplicateSignatures` is NOT_RUN, because the suite needs ffi. Diff coverage does flag the mutated line (`TaraClient.sol` 140) as executed by no test, but it flags all TaraClient changes for the same reason. That is a true statement, not a detection.

## Numbers to date

| Measure | Result | Caveat |
|---|---|---|
| Dev-set agreement with the published fix status | **7 / 7** (Taraxa 3 + TARA-7 needs-update excluded; token bridge 4) | PoCs written with knowledge of the fixes |
| **SYNTHETIC** recall: remove and weaken mutants caught | **9 / 10** (Wilson 95% interval 0.60–0.98) | **SYNTHETIC**: single-line mutants of these same fixes; not a real-world rate |
| **SYNTHETIC** swap-revert mutants flagged REVERT_UNEXPECTED | **3 / 3** | **SYNTHETIC**: still-effective fixes with a different error, flagged for review by design; not counted as recall |
| Negative controls with the intended status | 4 / 4 | engine checks, not findings |

The one missed **SYNTHETIC** mutant (TARA-4 weakened `i > 0` → `i > 1`) slipped through because the PoC repeats a single signature. That's a PoC-breadth limit, not an engine fault.

## Limits

- **7 PoC-evaluated cases across 2 projects** (Taraxa bridge and OffchainLabs token bridge). That demonstrates the mechanics; it is not an accuracy estimate.
- **All PoCs were written by the tool's author with knowledge of the fixes.** A frozen, held-out test set exists for the real benchmark and hasn't been run.
- MITIGATED means *this* PoC no longer succeeds. Other exploit paths aren't tested.
- The project's own test suite runs with ffi off and no network; on Taraxa that leaves only 1 of 54 tests able to run. Slither results are heuristic.
- Bunni v2 (the intended partially-resolved demo) does not build from public sources (**BUILD_FAILED**, closed).

Full evidence packs: `cases/dev/taraxa_bridge/packs/taraxa-bridge/`.
