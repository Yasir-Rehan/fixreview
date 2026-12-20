"""Markdown evidence packs."""
from status import STATUSES, PASSING

REV = "for review, exploitability not assessed"


def _code(s):
    return "`" + str(s).replace("`", "'") + "`"


def finding_md(r):
    f, st = r["finding"], r["status"]
    L = [f"# {f['id']}: {f.get('title', '')}", "",
         f"**Replay status: {st}** {'(pass)' if st in PASSING else '(needs attention)'}", "",
         f"> {STATUSES.get(st, '')}", "", f"Reason: {r['status_reason']}", ""]
    if r.get("no_poc"):
        L[2] = "**Replay status: not evaluated (no PoC supplied)**"
        L[4] = "> No PoC was supplied for this finding, so only the build, diff and Slither evidence below applies."
    disc = list(r.get("disclosures") or [])
    if r.get("ffi"):
        disc.append(r["ffi"])
    if disc:
        L += ["## Disclosures", ""] + [f"- {x}" for x in disc] + [""]
    L += ["## Inputs", "", "| | |", "|---|---|",
          f"| Project | {r['project']} |", f"| Severity (report) | {f.get('severity', '')} |",
          f"| Audited commit | {_code(r['audited'])} |", f"| Replay (fix) commit | {_code(r['replay'])} |",
          f"| Diff A (this fix's own change) | {_code(r['diff']['base'][:10])}..{_code(r['diff']['head'][:10])} |",
          *([f"| Diff B (audited to fix commit range) | {_code(r['range_diff']['base'][:10])}..{_code(r['range_diff']['head'][:10])} |"] if r.get("range_diff") else []),
          f"| Build overrides (disclosed) | {', '.join(f'{a}={b}' for a, b in (r.get('build_env') or {}).items() if a != 'PATH') or 'none'} |",
          f"| Toolchain | {r['tools']} |",
          f"| Declared scope files | {', '.join(f.get('scope_files', [])) or '(none)'} |",
          f"| Declared scope functions | {', '.join(f.get('scope_functions', [])) or '(not declared)'} |"]
    if f.get("poc"):
        L += [f"| PoC | {_code(f['poc'])} (sha256 {r['poc_sha256'][:12]}), test {_code(f.get('poc_test', 'test_exploit'))} |",
              f"| Expected mitigation reverts | {', '.join(f.get('mitigation_reverts', [])) or '(none)'} |"]
        if r.get("poc_fix_variant"):
            L += [f"| PoC variant used on fix commit | {_code(r['poc_fix_variant'])} (adapted by the PoC author; disclosed) |"]
    L += ["", "## Build", "", "| Commit | Setup | Build |", "|---|---|---|"]
    for side in ("audited", "fix"):
        L.append(f"| {side} | {r['setup'][side]['summary']} | {'ok' if r['builds'][side]['ok'] else 'FAILED'} ({r['builds'][side]['seconds']} s) {'' if r['builds'][side]['ok'] else r['builds'][side]['summary']} |")
    if f.get("poc") and not r.get("no_poc"):
        L += ["", "## PoC replay", "", "| Commit | Result | Reason |", "|---|---|---|"]
        for side, k in (("audited", "base"), ("fix", "fix")):
            x = r.get(k) or {}
            why = x.get("reason") if x.get("reason") not in (None, "None", "") else "; ".join(map(str, x.get("logs") or []))
            L.append(f"| {side} | {x.get('result', '-')} | {str(why)[:250].replace('|', '/')} |")
    def diff_section(d, title, note, max_rows=60):
        out = ["", f"## {title}", "", note, "", "| File | Kind | In scope | +/- | Functions changed |", "|---|---|---|---|---|"]
        rows = [x for x in d["files"] if x["kind"] != "test"]
        for x in rows[:max_rows]:
            out.append(f"| {x['path']} | {x['kind']} | {'yes' if x['in_scope'] else 'no'} | {x.get('added', '')}/{x.get('removed', '')} | {', '.join(x['functions'])} |")
        if len(rows) > max_rows:
            out.append(f"| ... {len(rows) - max_rows} more non-test files | | | | |")
        out += ["", f"**Flags ({REV})**", ""]
        fl = d["flags"]
        out += [f"- {a}: {_code(b)}: {c}" for a, b, c in fl[:max_rows]] or ["- none"]
        if len(fl) > max_rows:
            out.append(f"- ... {len(fl) - max_rows} more flags (see results.json)")
        if d["tests_changed"]:
            out += ["", f"Test files changed: {len(d['tests_changed'])} (" + ", ".join(_code(t) for t in d["tests_changed"][:8]) + (", ..." if len(d["tests_changed"]) > 8 else "") + ")"]
        return out
    L += diff_section(r["diff"], "Scoped diff A: this fix's own change",
                      f"{_code(r['diff']['base'][:10])}..{_code(r['diff']['head'][:10])}: the change the fix commit itself introduces (for a squash-merged PR: its parent to the squash commit).")
    if r.get("range_diff"):
        L += diff_section(r["range_diff"], "Scoped diff B: audited commit to fix commit (range)",
                          f"{_code(r['range_diff']['base'][:10])}..{_code(r['range_diff']['head'][:10])}: everything that changed between the audited commit and the fix commit, "
                          "including other PRs merged in between. Use diff A to attribute changes to this fix.", max_rows=25)
    sd = r.get("slither")
    L += ["", f"## Slither delta (audited to fix commit range; heuristic; {REV})", "", "Excludes informational and optimization detectors; lib/, test/ and script/ filtered. The target repo's own Slither triage file (slither.db.json), if any, is ignored.", ""]
    if sd is None:
        L.append("Not run.")
    elif not sd["ok"]:
        L.append("Slither did not complete: " + str(sd.get("error"))[:300])
    else:
        L.append(f"Detector results: {sd['base_count']} at audited, {sd['head_count']} at fix. Introduced: {len(sd['introduced'])}. Removed: {len(sd['removed'])}.")
        for k, lab in (("introduced", "Introduced by the fix range"), ("removed", "No longer reported")):
            if sd[k]:
                L += ["", f"**{lab}**", ""] + [f"- [{x['impact']}/{x['confidence']}] {x['check']}: {x['description'][:220]}" for x in sd[k][:15]]
    L += ["", "## Reference (not used by the engine)", "",
          f"Fix status published in the audit report: **{f.get('reference_status', 'n/a')}**. Shown for dev-set evaluation only.", "",
          "## Limits", "",
          "- This is evidence, not a verdict. The auditor decides fixed / partially fixed / not fixed.",
          f"- Every flag and Slither item is {REV}. None of them implies a missed issue.",
          "- A MITIGATED result means this PoC no longer succeeds; other exploit paths are not tested.",
          "- Slither results are heuristic; the delta covers the whole audited-to-fix range, use the scoped diff for attribution.",
          "", f"Tools: {r['tools']}. Generated {r['generated']}."]
    return "\n".join(L) + "\n"


def index_md(project, results, with_impact=False):
    L = [f"# Fix-review evidence: {project}", ""]
    if with_impact:
        L += ["Fix impact report (test-suite diff, diff coverage, attack-surface and storage-layout diffs): [impact.md](impact.md)", ""]
    L += ["| Finding | Severity | Replay status | Reference status | Flags | Slither introduced |", "|---|---|---|---|---|---|"]
    for r in results:
        st = "not evaluated (no PoC)" if r.get("no_poc") else r["status"]
        sd = r.get("slither") or {}
        L.append(f"| [{r['finding']['id']}]({r['finding']['id']}.md) | {r['finding'].get('severity', '')} | {st} | {r['finding'].get('reference_status', '')} | "
                 f"{len(r['diff']['flags'])} | {len(sd.get('introduced', [])) if sd.get('ok') else '-'} |")
    L += ["", f"Only MITIGATED passes. Every other status, and every flag, is a pointer {REV}; it is not a verdict and does not imply a missed issue."]
    return "\n".join(L) + "\n"
