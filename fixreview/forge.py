"""Forge build and PoC runs. A PoC is a Foundry test that PASSES while the issue is exploitable.
Convention: the exploit assertion's message starts with FIXREVIEW_ASSERT, so an assertion failure
(the bad outcome no longer happens) can be told apart from an unexpected revert."""
import hashlib, json, os, re, shutil

from status import MARK
from ws import sh

EXE = ".exe" if os.name == "nt" else ""


def find_forge(env=os.environ):
    """foundryup's install dir ($FOUNDRY_DIR, else $XDG_CONFIG_HOME/.foundry on Linux, else ~/.foundry), then PATH."""
    dirs = [env.get("FOUNDRY_DIR"), env.get("XDG_CONFIG_HOME") and os.path.join(env["XDG_CONFIG_HOME"], ".foundry"),
            os.path.expanduser("~/.foundry")]
    for d in filter(None, dirs):
        f = os.path.join(d, "bin", "forge" + EXE)
        if os.path.isfile(f):
            return f
    return shutil.which("forge") or os.path.join(os.path.expanduser("~/.foundry"), "bin", "forge" + EXE)


FORGE = find_forge()
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def build(path, timebox=900, env=None, forge_bin=None, solc=None):
    rc, out, dt = sh([forge_bin or FORGE, "build"] + (["--use", solc] if solc else []), cwd=path, timeout=timebox, env=env)
    out = ANSI.sub("", out)
    ok = rc == 0 and ("Compiler run successful" in out or "No files changed" in out)
    if rc == 124:
        return {"ok": False, "summary": "timeout", "seconds": round(dt)}
    err = [l for l in out.splitlines() if re.search(r"error|Error", l) and "warning" not in l.lower()][:3]
    return {"ok": ok, "summary": "compiled" if ok else " | ".join(err)[:300], "seconds": round(dt)}


def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def run_poc(path, poc_file, poc_dir, test_name, timebox=900, env=None, forge_bin=None, solc=None):
    """Inject poc_file into <path>/<poc_dir>/, run only that test, remove it again.
    Returns {result: compile_error|setup_failed|pass|fail|no_result, reason, seconds}."""
    dest_dir = os.path.join(path, poc_dir)
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, os.path.basename(poc_file))
    shutil.copyfile(poc_file, dest)
    rel = os.path.relpath(dest, path).replace("\\", "/")
    try:
        # -vv puts decoded logs into the JSON: legacy forge-std (<1.8) assertions log "Error: <msg>"
        # and set a failure flag instead of reverting, so the FIXREVIEW_ASSERT marker is only in the logs
        rc, out, dt = sh([forge_bin or FORGE, "test", "--match-path", rel, "--match-test", test_name, "--json", "-vv"] + (["--use", solc] if solc else []), cwd=path, timeout=timebox, env=env)
    finally:
        os.remove(dest)
        try: os.rmdir(dest_dir)
        except OSError: pass
    out = ANSI.sub("", out)
    if rc == 124:
        return {"result": "no_result", "reason": "timeout", "seconds": round(dt)}
    m = re.search(r"^\{.*\}\s*$", out, re.M | re.S)
    data = None
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("{") and "test_results" in line:
            data = json.loads(line); break
    if data is None:
        if re.search(r"Compiler run failed|Error \(\d+\)|error\[\d+\]|ParserError|TypeError|DeclarationError", out):
            err = [l.strip() for l in out.splitlines() if re.search(r"Error|error\[", l)][:4]
            return {"result": "compile_error", "reason": " | ".join(err)[:400], "seconds": round(dt)}
        return {"result": "no_result", "reason": out.strip()[-400:], "seconds": round(dt)}
    for suite in data.values():
        tr = suite.get("test_results", {})
        if "setUp()" in tr and tr["setUp()"]["status"] != "Success":
            return {"result": "setup_failed", "reason": str(tr["setUp()"].get("reason")), "seconds": round(dt)}
        for name, r in tr.items():
            if name.startswith(test_name + "("):
                res = "pass" if r["status"] == "Success" else "fail"
                logs = r.get("decoded_logs") or []
                # a chatty setUp can push the marker far down the list, so always keep the lines that carry it
                return {"result": res, "reason": str(r.get("reason") or ""), "seconds": round(dt),
                        "logs": logs[:10] + [l for l in logs[10:] if MARK in str(l)][:3]}
    return {"result": "no_result", "reason": "test not found in output", "seconds": round(dt)}
