"""Fix impact report. For each (audited, fix) commit pair: the project's own test suite at both commits,
diff coverage of the fix's changed lines, the attack-surface diff and the storage-layout diff. Combined with
the PoC replay statuses, scoped-diff flags and Slither delta into one markdown page (impact.md) and one JSON
document (results.json).

Everything is "flagged for review, exploitability not assessed". The report and results.json carry no
timestamps or durations, so the same inputs give byte-identical files; run times go to timings.json.
"""
import os, re

import cache, diffcov, diffscope, fconfig, layout, surface, testsuite
from ws import sh

REV = "flagged for review, exploitability not assessed"
CHECKS = ("tests", "coverage", "surface", "layout")
TITLES = {"tests": "Test-suite diff", "coverage": "Changed-but-untested lines (diff coverage)",
          "surface": "Attack-surface diff", "layout": "Storage-layout diff"}
UNAVAILABLE = {"tests": "TESTS_UNAVAILABLE", "coverage": "COVERAGE_UNAVAILABLE", "surface": "SURFACE_UNAVAILABLE",
               "layout": "LAYOUT_UNAVAILABLE"}
DEFAULTS = {
    "tests": {"enabled": True, "timeout_seconds": 1800, "filter": {}, "fuzz_seed": "0x1"},
    "coverage": {"enabled": True, "timeout_seconds": 2400, "filter": None, "ir_minimum": False},
    "surface": {"enabled": True, "timeout_seconds": 900},
    "layout": {"enabled": True, "timeout_seconds": 900, "all_contracts": False},
}


def settings(manifest):
    """[impact.<check>] tables of the manifest merged over the defaults (all checks on)."""
    imp = manifest.get("impact") or {}
    bad = sorted(set(imp) - set(CHECKS))
    if bad:
        raise ValueError(f"[impact] has unknown table(s) {bad}; allowed: {list(CHECKS)}")
    out = {}
    for c in CHECKS:
        user = imp.get(c) or {}
        bad = sorted(set(user) - set(DEFAULTS[c]))
        if bad:
            raise ValueError(f"[impact.{c}] has unknown key(s) {bad}; allowed: {sorted(DEFAULTS[c])}")
        out[c] = dict(DEFAULTS[c], **user)
    testsuite.filter_args(out["tests"]["filter"])  # validates the keys
    if out["coverage"]["filter"] is None:
        out["coverage"]["filter"] = out["tests"]["filter"]
    testsuite.filter_args(out["coverage"]["filter"])
    out["coverage"]["fuzz_seed"] = out["tests"]["fuzz_seed"]
    return out


def _reader(path):
    def read(f):
        try:
            return open(os.path.join(path, f), encoding="utf8", errors="replace").read()
        except OSError:
            return None
    return read


def _changed_sources(clone, a, b):
    rc, out, _ = sh(["git", "-C", clone, "diff", "--name-only", "--no-color", a, b])
    return sorted({l.strip() for l in out.splitlines() if l.strip().endswith(".sol")
                   and not diffscope.TEST_RE.search(l.strip()) and not diffscope.DEP_RE.search(l.strip())})


def _both(name, ra, rb):
    why = [f"{side}: {r['reason']}" for side, r in (("audited", ra), ("fix", rb)) if not r["ok"]]
    return {"state": UNAVAILABLE[name], "reason": "; ".join(why)}


def run_pair(ctx, a, b, results, spaces, timings):
    """All four checks for one (audited, fix) pair. results: the per-finding records replayed on b."""
    S, use_cache = ctx["settings"], ctx["use_cache"]
    wa, sa, ba, _, fa = spaces[a]
    wb, sb, bb, _, fb = spaces[b]
    pair = {"audited": a, "fix": b, "findings": [r["finding"]["id"] for r in results]}
    blocked = []
    for side, s, bd in (("audited", sa, ba), ("fix", sb, bb)):
        if not s["ok"]:
            blocked.append(f"{side}: setup failed: {s['summary']}")
        elif not bd["ok"]:
            blocked.append(f"{side}: build failed: {bd['summary']}")
    tkey = {"forge": ctx["forge_version"], "solc": ctx["solc"], "env": ctx["env_key"], "ffi": [fa.get("effective"), fb.get("effective")], "trust": ctx["trust"]}
    senv = fconfig.sandbox_env(ctx["benv"])
    T = timings.setdefault(f"{a[:10]}..{b[:10]}", {})

    def unavailable(name):
        return {"state": UNAVAILABLE[name], "reason": "; ".join(blocked)}

    # 1. test-suite diff
    t = S["tests"]
    if not t["enabled"]:
        pair["tests"] = {"state": "DISABLED", "reason": "disabled in the manifest ([impact.tests] enabled = false)"}
    elif blocked:
        pair["tests"] = unavailable("tests")
    else:
        key = dict(tkey, filter=t["filter"], seed=t["fuzz_seed"])
        run = lambda w, ff: cache.cached(w.path, "tests", dict(key, ffi=ff.get("effective")), lambda: testsuite.run_suite(
            w.path, senv, ctx["forge_bin"], ctx["solc"], t["timeout_seconds"], t["filter"], t["fuzz_seed"]), use_cache)
        ra, rb = run(wa, fa), run(wb, fb)
        T["tests"] = {"audited": [ra.get("seconds"), ra["cached"]], "fix": [rb.get("seconds"), rb["cached"]]}
        if ra["ok"] and rb["ok"]:
            pair["tests"] = {"state": "OK", **testsuite.diff(ra["tests"], rb["tests"], _reader(wa.path), _reader(wb.path)),
                             "listed_not_run": [ra.get("listed_not_run", 0), rb.get("listed_not_run", 0)]}
        else:
            pair["tests"] = _both("tests", ra, rb)
    # 2. diff coverage at the fix commit
    c = S["coverage"]
    if not c["enabled"]:
        pair["coverage"] = {"state": "DISABLED", "reason": "disabled in the manifest ([impact.coverage] enabled = false)"}
    elif blocked:
        pair["coverage"] = unavailable("coverage")
    else:
        key = dict(tkey, filter=c["filter"], seed=c["fuzz_seed"], ir_minimum=c["ir_minimum"], ffi=fb.get("effective"))
        rc = cache.cached(wb.path, "coverage", key, lambda: diffcov.run_coverage(
            wb.path, senv, ctx["forge_bin"], ctx["solc"], c["timeout_seconds"], c["filter"], c["fuzz_seed"], c["ir_minimum"]), use_cache)
        T["coverage"] = {"fix": [rc.get("seconds"), rc["cached"]]}
        if rc["ok"]:
            per = {}
            for r in results:
                per[r["finding"]["id"]] = diffcov.intersect(rc["files"], diffcov.changed_lines(r["diff"], ctx["clone"], b))
            pair["coverage"] = {"state": "OK", "tests_failed_during_coverage": rc["tests_failed"], "findings": per}
        else:
            pair["coverage"] = {"state": "COVERAGE_UNAVAILABLE", "reason": "fix: " + rc["reason"]}
    # 3. attack-surface diff (Slither printers)
    u = S["surface"]
    if not u["enabled"]:
        pair["surface"] = {"state": "DISABLED", "reason": "disabled in the manifest ([impact.surface] enabled = false)"}
    elif not ctx["use_slither"]:
        pair["surface"] = {"state": "DISABLED", "reason": "Slither disabled for this run (--no-slither)"}
    elif blocked:
        pair["surface"] = unavailable("surface")
    else:
        key = {"slither": ctx["slither_version"], "printers": surface.PRINTERS, "env": ctx["env_key"]}
        run = lambda w: cache.cached(w.path, "surface", key, lambda: surface.run(w.path, u["timeout_seconds"], ctx["benv"]), use_cache)
        xa, xb = run(wa), run(wb)
        T["surface"] = {"audited": [xa.get("seconds"), xa["cached"]], "fix": [xb.get("seconds"), xb["cached"]]}
        if xa["ok"] and xb["ok"]:
            scopes = [(r["finding"]["id"], r["finding"].get("scope_files", []), r["finding"].get("scope_functions", [])) for r in results]
            ch = surface.map_to_findings(surface.diff(xa, xb), scopes)
            pair["surface"] = {"state": "OK", "changes": ch, "warnings": sorted(set(xa.get("warnings", []) + xb.get("warnings", [])))}
        else:
            pair["surface"] = _both("surface", xa, xb)
    # 4. storage-layout diff
    y = S["layout"]
    if not y["enabled"]:
        pair["layout"] = {"state": "DISABLED", "reason": "disabled in the manifest ([impact.layout] enabled = false)"}
    elif blocked:
        pair["layout"] = unavailable("layout")
    else:
        changed = _changed_sources(ctx["clone"], a, b)
        arts_a = layout.artifacts(wa.path, (fa.get("config") or {}).get("out") or "out")
        arts_b = layout.artifacts(wb.path, (fb.get("config") or {}).get("out") or "out")
        targets = sorted(set(layout.candidates(arts_a, changed, y["all_contracts"])) | set(layout.candidates(arts_b, changed, y["all_contracts"])))
        key = dict(tkey, ffi=None)
        insp = lambda w, tg: cache.cached(w.path, "layout_" + re.sub(r"[^\w.-]", "_", tg)[-120:], key, lambda: layout.inspect(
            w.path, tg, ctx["benv"], ctx["forge_bin"], ctx["solc"], y["timeout_seconds"]), use_cache)
        rows, secs, failed = [], [0, 0], 0
        for tg in targets:
            if tg not in arts_b:
                rows.append({"contract": tg, "state": "REMOVED", "reason": "not built at the fix commit", "changes": []})
                continue
            if tg not in arts_a:
                rows.append({"contract": tg, "state": "NEW", "reason": "not present at the audited commit", "changes": [],
                             "upgradeable": layout.upgrade_markers(arts_b[tg]["sources"])})
                continue
            ia, ib = insp(wa, tg), insp(wb, tg)
            secs[0] += ia.get("seconds") or 0; secs[1] += ib.get("seconds") or 0
            if not (ia["ok"] and ib["ok"]):
                failed += 1
                rows.append({"contract": tg, **_both("layout", ia, ib), "changes": []})
                continue
            if not ia["rows"] and not ib["rows"]:
                continue  # no storage at either commit (e.g. a library)
            rows.append({"contract": tg, "state": "OK", "variables": len(ib["rows"]),
                         "upgradeable": layout.upgrade_markers(arts_b[tg]["sources"], ib["rows"]),
                         "changes": layout.diff(ia["rows"], ib["rows"])})
        T["layout"] = {"audited": [secs[0], None], "fix": [secs[1], None], "contracts": len(targets)}
        if targets and failed == len(targets):
            pair["layout"] = {"state": "LAYOUT_UNAVAILABLE", "reason": rows[0]["reason"] if rows else "forge inspect failed", "contracts": rows}
        else:
            pair["layout"] = {"state": "OK", "changed_files": changed, "contracts": rows,
                              "note": "" if changed else "no Solidity source file changed between the two commits"}
    return pair


def summarize(pairs, results):
    s = {}
    ok = [p for p in pairs if p["tests"]["state"] == "OK"]
    keys = ("PASS->FAIL", "FAIL->PASS", "FAIL->FAIL", "PASS->PASS", "SKIPPED", "added", "added_failing", "removed", "renamed")
    s["tests"] = {"pairs": len(pairs), "pairs_ok": len(ok), "unavailable": sum(1 for p in pairs if p["tests"]["state"] == UNAVAILABLE["tests"]),
                  **{k: sum(p["tests"]["counts"][k] for p in ok) for k in keys}}
    cov = {"changed": 0, "executable": 0, "covered": 0, "uncovered": 0, "uncovered_ranges": 0}
    for p in pairs:
        if p["coverage"]["state"] == "OK":
            for fid, x in p["coverage"]["findings"].items():
                for k in ("changed", "executable", "covered", "uncovered"):
                    cov[k] += x["totals"][k]
                cov["uncovered_ranges"] += sum(len(f["uncovered_ranges"]) for f in x["files"])
    s["coverage"] = {"pairs_ok": sum(1 for p in pairs if p["coverage"]["state"] == "OK"),
                     "unavailable": sum(1 for p in pairs if p["coverage"]["state"] == UNAVAILABLE["coverage"]), **cov}
    ch = [c for p in pairs if p["surface"]["state"] == "OK" for c in p["surface"]["changes"]]
    s["surface"] = {"pairs_ok": sum(1 for p in pairs if p["surface"]["state"] == "OK"),
                    "unavailable": sum(1 for p in pairs if p["surface"]["state"] == UNAVAILABLE["surface"]),
                    "changes": len(ch), "in_finding_scope": sum(1 for c in ch if c["findings"]),
                    "outside_finding_scope": sum(1 for c in ch if not c["findings"]),
                    "access_control_related": sum(1 for c in ch if c["access_control"])}
    lc = [r for p in pairs if p["layout"]["state"] == "OK" for r in p["layout"]["contracts"]]
    flagged = [r for r in lc if any(c["change"] != "appended" for c in r.get("changes", []))]
    s["layout"] = {"pairs_ok": sum(1 for p in pairs if p["layout"]["state"] == "OK"),
                   "unavailable": sum(1 for p in pairs if p["layout"]["state"] == UNAVAILABLE["layout"]),
                   "contracts_compared": sum(1 for r in lc if r["state"] == "OK"),
                   "contracts_unavailable": sum(1 for r in lc if r["state"] == UNAVAILABLE["layout"]),
                   "contracts_with_flagged_changes": len(flagged),
                   "flagged_changes": sum(1 for r in flagged for c in r["changes"] if c["change"] != "appended"),
                   "appended_only": sum(1 for r in lc if r.get("changes") and r not in flagged)}
    st = {}
    for r in results:
        k = "not evaluated (no PoC)" if r.get("no_poc") else r["status"]
        st[k] = st.get(k, 0) + 1
    s["poc"] = dict(sorted(st.items()))
    s["flags"] = sum(len(r["diff"]["flags"]) for r in results)
    seen, intro, gone = set(), 0, 0
    for r in results:
        sd = r.get("slither") or {}
        if sd.get("ok") and (r["audited"], r["replay"]) not in seen:
            seen.add((r["audited"], r["replay"]))
            intro += len(sd["introduced"]); gone += len(sd["removed"])
    s["slither"] = {"pairs": len(seen), "introduced": intro, "removed": gone}
    return s


def build(ctx, results, spaces, timings):
    """Run the checks for every distinct (audited, fix) pair and return the impact document (deterministic)."""
    by_pair = {}
    for r in results:
        by_pair.setdefault((r["audited"], r["replay"]), []).append(r)
    pairs = []
    for (a, b) in sorted(by_pair, key=lambda k: (min(results.index(r) for r in by_pair[k]), k)):
        print(f"[impact] {a[:10]}..{b[:10]} ({', '.join(r['finding']['id'] for r in by_pair[(a, b)])})", flush=True)
        p = run_pair(ctx, a, b, by_pair[(a, b)], spaces, timings)
        print("  " + "  ".join(f"{c}={p[c]['state']}" for c in CHECKS), flush=True)
        pairs.append(p)
    commits = {}
    for sha, (w, s, bd, _, ff) in sorted(spaces.items()):
        commits[sha] = {"forge_config": ff.get("config"), "ffi": ff.get("note")}
    doc = {"settings": ctx["settings"], "toolchain": ctx["toolchain"], "overrides": overrides(ctx, spaces),
           "commits": commits, "pairs": pairs, "summary": summarize(pairs, results)}
    return doc


def overrides(ctx, spaces):
    o = sorted({ff.get("note") for (_, _, _, _, ff) in spaces.values() if ff.get("note")})
    o.append(fconfig.NETWORK_NOTE)
    o.append(f"Fuzz seed fixed to {ctx['settings']['tests']['fuzz_seed']} for the test suite and coverage (repeatable fuzz and invariant runs).")
    if ctx["solc"]:
        o.append(f"solc override: --use {ctx['solc']} for every forge command.")
    if ctx["forge_pin"]:
        o.append("Pinned Foundry binary from the manifest (forge = ...).")
    env = {k: v for k, v in sorted(ctx["benv"].items()) if k != "PATH"}
    if env:
        o.append("Build environment from the manifest: " + ", ".join(f"{k}={v}" for k, v in env.items()) + ".")
    if ctx["settings"]["coverage"]["ir_minimum"]:
        o.append("Coverage used --ir-minimum (manifest [impact.coverage] ir_minimum = true). This changes how the code is compiled "
                 "for coverage; line mapping can be less precise.")
    t = ctx["settings"]["tests"]["filter"]
    if t:
        o.append("Test filter: " + ", ".join(f"{k} = {v}" for k, v in sorted(t.items())) + ".")
    return o


# ---------------------------------------------------------------------------------------------- markdown


def _c(s):
    return "`" + str(s).replace("`", "'").replace("|", "\\|") + "`"


def _t(s, n=200):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return (s[:n] + "...") if len(s) > n else s.replace("|", "\\|")


def _short(sha):
    return sha[:10]


def _ranges(rs):
    return ", ".join(f"{a}" if a == b else f"{a}-{b}" for a, b in rs)


def render(project, doc, results):
    s = doc["summary"]
    L = [f"# Fix impact report: {project}", "",
         f"Everything in this report is {REV}. It describes what changed between the audited commit and each fix commit, "
         "beyond the findings. It is evidence for the auditor, not a verdict on any fix.", ""]
    st = s["tests"]
    cov = s["coverage"]
    su = s["surface"]
    la = s["layout"]
    na = lambda d, key="unavailable": f" ({d[key]} commit pair(s) unavailable)" if d.get(key) else ""
    L += ["## Summary", "", "| Check | Result |", "|---|---|",
          f"| Test-suite diff | **{st['PASS->FAIL']} newly failing**, {st['FAIL->PASS']} newly passing, {st['FAIL->FAIL']} failing at both, "
          f"{st['added']} added (**{st['added_failing']} of them failing at the fix commit**), {st['removed']} removed, {st['renamed']} renamed or moved; "
          f"{st['pairs_ok']} of {st['pairs']} commit pair(s) compared{na(st)} |",
          f"| Diff coverage | {cov['changed']} changed line(s), {cov['executable']} executable, {cov['covered']} covered, "
          f"**{cov['uncovered']} uncovered** in {cov['uncovered_ranges']} range(s){na(cov)} |",
          f"| Attack surface | {su['changes']} change(s): {su['in_finding_scope']} in a finding's scope, {su['outside_finding_scope']} outside finding scope, "
          f"{su['access_control_related']} involving access-control-like modifiers{na(su)} |",
          f"| Storage layout | {la['contracts_compared']} contract(s) compared; {la['contracts_with_flagged_changes']} with flagged changes "
          f"({la['flagged_changes']} change(s)), {la['appended_only']} with appended variables only{na(la)} |",
          f"| PoC replay | " + (", ".join(f"{v} {k}" for k, v in s["poc"].items()) or "none") + " |",
          f"| Scoped-diff flags | {s['flags']} |",
          f"| Slither delta | {s['slither']['introduced']} introduced, {s['slither']['removed']} no longer reported ({s['slither']['pairs']} commit pair(s)) |",
          ""]
    L += ["## Toolchain and overrides", "", f"- Toolchain: {doc['toolchain']['line']}"]
    L += [f"- {x}" for x in doc["overrides"]]
    L += ["", "Effective Foundry settings per commit (`forge config`):", "",
          "| Commit | solc | EVM | via-IR | optimizer | isolate | ffi |", "|---|---|---|---|---|---|---|"]
    for sha, cm in doc["commits"].items():
        fc = cm["forge_config"] or {}
        L.append(f"| {_c(_short(sha))} | {fc.get('solc') or 'auto'} | {fc.get('evm_version')} | {fc.get('via_ir')} | {fc.get('optimizer')} | "
                 f"{fc.get('isolate')} | {fc.get('ffi')} |")
    L += ["", "## Commit pairs", "", "| Pair | Audited | Fix (replay) | Findings |", "|---|---|---|---|"]
    for i, p in enumerate(doc["pairs"], 1):
        L.append(f"| P{i} | {_c(_short(p['audited']))} | {_c(_short(p['fix']))} | {', '.join(p['findings'])} |")
    # 1 tests
    L += ["", f"## 1. Test-suite diff ({REV})", "",
          "The project's own `forge test` at the audited commit and at the fix commit. NOT_RUN means the test's contract "
          "failed in setUp, so the test itself never ran; it counts as failing. TESTS_UNAVAILABLE is never a pass."]
    for i, p in enumerate(doc["pairs"], 1):
        t = p["tests"]
        L += ["", f"### P{i}: {_c(_short(p['audited']))} -> {_c(_short(p['fix']))}", ""]
        if t["state"] != "OK":
            L.append(f"**{t['state']}**: {_t(t['reason'], 400)}")
            continue
        k = t["counts"]
        lnr = t.get("listed_not_run") or [0, 0]
        L += [f"Tests: {k['total_audited']} at audited ({k['not_run_audited']} NOT_RUN), {k['total_fix']} at fix ({k['not_run_fix']} NOT_RUN)."
              + (f" Not counted: {lnr[0]} / {lnr[1]} tests that forge lists in abstract base contracts but runs only through their subclasses." if any(lnr) else ""),
              "An added test that fails at the fix commit is worth a look: it is often the fix's own regression test.", "",
              "| PASS->FAIL (newly failing) | FAIL->PASS | FAIL->FAIL | PASS->PASS | skipped | added | removed | renamed or moved |",
              "|---|---|---|---|---|---|---|---|",
              f"| **{k['PASS->FAIL']}** | {k['FAIL->PASS']} | {k['FAIL->FAIL']} | {k['PASS->PASS']} | {k['SKIPPED']} | {k['added']} ({k['added_failing']} failing) | {k['removed']} | {k['renamed']} |"]
        show = [r for r in t["rows"] if r["category"] in ("PASS->FAIL", "FAIL->PASS", "added", "removed") or r.get("was")]
        if show:
            L += ["", "| Test | Audited | Fix | Category | Reason at fix |", "|---|---|---|---|---|"]
            for r in show[:60]:
                name = _c(r["test"]) + (f" (was {_c(r['was'])}, {r['how']})" if r.get("was") else "")
                L.append(f"| {name} | {r['audited'] or '-'} | {r['fix'] or '-'} | {r['category']} | {_t(r['reason'], 160)} |")
            if len(show) > 60:
                L.append(f"| ... {len(show) - 60} more rows in results.json | | | | |")
        ff = [r for r in t["rows"] if r["category"] == "FAIL->FAIL"]
        if ff:
            groups = {}
            for r in ff:
                groups.setdefault(r["reason"] or "(no reason)", []).append(r["test"])
            L += ["", "Failing at both commits, grouped by the reason at the fix commit:", ""]
            for why, ts in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:8]:
                L.append(f"- {len(ts)} test(s): {_t(why, 200)}")
            if len(groups) > 8:
                L.append(f"- ... {len(groups) - 8} more reasons (see results.json)")
    # 2 coverage
    L += ["", f"## 2. Changed-but-untested lines ({REV})", "",
          "`forge coverage --report lcov` at the fix commit, intersected with the lines each fix added or changed (scoped diff A). "
          "Uncovered = no test executes the line. A line is executable when lcov reports it."]
    for i, p in enumerate(doc["pairs"], 1):
        c = p["coverage"]
        L += ["", f"### P{i}: fix commit {_c(_short(p['fix']))}", ""]
        if c["state"] != "OK":
            L.append(f"**{c['state']}**: {_t(c['reason'], 400)}")
            continue
        if c.get("tests_failed_during_coverage"):
            L += ["Some tests failed during the coverage run, so lines they would reach may show as uncovered.", ""]
        L += ["| Finding | File | In scope | Changed | Executable | Covered | Uncovered lines (new code no test executes) |", "|---|---|---|---|---|---|---|"]
        for fid, x in c["findings"].items():
            if not x["files"]:
                L.append(f"| {fid} | (no Solidity source lines changed) | | | | | |")
            for f in x["files"]:
                unc = _ranges(f["uncovered_ranges"]) if f["uncovered_ranges"] else ("-" if f["executable"] is not None else "n/a")
                note = f" ({_t(f['note'], 120)})" if f["note"] else ""
                L.append(f"| {fid} | {_c(f['file'])} | {'yes' if f['in_scope'] else 'no'} | {f['changed']} | "
                         f"{f['executable'] if f['executable'] is not None else 'n/a'} | {f['covered'] if f['covered'] is not None else 'n/a'} | {unc}{note} |")
    # 3 surface
    L += ["", f"## 3. Attack-surface diff ({REV})", "",
          "From Slither printers at both commits: externally callable functions of the most-derived source contracts, their direct "
          "modifiers, direct external and low-level calls, delegatecall, selfdestruct and payable. Each change is mapped to the findings "
          "whose declared scope (files and functions) covers it; otherwise it is marked outside finding scope. "
          "Access-control-like modifiers (only*, auth*, *Owner*, *Role*, *Admin*, ...) are marked AC."]
    for i, p in enumerate(doc["pairs"], 1):
        u = p["surface"]
        L += ["", f"### P{i}: {_c(_short(p['audited']))} -> {_c(_short(p['fix']))}", ""]
        if u["state"] != "OK":
            L.append(f"**{u['state']}**: {_t(u['reason'], 400)}")
            continue
        if not u["changes"]:
            L.append("No change in the compared attack surface.")
        else:
            L += ["| Change | Function | Detail | Contracts | Mapped to |", "|---|---|---|---|---|"]
            for x in u["changes"][:80]:
                fn = f"{x['contract']}.{x['function']}" if x["function"] else x["contract"]
                L.append(f"| {x['change']}{' (AC)' if x['access_control'] else ''} | {_c(fn)} | {_t(x['detail'], 140)} | "
                         f"{', '.join(x['contracts'][:6])}{' ...' if len(x['contracts']) > 6 else ''} | "
                         f"{', '.join(x['findings']) if x['findings'] else 'outside finding scope'} |")
            if len(u["changes"]) > 80:
                L.append(f"| ... {len(u['changes']) - 80} more in results.json | | | | |")
        for w in u.get("warnings", []):
            L.append(f"- Parser note: {_t(w)}")
    # 4 layout
    L += ["", f"## 4. Storage-layout diff ({REV}; relevant mainly for upgradeable contracts)", "",
          "`forge inspect <contract> storageLayout` at both commits, for deployable source contracts that compile a changed Solidity file. "
          "Flags removed variables, inserted-before-existing variables, shifted or reordered slots, type changes and storage-gap changes. "
          "Appended variables are listed but not counted as flagged. Upgradeable markers come from the contract's compiled sources."]
    for i, p in enumerate(doc["pairs"], 1):
        y = p["layout"]
        L += ["", f"### P{i}: {_c(_short(p['audited']))} -> {_c(_short(p['fix']))}", ""]
        if y["state"] != "OK":
            L.append(f"**{y['state']}**: {_t(y['reason'], 400)}")
            continue
        if y.get("note"):
            L.append(y["note"] + ".")
        L += [f"Contracts compared: {sum(1 for r in y['contracts'] if r['state'] == 'OK')}."]
        rows = [r for r in y["contracts"] if r["state"] != "OK" or r["changes"]]
        if rows:
            L += ["", "| Contract | Upgradeable markers | Change | Variable | Detail |", "|---|---|---|---|---|"]
            for r in rows:
                mk = ", ".join(r.get("upgradeable") or []) or "none detected"
                if r["state"] != "OK":
                    L.append(f"| {_c(r['contract'])} | {mk} | {r['state']} | | {_t(r.get('reason'), 160)} |")
                for x in r["changes"]:
                    L.append(f"| {_c(r['contract'])} | {mk} | {x['change']} | {_c(x['variable'])} | {_t(x['detail'], 160)} |")
        elif y["contracts"]:
            L.append("No storage-layout change in the compared contracts.")
    # existing evidence
    L += ["", "## 5. PoC replay (existing check)", "", "| Finding | Severity | Replay status | Reason |", "|---|---|---|---|"]
    for r in results:
        stt = "not evaluated (no PoC)" if r.get("no_poc") else r["status"]
        L.append(f"| [{r['finding']['id']}]({r['finding']['id']}.md) | {r['finding'].get('severity', '')} | {stt} | {_t(r['status_reason'], 160)} |")
    L += ["", f"## 6. Scoped-diff flags (existing check; {REV})", ""]
    any_flag = False
    for r in results:
        for a, b, c in r["diff"]["flags"][:20]:
            any_flag = True
            L.append(f"- {r['finding']['id']}: {a}: {_c(b)}")
        if len(r["diff"]["flags"]) > 20:
            L.append(f"- {r['finding']['id']}: ... {len(r['diff']['flags']) - 20} more (see {r['finding']['id']}.md)")
    if not any_flag:
        L.append("- none")
    L += ["", f"## 7. Slither delta (existing check; heuristic; {REV})", "", "| Commit pair | At audited | At fix | Introduced | No longer reported |", "|---|---|---|---|---|"]
    seen = set()
    for r in results:
        k = (r["audited"], r["replay"])
        if k in seen:
            continue
        seen.add(k)
        sd = r.get("slither")
        if not sd:
            L.append(f"| {_c(_short(k[0]))}..{_c(_short(k[1]))} | not run | | | |")
        elif not sd.get("ok"):
            L.append(f"| {_c(_short(k[0]))}..{_c(_short(k[1]))} | did not complete: {_t(sd.get('error'), 100)} | | | |")
        else:
            intro = "; ".join(f"{x['check']}" for x in sd["introduced"][:6]) or "-"
            gone = "; ".join(f"{x['check']}" for x in sd["removed"][:6]) or "-"
            L.append(f"| {_c(_short(k[0]))}..{_c(_short(k[1]))} | {sd['base_count']} | {sd['head_count']} | {len(sd['introduced'])}: {intro} | {len(sd['removed'])}: {gone} |")
    L += ["", "## Limits", "",
          f"- Every item above is {REV}. None of it says that a fix is right or wrong, or that anything was missed.",
          "- Test-suite diff: only the project's own tests, with ffi off and no network unless the manifest allows ffi. Tests that need ffi or a fork fail at both commits. Rename detection is limited to identical bodies or same name in another file.",
          "- Diff coverage: line coverage from forge's lcov report; a covered line was executed, not necessarily checked by an assertion. Lines changed again before the replay commit are not counted.",
          "- Attack surface: direct modifiers and direct calls only (not through internal helpers); access control done inside a function body is not seen; library and interface calls are listed as written. Functions overridden in a contract are merged with the version they override.",
          "- Storage layout: compares compiler layouts only. It does not know which contracts are deployed behind a proxy, and namespaced storage is compared only where the compiler reports it.",
          "- PoC replay: MITIGATED means this PoC no longer succeeds; other exploit paths are not tested.", ""]
    return "\n".join(L) + "\n"


VOLATILE = ("seconds", "generated", "cached", "duration")


def strip_volatile(x):
    """Remove run-dependent fields (timings, timestamps, cache hits) so results.json is deterministic."""
    if isinstance(x, dict):
        return {k: strip_volatile(v) for k, v in x.items() if k not in VOLATILE}
    if isinstance(x, list):
        return [strip_volatile(v) for v in x]
    return x
