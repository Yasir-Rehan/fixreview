# fixreview backlog

## v0.1

1. **Per-case toolchain pinning** (user decision, 2026-12-09).
   - Manifest fields for the Foundry version (release tag plus binary path, verified with `forge --version`) and the solc version (`--use`, not `FOUNDRY_SOLC_VERSION`: the 2024-08 Foundry panics on that env var when a nested `foundry.toml` has an `etherscan.solc` key).
   - Both are recorded in every evidence pack.
   - The CLI fetches and caches the pinned release itself (official GitHub asset, size/digest checked), so packs never depend on whatever Foundry is installed globally.
   - *Partial in v0:* the manifest has `forge = "<path>"`. Pinned Foundry is used for build, PoC runs and Slither (via PATH), and the version string is in every pack. Missing: automatic fetch, a solc pin field, and a digest check.
2. **Run the project's own test suite** at both commits (as a regression signal, reported separately from the PoC status). *Done in v0.2 (Phase 6): the test-suite diff in the fix impact report.*
3. **Diff base per finding for single-PR fixes** (`merge-base(PR head, audited)`), and a Slither delta over the same range so the attribution matches the scoped diff (today Slither spans audited→replay).
4. **Slither key stability:** match detectors by check plus element names first and description second, so a reworded description isn't counted as removed-plus-introduced.
5. **Synthetic-mutant runner as a CLI subcommand** (`fixreview mutate`), so mutant generation and recall reporting are reproducible from a manifest.
6. **Sub-submodule robustness on Windows** (`$GIT_DIR too big`). *Done in v0.2.1:* fetched through a short temporary folder at the pinned commit; any still missing are named in the pack.
7. **Solidity function mapping:** replace regex/brace spans with Slither's or solc's AST source maps where available.
8. **File-kind classification:** non-Solidity artefacts (`medusa-corpus.zip`, `medusa.json`, fuzz harness dirs) are currently tagged "source" and flagged UNRELATED_FILE; add a `fuzz/`, corpus and config kind so flags stay focused on contract code.
9. **FFI off by default** (user decision 2026-12-09). *Done in v0.2:* Forge ignores `FOUNDRY_FFI` in the environment (found in Phase 6: `FOUNDRY_FFI=false forge config --json` still reports `ffi = true`), so v0 packs that said "this run set FOUNDRY_FFI=false" did not actually turn ffi off. fixreview now sets `ffi = false` in its workspace copy of `foundry.toml`, confirms it with `forge config`, refuses a workspace where it cannot, and runs ffi only with `allow_ffi = true` in the manifest. Still to do: scan for `vm.ffi` use before running and say which tests need it.
10. **Detect Foundry `isolate` drift:** newer Foundry defaults to `isolate = true`, which resets transient storage between top-level test calls. Batching tests that rely on transient storage can fail under it. *Partial in v0.2:* the fix impact report records the effective `forge config` (`isolate`, `evm_version`, solc, via-IR, optimizer, ffi) per commit, and the test-suite diff shows tests failing at the audited commit. Still to do: flag isolate-sensitive failures specifically.
11. **Run the repo's own tests for the scoped files** at the audited commit as a baseline-health check, reported separately from the PoC status. *Mostly covered in v0.2* by the test-suite diff (whole suite, both commits); a per-finding view of the scoped files' tests is still to do.
12. **macOS check.** Linux is tested (2026-12-10, Debian 12 container); macOS is not. Add a CI job on a macOS runner (unit tests plus the Taraxa case) once the repo is hosted, or run it with the first Mac tester. Watch for Apple Silicon solc (pre-0.8.24 needs Rosetta 2).
13. **Container image for testers** (*done 2026-12-10: `Dockerfile`, `docker/entrypoint.sh`*): a Dockerfile with pinned Python, Foundry and Slither, so a tester installs with one command on any OS and the target repo's code runs in a throwaway container (what [SECURITY.md](SECURITY.md) recommends).
14. **Slither config parity across OSes.** *Since v0.2.1 only the result filters of a target's `slither.config.json` are used.* On Windows, Slither does not apply a target's `slither.config.json` `filter_paths` the way it does on Linux (token bridge: Windows 26 → 28 hits, Linux 12 → 10). Options: normalise paths before filtering, or run Slither with fixreview's own config only and disclose it.

## v0.2 follow-ups (fix impact report, Phase 6)

16. **Attack surface from the compiler AST.** Slither 0.11.3's `function-summary` JSON only carries the modifiers table (a variable is overwritten in the printer), so fixreview parses its text table by column position. Replacing this with solc AST data (or an upstream Slither fix) would remove the text parsing.
17. **Transitive calls and access control.** The surface diff sees direct modifiers and direct calls only. Calls made through internal helpers, and access checks written inside function bodies (`_checkOwner()`, `require(msg.sender == ...)`), are not seen.
18. **payable for every contract.** payable comes from Slither's `entry-points` printer, which skips contracts that only test contracts inherit; for those, payable changes are not compared.
19. **Coverage for projects that need via-IR.** `forge coverage` compiles without optimisation; projects that only build with via-IR fail with "stack too deep". `ir_minimum = true` is supported but changes compilation and must stay a disclosed manifest choice.
20. **Test rename detection** is limited to identical bodies or the same name in another file. A renamed test whose body also changed shows as one removed plus one added.
21. **Tests that need ffi.** Some suites (e.g. those using the OpenZeppelin upgrades plugin, which validates through ffi and npx) cannot run with ffi off. Options to study: a per-test ffi allowlist, or a disclosed stub for known validation-only ffi calls.
22. **Regenerate the token-bridge SYNTHETIC mutant packs before any public release.** `cases/dev/mutants/packs/SYNTHETIC-mutants-token-bridge-ybb/` is still the v0.1 output (no `impact.md`, old `results.json`, v0.1 ffi wording); see its SUPERSEDED.md. Statuses were re-confirmed under v0.2 (6/6) but the pack itself was not regenerated, to save time in Phase 6.

## P2 (not scheduled; do not build yet)

15. **Deployed-fix replay:** run an exploit PoC on forked chain state before vs after a protocol's on-chain upgrade (`createSelectFork` at two blocks). Local only; never broadcast transactions. Reference: [coinspect/learn-evm-attacks](https://github.com/coinspect/learn-evm-attacks) (MIT), 40 Foundry fork-based exploit reproductions.
