"""Changed-but-untested lines: `forge coverage --report lcov` at the fix commit, intersected with the lines the
fix added or modified (its scoped diff). Settings that change compilation semantics (--ir-minimum) are used
only when the manifest asks for them, and are then disclosed."""
import os

import forge, testsuite
from ws import run, sh


def parse_lcov(text):
    """{file: {line: hits}} from lcov DA records (max hits when a line appears more than once)."""
    files, cur = {}, None
    for line in text.splitlines():
        if line.startswith("SF:"):
            cur = files.setdefault(line[3:].strip().replace("\\", "/").lstrip("./"), {})
        elif line.startswith("DA:") and cur is not None:
            parts = line[3:].split(",")
            try:
                ln, hits = int(parts[0]), int(float(parts[1]))
            except (ValueError, IndexError):
                continue
            cur[ln] = max(cur.get(ln, 0), hits)
        elif line.startswith("end_of_record"):
            cur = None
    return files


def run_coverage(path, env=None, forge_bin=None, solc=None, timeout=2400, filt=None, fuzz_seed="0x1", ir_minimum=False):
    rep = os.path.join(path, ".fixreview_lcov.info")
    if os.path.exists(rep):
        os.remove(rep)
    cmd = ([forge_bin or forge.FORGE, "coverage", "--report", "lcov", "--report-file", rep, "--fuzz-seed", str(fuzz_seed)]
           + (["--ir-minimum"] if ir_minimum else []) + (["--use", solc] if solc else []) + testsuite.filter_args(filt))
    rc, out, err, dt, to = run(cmd, cwd=path, timeout=timeout, env=env)
    if to:
        return {"ok": False, "reason": f"timeout after {timeout}s", "seconds": round(dt), "timed_out": True}
    if not os.path.exists(rep) or os.path.getsize(rep) == 0:
        return {"ok": False, "reason": "forge coverage produced no report: " + testsuite.error_lines(out + err), "seconds": round(dt)}
    files = parse_lcov(open(rep, encoding="utf8", errors="replace").read())
    return {"ok": True, "reason": "", "files": {f: {str(k): v for k, v in sorted(d.items())} for f, d in sorted(files.items())},
            "tests_failed": rc != 0, "seconds": round(dt)}


def map_lines(lines, hunks):
    """Map line numbers of an older version of a file into a newer one. hunks = `git diff -U0 old new` hunks as
    (old_start, old_count, new_start, new_count). A line inside a region changed again later is dropped."""
    out = {}
    for ln in lines:
        shift, gone = 0, False
        for os_, oc, ns, nc in hunks:
            if oc == 0:
                if ln > os_:
                    shift += nc
            elif ln > os_ + oc - 1:
                shift += nc - oc
            elif ln >= os_:
                gone = True
                break
        if not gone:
            out[ln] = ln + shift
    return out


def git_hunks(clone, a, b, path):
    import re
    rc, out, _ = sh(["git", "-C", clone, "diff", "-U0", "--no-color", a, b, "--", path])
    return [(int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1))
            for m in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", out, re.M)]


def exists_at(clone, rev, path):
    rc, _, _ = sh(["git", "-C", clone, "cat-file", "-e", f"{rev}:{path}"], timeout=60)
    return rc == 0


def changed_lines(diff, clone=None, replay=None):
    """Lines added or modified by the fix (scoped diff A), per Solidity source file, in the coordinates of the
    replay commit (where coverage runs). Returns {file: {"lines": [...], "in_scope": bool, "note": str}}."""
    res = {}
    for f in diff["files"]:
        if f["kind"] != "source" or not f["path"].endswith(".sol") or not f.get("new_ranges"):
            continue
        lines = sorted({ln for a, b in f["new_ranges"] for ln in range(a, b + 1)})
        note = ""
        if clone and replay and replay != diff["head"]:
            if not exists_at(clone, replay, f["path"]):
                res[f["path"]] = {"lines": [], "in_scope": f["in_scope"], "changed": len(lines),
                                  "note": "file not present at the replay commit"}
                continue
            m = map_lines(lines, git_hunks(clone, diff["head"], replay, f["path"]))
            dropped = len(lines) - len(m)
            lines = sorted(m.values())
            if dropped:
                note = f"{dropped} changed line(s) were changed again before the replay commit and are not counted"
        res[f["path"]] = {"lines": lines, "in_scope": f["in_scope"], "changed": len(lines), "note": note}
    return res


def ranges(unc, executable):
    """Group uncovered lines into ranges; two lines join only if no executable line lies between them."""
    out = []
    for ln in sorted(unc):
        if out and not any(str(x) in executable for x in range(out[-1][1] + 1, ln)):
            out[-1][1] = ln
        else:
            out.append([ln, ln])
    return out


def intersect(cov_files, changed):
    """cov_files: {file: {line(str): hits}} at the replay commit; changed: output of changed_lines()."""
    rows, tot = [], {"changed": 0, "executable": 0, "covered": 0, "uncovered": 0, "files_without_data": 0}
    for f in sorted(changed):
        ch = changed[f]
        data = cov_files.get(f)
        row = {"file": f, "in_scope": ch["in_scope"], "changed": ch["changed"], "note": ch.get("note", "")}
        tot["changed"] += ch["changed"]
        if data is None:
            row.update(executable=None, covered=None, uncovered=None, uncovered_ranges=[])
            row["note"] = "; ".join(x for x in (row["note"], "no coverage data for this file (not compiled into any tested contract, or excluded)") if x)
            tot["files_without_data"] += 1
        else:
            exe = [ln for ln in ch["lines"] if str(ln) in data]
            unc = [ln for ln in exe if data[str(ln)] == 0]
            row.update(executable=len(exe), covered=len(exe) - len(unc), uncovered=len(unc), uncovered_ranges=ranges(unc, data))
            tot["executable"] += len(exe); tot["covered"] += len(exe) - len(unc); tot["uncovered"] += len(unc)
        rows.append(row)
    return {"files": rows, "totals": tot}
