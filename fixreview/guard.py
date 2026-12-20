"""Limits on what a target repo's own settings can do on this machine (on unless trust_repo = true).

Turning ffi off is not enough. Each of these was reproduced with Forge 1.10.1 / Slither 0.11.3 and ffi off:
- `solc = "./x"` or `[vyper] path = "./x"` in foundry.toml makes `forge build` run the repo's own program;
- a committed .env does the same (FOUNDRY_SOLC=./x), and its variables reach every process forge starts;
- `compile_custom_build` in slither.config.json makes Slither run a shell command (see slitherdelta.py);
- `fs_permissions` lets a test write files outside the workspace. It can also be set in a Solidity comment
  (`/// forge-config: default.fs_permissions = ...`), which `forge config` does not show;
- `out`, `cache_path` and similar settings can point outside the workspace;
- `eth_rpc_no_proxy = true` goes around the network block used for the test suite.

What fixreview changes, in its workspace copy only: a root .env is set aside, and fs_permissions that allow
writing (or reading outside the workspace) become read-only. Anything else on the list: the workspace is
refused, with the reason. This narrows what a hostile repo can do; it is not a sandbox. Use a container.
"""
import os, re, tomllib

SEMVER = re.compile(r"^\d+\.\d+\.\d+([-+][0-9A-Za-z.+-]+)?$")  # anything else is a path to forge
FS_KEY = re.compile(r"^[ \t]*fs_permissions[ \t]*=[ \t]*(?=\[)", re.M)
READ_ONLY = '[{ access = "read", path = "./" }]'
INLINE = re.compile(rb"forge-config:([^\r\n]*)")
# settings a test may change for itself in a comment; everything else is refused
INLINE_OK = re.compile(r"^\s*[\w-]+\.(fuzz|invariant|isolate|evm_version|hardfork|allow_internal_expect_revert|assertions_revert|"
                       r"legacy_assertions|gas_limit|gas_price|disable_block_gas_limit|enable_tx_gas_limit|code_size_limit|chain_id|"
                       r"sender|tx_origin|initial_balance|memory_limit|block_\w+)(\.\w+)*\s*=\s*[\"']?[\w-]*[\"']?\s*(\*/)?\s*$")
OUT_KEYS = ("out", "cache_path", "snapshots", "broadcast", "build_info_path", "test_failures_file", "mutation_dir")
OUT_SUBKEYS = ("corpus_dir", "failure_persist_dir")
ENV_OFF = ".fixreview_env.orig"
SKIP_DIRS = {".git", "out", "cache", "forge-cache"}
HINT = "Set trust_repo = true in the manifest only if you trust this repo's code."


def _inside(path, p):
    root = os.path.realpath(path)
    try:
        return os.path.commonpath([root, os.path.realpath(os.path.join(root, str(p)))]) == root
    except ValueError:  # another drive on Windows
        return False


def _tables(d):
    """Every table in a parsed TOML document, nested ones included."""
    yield d
    for v in d.values():
        for x in (v if isinstance(v, list) else [v]):
            if isinstance(x, dict):
                yield from _tables(x)


def compiler_problems(tables):
    """Compiler settings that name a program instead of a version."""
    bad = []
    for t in tables:
        for k, v in t.items():
            key = k.lower().replace("-", "_")
            if key in ("solc", "solc_version") and isinstance(v, str) and not SEMVER.match(v):
                bad.append(f"{k} = {v!r} makes forge run that program as the compiler")
            elif key == "vyper" and isinstance(v, dict) and v.get("path"):
                bad.append(f"vyper.path = {v['path']!r} makes forge run that program as the compiler")
    return bad


def writes_or_leaves(entry, path):
    """True if an fs_permissions entry allows writing, or reading outside the workspace.
    forge prints read-write as true and none as false."""
    a = entry.get("access")
    if a in (False, "none"):
        return False
    return a != "read" or not _inside(path, entry.get("path", ""))


def read_only(text, path):
    """foundry.toml text with every fs_permissions list that writes or leaves the workspace made read-only."""
    out, pos = [], 0
    for m in FS_KEY.finditer(text):
        if m.start() < pos:
            continue
        end = _array_end(text, m.end())
        if end is None:
            break
        try:
            entries = tomllib.loads("x = " + text[m.end():end])["x"]
        except tomllib.TOMLDecodeError:
            break
        if any(writes_or_leaves(e, path) for e in entries if isinstance(e, dict)):
            out += [text[pos:m.end()], READ_ONLY]
            pos = end
    return "".join(out) + text[pos:]


def _array_end(s, i):
    """Index after the ']' that closes the array starting at s[i]; strings and comments are skipped."""
    depth, quote = 0, None
    while i < len(s):
        c = s[i]
        if quote:
            if c == "\\" and quote == '"':
                i += 1
            elif c == quote:
                quote = None
        elif c in "\"'":
            quote = c
        elif c == "#":
            i = s.find("\n", i)
            if i < 0:
                return None
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return None


def before_forge(path):
    """Problems that must be found before any forge command runs in the workspace."""
    bad, files = [], ["foundry.toml"]
    for f in files:  # grows if the file extends another one
        p = os.path.join(path, f)
        if not os.path.isfile(p):
            continue
        try:
            tables = list(_tables(tomllib.loads(open(p, "rb").read().decode("utf8"))))
        except (ValueError, RecursionError) as e:
            bad.append(f"{f} could not be read, so its settings cannot be checked ({str(e)[:100]})")
            continue
        bad += [f"{f}: {x}" for x in compiler_problems(tables)]
        if f == "foundry.toml":
            for t in tables:
                e = t.get("extends")
                e = e.get("path") if isinstance(e, dict) else e
                if isinstance(e, str) and e not in files:
                    files.append(e) if _inside(path, e) else bad.append(f"{f}: extends = {e!r} is outside the workspace")
    links, inline = [], []
    for d, dirs, names in os.walk(path):
        rel = lambda n: os.path.relpath(os.path.join(d, n), path).replace("\\", "/")
        links += [rel(n) for n in dirs + names if os.path.islink(os.path.join(d, n)) and not _inside(path, os.path.join(d, n))]
        if d == path:
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for n in names:
            if n.endswith(".sol") and os.path.isfile(os.path.join(d, n)):
                for m in INLINE.finditer(open(os.path.join(d, n), "rb").read()):
                    c = m.group(1).decode("utf8", "replace")
                    if not INLINE_OK.match(c):
                        inline.append(f"{rel(n)}: the comment `forge-config:{c.rstrip()[:100]}` changes a setting tests may not change")
    bad += [f"{x}: symbolic link to a place outside the workspace" for x in links[:3]] + inline[:3]
    return bad


def after_config(path, cfg):
    """Problems in the effective settings (`forge config --json`), which include extended files and defaults."""
    bad = compiler_problems([cfg])
    for e in cfg.get("fs_permissions") or []:
        if writes_or_leaves(e, path):
            bad.append(f"fs_permissions still allow writing, or reading outside the workspace ({e.get('path')!r})")
    outs = [(k, cfg.get(k)) for k in OUT_KEYS]
    outs += [(f"{t}.{k}", (cfg.get(t) or {}).get(k)) for t in ("fuzz", "invariant") for k in OUT_SUBKEYS]
    bad += [f"{k} = {v!r} is outside the workspace" for k, v in outs if isinstance(v, str) and v and not _inside(path, v)]
    if cfg.get("eth_rpc_no_proxy"):
        bad.append("eth_rpc_no_proxy = true goes around the network block")
    return bad


def dotenv(path, trust):
    """Set a root .env aside (forge loads it into its own environment), or put it back for a trusted repo.
    Returns True while one is set aside."""
    env, off = os.path.join(path, ".env"), os.path.join(path, ENV_OFF)
    if trust and os.path.exists(off):
        os.replace(off, env)
    elif not trust and os.path.lexists(env):
        os.replace(env, off)
    return os.path.lexists(off)
