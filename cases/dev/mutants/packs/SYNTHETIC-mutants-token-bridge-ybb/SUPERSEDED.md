# Superseded: pre-v0.2 packs

These packs were produced by fixreview v0.1 (2026-12-10, before the fix impact report). They are kept as they were and
are **not** regenerated for v0.2. Regenerate them before any public release (BACKLOG item 22).

What changed since, and why the replay statuses still hold:
- **FFI note.** v0.1 disclosed ffi from `FOUNDRY_FFI` and the repo's `foundry.toml`. Forge ignores `FOUNDRY_FFI`, so that
  disclosure was not a reliable statement about ffi. For this case it does not matter: the token-bridge repo's
  `foundry.toml` has no `ffi` key (ffi off) at the audited commit, the fix commit and all 6 mutant commits, and no test,
  contract, dependency (`lib/nitro-contracts`, `node_modules`) or PoC calls `vm.ffi` / `vm.tryFfi`.
- **Re-run under v0.2.** A v0.2 run with ffi confirmed off gave the same 6 statuses (5 NOT_MITIGATED, 1 REVERT_UNEXPECTED,
  all as expected). That run's output is kept outside this repo with SHA-256 hashes; it is not committed here.
- **Missing here:** `impact.md` (fix impact report) and the v0.2 `results.json` format.
