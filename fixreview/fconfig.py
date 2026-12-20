"""Effective Foundry settings of a workspace, the FFI switch, and the sandbox environment for test runs.

FFI: Forge ignores FOUNDRY_FFI in the environment (it is on Foundry's env-var ignore list, checked with
Forge 1.10.1: `FOUNDRY_FFI=false forge config --json` still reports ffi = true when foundry.toml sets it).
So the only way to turn ffi off for a repo whose foundry.toml enables it is to change that file. fixreview
changes it in its own workspace copy (never in the clone) and checks the result with `forge config --json`.
If ffi cannot be confirmed off, the workspace is not used, unless the manifest sets allow_ffi = true.

Network: the test suite and coverage run with every HTTP(S) proxy variable pointing at a closed local
port, so a fork test over HTTP cannot reach an RPC endpoint (checked with Forge 1.10.1 and a local listener).
Forge does not use the proxy for WebSocket URLs, so those are not blocked. RPC-related environment
variables are blanked as well.
"""
import json, os, re, shutil

import forge, guard
from ws import run

FFI_TRUE = re.compile(rb"^([ \t]*ffi[ \t]*=[ \t]*)true\b", re.M)
BACKUP = ".fixreview_foundry.toml.orig"
DEAD_PROXY = "http://127.0.0.1:9"
KEYS = ("ffi", "isolate", "via_ir", "optimizer", "optimizer_runs", "solc", "evm_version", "src", "test", "out", "libs")


def forge_config(path, env=None, forge_bin=None, full=False):
    """The subset of `forge config --json` that fixreview discloses (full=True: all of it). Returns (dict or None, error)."""
    rc, out, err, _, timed_out = run([forge_bin or forge.FORGE, "config", "--json"], cwd=path, timeout=180, env=env)
    try:
        d = json.loads(out)
    except ValueError:
        return None, ("timeout" if timed_out else (err or out).strip()[-300:])
    return (d if full else {k: d.get(k) for k in KEYS}), ""


def enforce(path, allow_ffi=False, trust=False, env=None, forge_bin=None):
    """ffi (off unless allow_ffi) and the limits in guard.py (on unless trust_repo). Idempotent.
    Returns a dict with ok and a note; if ok is false the workspace must not be used."""
    bad = [] if trust else guard.before_forge(path)
    dot = guard.dotenv(path, trust)
    if bad:
        return _refused(bad, allow_ffi)
    r = enforce_ffi(path, allow_ffi, env, forge_bin, read_only=not trust)
    cfg = r.pop("full")
    if not r["ok"]:
        return r
    if trust:
        r["note"] += " Repo trusted by the manifest (trust_repo = true): its compiler, file and network settings were not restricted."
        return r
    if cfg is None:
        return _refused(["the effective Foundry settings could not be read"], allow_ffi)
    bad = guard.after_config(path, cfg)
    if bad:
        return _refused(bad, allow_ffi)
    if dot:
        r["note"] += " The repo's .env was set aside and not loaded."
    if r["files_read_only"]:
        r["note"] += " The repo's fs_permissions were made read-only in the workspace copy; tests that write files fail at both commits."
    return r


def _refused(bad, allow_ffi):
    return {"ok": False, "allowed": bool(allow_ffi), "effective": None, "config": None, "files_read_only": False,
            "note": "Refused for safety: " + "; ".join(bad) + ". " + guard.HINT}


def enforce_ffi(path, allow=False, env=None, forge_bin=None, read_only=False):
    """Make the workspace's effective ffi setting match the manifest (off unless allow_ffi = true).
    Idempotent; restores the repo's own foundry.toml when nothing has to be changed. Returns a dict with ok and a note.
    read_only=True also makes fs_permissions read-only (see guard.py)."""
    toml, bak = os.path.join(path, "foundry.toml"), os.path.join(path, BACKUP)
    orig = None
    if os.path.exists(bak):
        orig = open(bak, "rb").read()
    elif os.path.exists(toml):
        orig = open(toml, "rb").read()
    repo_on = bool(orig and FFI_TRUE.search(orig))
    patched, files_ro = repo_on and not allow, False
    if orig is not None:
        want = FFI_TRUE.sub(rb"\g<1>false", orig) if patched else orig
        if read_only:
            new = guard.read_only(want.decode("utf8", "surrogateescape"), path).encode("utf8", "surrogateescape")
            files_ro, want = new != want, new
        if want != orig and not os.path.exists(bak):
            shutil.copyfile(toml, bak)
        if open(toml, "rb").read() != want:
            open(toml, "wb").write(want)
    full, err = forge_config(path, env, forge_bin, full=True)
    cfg = {k: full.get(k) for k in KEYS} if full else None
    eff = cfg.get("ffi") if cfg else None
    ok = bool(allow) or eff is False
    repo = "sets ffi = true" if repo_on else "does not enable ffi"
    if allow:
        note = f"FFI: allowed by the manifest (allow_ffi = true). The repo's foundry.toml {repo}; effective ffi = {eff}."
    elif patched and eff is False:
        note = ("FFI: off. The repo's foundry.toml sets ffi = true; fixreview set ffi = false in its workspace copy "
                "(forge ignores FOUNDRY_FFI in the environment) and `forge config` confirms ffi = false. "
                "Tests that need ffi fail at both commits.")
    elif eff is False:
        note = f"FFI: off. The repo's foundry.toml {repo}; `forge config` confirms ffi = false."
    else:
        note = (f"FFI: could not be confirmed off (forge config: {eff if cfg else 'failed: ' + err}). "
                "The workspace was not used. Set allow_ffi = true in the manifest only for a trusted repo.")
    return {"ok": ok, "allowed": bool(allow), "repo_sets_ffi": repo_on, "patched": patched, "effective": eff,
            "config": cfg, "full": full, "files_read_only": files_ro, "note": note}


def sandbox_env(base=None):
    """Environment for the target's own test suite and coverage: no proxyable network, RPC variables blanked."""
    e = dict(base or {})
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        e[k] = DEAD_PROXY
    e["NO_PROXY"] = e["no_proxy"] = ""
    for k in list(os.environ) + list(e):
        if "RPC" in k.upper() and k not in ("NO_PROXY",):
            e[k] = ""
    return e


NETWORK_NOTE = ("Network: the test suite and coverage ran with HTTP(S)_PROXY pointing at a closed local port and "
                "RPC environment variables blanked, so fork tests over HTTP cannot reach a chain; they fail at both commits. "
                "WebSocket (ws://, wss://) URLs written into a test are not blocked.")
