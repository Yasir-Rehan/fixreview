# Security policy

## Running fixreview is running untrusted code

fixreview checks out a target repository and runs that repository's build and tests. **Treat every target repo as untrusted code with full access to your user account.** In particular:

- **`forge build` / `forge test`** compile and execute the target's Solidity. With `ffi = true` (common in Foundry projects, including several of our own demo cases), a test can run **arbitrary shell commands**.
- **Install steps** (`install = ...` in a manifest, e.g. `yarn install`) run the package manager on the target's lockfile. Our manifests use `--ignore-scripts`, but the manifest controls this.
- **Git submodules** are fetched from URLs that the target repo chooses.
- **Compiler downloads**: Foundry fetches solc versions that the target's config requests.
- **Slither** compiles the target through crytic-compile, which invokes forge again.

Recommended practice:

1. Run fixreview in a **disposable VM or container**, not on a machine that holds wallets, seed phrases, SSH or signing keys, cloud credentials or client data from other engagements.
2. Start it with an environment that holds **no secrets** (no `PRIVATE_KEY`, RPC tokens, `GITHUB_TOKEN` or similar).
3. Keep **ffi off** (the default). fixreview sets `ffi = false` in its workspace copy of the target's `foundry.toml` and confirms it with `forge config`; it refuses a workspace where it cannot. Note that Forge ignores `FOUNDRY_FFI` in the environment, so that variable does not turn ffi off. Set `allow_ffi = true` in a manifest only for a repo you trust.
4. Read the target's `foundry.toml`, `.gitmodules` and install scripts before the first run.
5. Prefer network isolation after the workspace is set up.

fixreview never signs transactions, never connects to a live chain itself, and sends no telemetry. The target's own test suite and coverage run with every HTTP(S) proxy variable pointing at a closed local port and RPC variables blanked, so fork tests over HTTP cannot reach a chain. Those properties don't protect you from the target repo's own code.

## What fixreview limits

With ffi off, a target repo still has other ways to run programs or write files. Unless the manifest sets `trust_repo = true`, fixreview handles the ones below in its workspace copy (code: `fixreview/guard.py`, tests: `tests/test_guard.py`).

| Route | What fixreview does |
|---|---|
| `solc` or `vyper.path` in `foundry.toml` names a program in the repo | refuses the workspace |
| a committed `.env`, which Forge loads | sets it aside |
| `slither.config.json` sets a build command or compiler | uses only its result filters |
| `fs_permissions` allow tests to write files, or to read outside the workspace | makes them read-only |
| the same setting, or another unsafe one, in a `/// forge-config:` comment | refuses the workspace |
| `out`, `cache_path` and similar, or a symbolic link, point outside the workspace | refuses the workspace |
| `eth_rpc_no_proxy = true` goes around the network block | refuses the workspace |

A refused workspace shows as `SETUP_FAILED` with the reason.

**This is not a sandbox.** Known gaps: install steps run the repo's package manager (Yarn 1 runs a `yarn-path` script named in the repo's `.yarnrc`), WebSocket URLs written into a test are not blocked, and tests can read environment variables and files inside the workspace. There may be others. Use a container for repos you don't trust.

## Reporting a vulnerability in fixreview

Please report security issues in fixreview itself (for example, a way for a manifest or target repo to escape the workspace, to write outside `workspace_root`, or to make a pack misreport a status) **privately**, through the repository's GitHub "Report a vulnerability" (private security advisory) feature. Please don't open a public issue.

Please include the fixreview version, your OS, a minimal manifest or repo that reproduces the problem, and its impact. We aim to acknowledge reports within 7 days.

## Scope

- **In scope:** the fixreview code (`fixreview/`), its status logic and its evidence-pack generation.
- **Out of scope:**
  - vulnerabilities in the third-party tools it calls (Foundry, Slither, git, package managers): report those upstream;
  - vulnerabilities in the projects it reviews: report those to the project.
