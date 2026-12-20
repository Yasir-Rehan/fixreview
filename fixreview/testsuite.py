"""Test-suite diff: the project's own `forge test` at the audited commit and at a fix commit, compared per test.

Statuses per test: PASS, FAIL, SKIP, NOT_RUN (its contract's setUp failed, or forge listed it but returned no
result). The fuzz seed is fixed so that runs are repeatable. A suite that does not build or run gives
TESTS_UNAVAILABLE with the reason; that is never treated as a pass.
"""
import hashlib, json, os, re

import diffscope, forge
from ws import run

FLAGS = {"match_path": "--match-path", "no_match_path": "--no-match-path", "match_contract": "--match-contract",
         "no_match_contract": "--no-match-contract", "match_test": "--match-test", "no_match_test": "--no-match-test"}
GOOD, BAD = {"PASS"}, {"FAIL", "NOT_RUN"}
CATEGORIES = ("PASS->FAIL", "FAIL->PASS", "FAIL->FAIL", "PASS->PASS", "SKIPPED", "added", "removed")


def filter_args(filt):
    a = []
    for k in sorted(filt or {}):
        if k not in FLAGS:
            raise ValueError(f"unknown test filter key {k!r} (allowed: {', '.join(sorted(FLAGS))})")
        a += [FLAGS[k], str(filt[k])]
    return a


def json_doc(out):
    """The JSON object forge prints on stdout (it may be preceded by compiler progress lines)."""
    s = forge.ANSI.sub("", out or "").strip()
    try:
        return json.loads(s)
    except ValueError:
        pass
    for line in reversed(s.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                continue
    return None


def error_lines(text, n=3):
    t = forge.ANSI.sub("", text or "")
    err = [l.strip() for l in t.splitlines() if re.search(r"\berror\b|Error[:\[ (]|panicked|failed", l, re.I)
           and "warning" not in l.lower()][:n]
    return " | ".join(err)[:400] or t.strip()[-300:]


def clean(reason, path=None):
    """Make a forge failure reason comparable across runs and machines."""
    r = str(reason or "")
    if path:
        for p in {path, path.replace("\\", "/"), path.replace("/", "\\")}:
            r = r.replace(p, "<workspace>")
    r = re.sub(r"<\d+>WSL \(\d+ - Relay\) ERROR: ", "", r)  # Windows' WSL relay prefix carries a process id
    return re.sub(r"\s+", " ", r).strip()[:240]


def _norm(p):
    return p.replace("\\", "/")


def run_suite(path, env=None, forge_bin=None, solc=None, timeout=1800, filt=None, fuzz_seed="0x1"):
    """Returns {ok, reason, tests: {"file:Contract.test": {status, reason}}, seconds, timed_out}."""
    base = [forge_bin or forge.FORGE, "test"] + (["--use", solc] if solc else []) + filter_args(filt)
    rc, out, err, dt1, to = run(base + ["--list", "--json"], cwd=path, timeout=timeout, env=env)
    if to:
        return {"ok": False, "reason": f"timeout after {timeout}s while building/listing the tests", "seconds": round(dt1), "timed_out": True}
    listing = json_doc(out)
    if not isinstance(listing, dict):
        return {"ok": False, "reason": "the test suite does not build: " + error_lines(out + err), "seconds": round(dt1)}
    tests = {}
    for f, contracts in listing.items():
        for c, names in (contracts or {}).items():
            for n in names:
                tests[f"{_norm(f)}:{c}.{n}"] = {"status": "NOT_RUN", "reason": "listed by forge but no result returned"}
    if not tests:
        return {"ok": False, "reason": "no tests found" + (" (check the test filter)" if filt else ""), "seconds": round(dt1)}
    left = max(60, timeout - int(dt1))
    rc, out, err, dt2, to = run(base + ["--json", "--fuzz-seed", str(fuzz_seed)], cwd=path, timeout=left, env=env)
    if to:
        return {"ok": False, "reason": f"timeout after {timeout}s while running the tests", "seconds": round(dt1 + dt2), "timed_out": True}
    data = json_doc(out)
    if not isinstance(data, dict):
        return {"ok": False, "reason": "forge test returned no results: " + error_lines(out + err), "seconds": round(dt1 + dt2)}
    # forge --list also lists tests of abstract base contracts, which forge never runs (their tests run under the
    # concrete subclasses). A listed contract with no suite in the results is dropped and only counted.
    ran = {f"{_norm(k.rsplit(':', 1)[0])}:{k.rsplit(':', 1)[1]}." for k in data}
    unrun = [k for k in tests if not any(k.startswith(p) for p in ran)]
    for k in unrun:
        del tests[k]
    for suite, s in sorted(data.items()):
        f, c = suite.rsplit(":", 1)
        prefix = f"{_norm(f)}:{c}."
        tr = (s or {}).get("test_results") or {}
        su = tr.get("setUp()")
        if su and su.get("status") != "Success":
            why = "setUp failed: " + clean(su.get("reason"), path)
            for k in tests:
                if k.startswith(prefix):
                    tests[k] = {"status": "NOT_RUN", "reason": why}
        for name, r in tr.items():
            if name == "setUp()":
                continue
            st = {"Success": "PASS", "Failure": "FAIL", "Skipped": "SKIP"}.get(r.get("status"), "FAIL")
            tests[prefix + name.split("(")[0]] = {"status": st, "reason": "" if st == "PASS" else clean(r.get("reason"), path)}
    return {"ok": True, "reason": "", "tests": dict(sorted(tests.items())), "listed_not_run": len(unrun), "seconds": round(dt1 + dt2)}


def body_hash(src, contract, name):
    """Hash of a test function's body (comments and whitespace ignored), or None if it is not found."""
    if not src:
        return None
    lines = src.splitlines()
    for kind, c, n, s, e in diffscope.spans(src):
        if kind == "function" and c == contract and n == name:
            text = diffscope._strip("\n".join(lines[s - 1:e]))
            body = text[text.find("{"):] if "{" in text else text
            return hashlib.sha256(re.sub(r"\s+", "", body).encode()).hexdigest()
    return None


def _split(tid):
    f, rest = tid.rsplit(":", 1)
    c, n = rest.split(".", 1)
    return f, c, n


def renames(removed, added, read_a=None, read_b=None):
    """Pair removed with added tests: first same contract and name in another file (moved), then an identical
    body under a new name (renamed). Only unique matches are paired. Returns [(old, new, how)]."""
    pairs, rem, add = [], list(removed), list(added)
    by_cn = {}
    for t in add:
        f, c, n = _split(t)
        by_cn.setdefault((c, n), []).append(t)
    for t in list(rem):
        f, c, n = _split(t)
        cand = by_cn.get((c, n), [])
        if len(cand) == 1 and cand[0] in add and sum(1 for x in rem if _split(x)[1:] == (c, n)) == 1:
            pairs.append((t, cand[0], "moved"))
            rem.remove(t); add.remove(cand[0])
    if read_a and read_b and rem and add:
        ha = {t: body_hash(read_a(_split(t)[0]), *_split(t)[1:]) for t in rem}
        hb = {t: body_hash(read_b(_split(t)[0]), *_split(t)[1:]) for t in add}
        for t in sorted(rem):
            h = ha.get(t)
            if not h:
                continue
            same_a = [x for x in rem if ha.get(x) == h]
            same_b = [x for x in add if hb.get(x) == h]
            if len(same_a) == 1 and len(same_b) == 1:
                pairs.append((t, same_b[0], "renamed"))
                rem.remove(t); add.remove(same_b[0])
    return sorted(pairs)


def category(a, b):
    if a in GOOD and b in GOOD:
        return "PASS->PASS"
    if a in GOOD and b in BAD:
        return "PASS->FAIL"
    if a in BAD and b in GOOD:
        return "FAIL->PASS"
    if a in BAD and b in BAD:
        return "FAIL->FAIL"
    return "SKIPPED"


def diff(a, b, read_a=None, read_b=None):
    """a, b: {test id: {status, reason}} at the audited and fix commits. read_a/read_b(file) return a test
    file's source at that commit (for rename detection). Returns {rows, counts}, sorted, deterministic."""
    ida, idb = set(a), set(b)
    pairs = renames(sorted(ida - idb), sorted(idb - ida), read_a, read_b)
    paired_old, paired_new = {p[0] for p in pairs}, {p[1] for p in pairs}
    rows = []
    for t in sorted(ida & idb):
        rows.append({"test": t, "audited": a[t]["status"], "fix": b[t]["status"], "category": category(a[t]["status"], b[t]["status"]),
                     "reason": b[t]["reason"] if b[t]["status"] != "PASS" else ""})
    for old, new, how in pairs:
        rows.append({"test": new, "was": old, "how": how, "audited": a[old]["status"], "fix": b[new]["status"],
                     "category": category(a[old]["status"], b[new]["status"]), "reason": b[new]["reason"] if b[new]["status"] != "PASS" else ""})
    for t in sorted(ida - idb - paired_old):
        rows.append({"test": t, "audited": a[t]["status"], "fix": None, "category": "removed", "reason": ""})
    for t in sorted(idb - ida - paired_new):
        rows.append({"test": t, "audited": None, "fix": b[t]["status"], "category": "added", "reason": b[t]["reason"] if b[t]["status"] != "PASS" else ""})
    rows.sort(key=lambda r: (CATEGORIES.index(r["category"]), r["test"]))
    counts = {k: sum(1 for r in rows if r["category"] == k) for k in CATEGORIES}
    counts["renamed"] = len(pairs)
    counts["added_failing"] = sum(1 for r in rows if r["category"] == "added" and r["fix"] in BAD)
    counts["total_audited"], counts["total_fix"] = len(a), len(b)
    counts["not_run_audited"] = sum(1 for v in a.values() if v["status"] == "NOT_RUN")
    counts["not_run_fix"] = sum(1 for v in b.values() if v["status"] == "NOT_RUN")
    return {"rows": rows, "counts": counts}
