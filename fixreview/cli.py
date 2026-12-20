"""fixreview CLI: deterministic, local fix-review evidence.

  python -I fixreview/cli.py run <manifest.toml> [--finding ID ...] [--no-slither] [--no-impact] [--no-cache] [--out DIR]

Per finding: workspace setup + build at audited and fix commit, PoC baseline on audited, replay on
fix, replay status, scoped diff with unrelated-change flags, Slither delta, markdown evidence pack.
Per (audited, fix) commit pair, the fix impact report: the project's own test suite at both commits,
diff coverage of the changed lines, attack-surface diff and storage-layout diff (impact.md, results.json).
No network calls except git/submodule/package fetches needed to build the client's own repo; the test
suite and coverage run with the network blocked. FFI is off unless the manifest sets allow_ffi = true.
No LLM calls. No telemetry.
"""
import sys

if sys.version_info < (3, 11):
    sys.exit(f"fixreview needs Python 3.11 or newer (this is {sys.version.split()[0]}).")
import argparse, datetime, json, os, platform, shutil, tomllib  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diffscope, fconfig, forge, impact, pack, slitherdelta, status  # noqa: E402
from ws import Workspace, parent, resolve, sh  # noqa: E402

VERSION = "0.2.1"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("FIXREVIEW_CLONES", os.path.join(REPO, "clones"))


def stop(msg):
    sys.exit("fixreview: " + msg)


def found(tool):
    return bool(tool) and (os.path.isfile(tool) or shutil.which(tool) is not None)


def tool_problems(use_slither=True, forge_bin=None):
    """What is missing, each with how to fix it."""
    bad = []
    if not found("git"):
        bad.append("git was not found on PATH. Install it from https://git-scm.com/downloads")
    if not found(forge_bin or forge.FORGE):
        bad.append(f"forge was not found (looked for {forge_bin or forge.FORGE} and on PATH). "
                   "Install Foundry: https://getfoundry.sh")
    if use_slither and not slitherdelta.installed():
        bad.append("Slither (optional) was not found. Install it as the README shows, or add --no-slither to run without it")
    return bad


def toolchain(forge_bin=None, solc=None, use_slither=True):
    rc, out, _ = sh([forge_bin or forge.FORGE, "--version"])
    fv = out.splitlines()[0].replace("forge Version: ", "").strip() if rc == 0 and out.strip() else "?"
    sv = "not used"
    if use_slither:
        rc, out, _ = sh([slitherdelta.SLITHER, "--version"])
        sv = out.strip().splitlines()[-1] if rc == 0 and out.strip() else "n/a"
    py = platform.python_version()
    line = (f"fixreview {VERSION}, forge {fv}, slither {sv}, Python {py}, {platform.system()} {platform.machine()}"
            + (f" (pinned Foundry: {os.path.basename(os.path.dirname(os.path.dirname(forge_bin)))})" if forge_bin else "")
            + (f"; solc override --use {solc}" if solc else ""))
    return {"fixreview": VERSION, "forge": fv, "slither": sv, "python": py, "platform": f"{platform.system()} {platform.machine()}",
            "solc_override": solc, "line": line}


def run_manifest(path, only=None, use_slither=True, out_dir=None, use_impact=True, use_cache=True):
    try:
        m = tomllib.load(open(path, "rb"))
    except FileNotFoundError:
        stop(f"manifest not found: {path}")
    except tomllib.TOMLDecodeError as e:
        stop(f"{path} is not valid TOML: {e}")
    P = m.get("project") or {}
    missing = [f"[project] {k}" for k in ("name", "clone", "audited") if not P.get(k)]
    missing += [f"[[finding]] #{i} {k}" for i, f in enumerate(m.get("finding") or [], 1) for k in ("id", "fix") if not f.get(k)]
    if missing or not m.get("finding"):
        stop(f"{path} is missing: " + ", ".join(missing or ["at least one [[finding]]"]))
    unknown = sorted(set(only or []) - {f["id"] for f in m["finding"]})
    if unknown:
        stop(f"no finding called {', '.join(unknown)}. This manifest has: {', '.join(f['id'] for f in m['finding'])}")
    imp_settings = impact.settings(m)  # fail early on a bad [impact] table
    mdir = os.path.dirname(os.path.abspath(path))
    clone = os.path.expandvars(P["clone"])
    if not os.path.isdir(clone):
        stop(f"the target repo is not at {clone}\nClone it first:\n  git clone {P.get('repo', '<repo url>')} \"{clone}\"")
    for f in m["finding"]:
        for k in ("poc", "poc_fix"):
            if f.get(k) and not os.path.isfile(os.path.join(mdir, f[k])):
                stop(f"{f['id']}: {k} file not found: {os.path.join(mdir, f[k])}")
    ws_root = os.path.expandvars(P.get("workspace_root", os.environ.get("FIXREVIEW_WS", os.path.join(mdir, "_ws"))))
    os.makedirs(ws_root, exist_ok=True)
    timebox = int(P.get("timebox_seconds", 900))
    benv = {k: str(v) for k, v in (P.get("build_env") or {}).items()}
    solc = P.get("solc")  # disclosed compiler override, passed as --use
    allow_ffi = bool(P.get("allow_ffi", False))
    trust = bool(P.get("trust_repo", False))  # lifts the limits in guard.py
    fbin = os.path.expandvars(P["forge"]) if P.get("forge") else None  # pinned Foundry (disclosed in packs)
    if fbin:
        from ws import ENV
        benv["PATH"] = os.path.dirname(fbin) + os.pathsep + ENV["PATH"]  # so Slither's crytic-compile uses it too
    bad = tool_problems(use_slither, fbin)
    if bad:
        stop("\n  - ".join(["some tools are missing:"] + bad))
    out_dir = out_dir or os.path.join(mdir, "packs", P["name"])
    tc = toolchain(fbin, solc, use_slither)
    tools = tc["line"]
    audited = resolve(clone, P["audited"])
    if not audited:
        stop(f"audited commit {P['audited']} not found in {clone}")
    for f in m["finding"]:
        if not only or f["id"] in only:
            for k in ("fix", "replay", "diff_base"):
                if f.get(k) and f[k] != "parent" and not resolve(clone, f[k]):
                    stop(f"{f['id']}: {k} commit {f[k]} not found in {clone}. If it is new, run: git -C \"{clone}\" fetch --all"
                         + ("\nMutant commits are made locally, first run: python -I cases/dev/mutants/make_mutants.py" if "mutants" in f[k] else ""))
    os.makedirs(out_dir, exist_ok=True)
    spaces, timings = {}, {"generated": datetime.datetime.now().isoformat(timespec="seconds"), "builds": {}, "checks": {}}

    def space(sha):
        if sha not in spaces:
            w = Workspace(ws_root, clone, sha, install=P.get("install"), timebox=timebox, url_overrides=P.get("submodule_url_overrides"))
            ok, summ = w.setup()
            ff = fconfig.enforce(w.path, allow_ffi, trust, benv, fbin) if ok else {"ok": False, "note": "", "config": None}
            if ok and not ff["ok"]:
                ok, summ = False, ff["note"]
            b = forge.build(w.path, timebox, benv, fbin, solc) if ok else {"ok": False, "summary": "not built (setup failed)", "seconds": 0}
            sl = slitherdelta.run(w.path, timebox, benv) if (ok and b["ok"] and use_slither) else None
            spaces[sha] = (w, {"ok": ok, "summary": summ}, b, sl, ff)
            timings["builds"][sha[:10]] = b["seconds"]
            print(f"  workspace {sha[:10]}: setup={summ[:120]} build={'ok' if b['ok'] else 'FAILED'} ({b['seconds']}s)"
                  + (f" slither={len(sl['detectors'])} hits" if sl and sl.get('ok') else ""), flush=True)
        return spaces[sha]

    results = []
    for f in m["finding"]:
        if only and f["id"] not in only:
            continue
        print(f"[{f['id']}]", flush=True)
        replay = resolve(clone, f.get("replay", f["fix"]))
        fixc = resolve(clone, f["fix"])
        dbase = resolve(clone, f["diff_base"]) if f.get("diff_base") not in (None, "parent") else parent(clone, fixc)
        wa, sa, ba, sla, ffa = space(audited)
        wf, sf, bf, slf, fff = space(replay)
        r = {"project": P["name"], "finding": f, "audited": audited, "replay": replay, "tools": tools,
             "generated": timings["generated"],
             "setup": {"audited": sa, "fix": sf}, "builds": {"audited": ba, "fix": bf}, "build_env": benv}
        r["diff"] = diffscope.scoped_diff(clone, dbase, fixc, f.get("scope_files", []), f.get("scope_functions", []))
        if f.get("range_diff", P.get("range_diff", False)):
            r["range_diff"] = diffscope.scoped_diff(clone, audited, replay, f.get("scope_files", []), f.get("scope_functions", []))
        r["disclosures"] = P.get("disclosures", [])
        r["ffi"] = ffa.get("note") or None
        r["slither"] = slitherdelta.delta(sla, slf) if (sla and slf) else (None if not use_slither else {"ok": False, "error": "not run (setup/build failed)"})
        if f.get("poc"):
            poc = os.path.join(mdir, f["poc"])
            poc_fix = os.path.join(mdir, f["poc_fix"]) if f.get("poc_fix") else poc
            r["poc_sha256"] = forge.sha256(poc)
            r["poc_fix_variant"] = f.get("poc_fix")
            test = f.get("poc_test", "test_exploit")
            pdir = P.get("poc_dir", "test/fixreview")
            r["base"] = forge.run_poc(wa.path, poc, pdir, test, timebox, benv, fbin, solc) if (sa["ok"] and ba["ok"]) else None
            run_fix = sf["ok"] and bf["ok"] and r["base"] and r["base"]["result"] == "pass"
            r["fix"] = forge.run_poc(wf.path, poc_fix, pdir, test, timebox, benv, fbin, solc) if run_fix else None
            r["status"], r["status_reason"] = status.classify(
                {"audited": sa, "fix": sf}, {"audited": ba, "fix": bf},
                r["base"] or {"result": "no_result", "reason": "not run"}, r["fix"] or {"result": "no_result", "reason": "not run"},
                f.get("mitigation_reverts", []))
        else:
            r["no_poc"] = True
            st, why = status.classify({"audited": sa, "fix": sf}, {"audited": ba, "fix": bf},
                                      {"result": "pass", "reason": ""}, {"result": "pass", "reason": ""}, [])
            if st in ("SETUP_FAILED", "BUILD_FAILED"):
                r["no_poc"] = False; r["status"], r["status_reason"] = st, why + " (no PoC supplied)"
            else:
                r["status"], r["status_reason"] = "NO_POC", "no PoC supplied"
        print(f"  -> {r['status']}: {r['status_reason'][:160]}", flush=True)
        open(os.path.join(out_dir, f["id"] + ".md"), "w", encoding="utf8", newline="\n").write(pack.finding_md(r))
        results.append(r)
    doc = None
    if use_impact and results:
        ctx = {"settings": imp_settings, "use_cache": use_cache, "use_slither": use_slither, "trust": trust, "clone": clone, "benv": benv,
               "forge_bin": fbin, "forge_pin": bool(fbin), "solc": solc, "toolchain": tc, "forge_version": tc["forge"],
               "slither_version": tc["slither"], "env_key": {k: v for k, v in sorted(benv.items()) if k != "PATH"}}
        doc = impact.build(ctx, results, spaces, timings["checks"])
        open(os.path.join(out_dir, "impact.md"), "w", encoding="utf8", newline="\n").write(impact.render(P["name"], doc, results))
    open(os.path.join(out_dir, "index.md"), "w", encoding="utf8", newline="\n").write(pack.index_md(P["name"], results, with_impact=doc is not None))
    slim = [{k: v for k, v in r.items() if k not in ("finding",)} | {"finding_id": r["finding"]["id"]} for r in results]
    out = {"schema": "fixreview-results-2", "fixreview": VERSION, "project": P["name"], "toolchain": tc,
           "findings": slim, "impact": doc}
    json.dump(impact.strip_volatile(out), open(os.path.join(out_dir, "results.json"), "w", encoding="utf8", newline="\n"),
              indent=1, sort_keys=True, default=str)
    json.dump(timings, open(os.path.join(out_dir, "timings.json"), "w", encoding="utf8", newline="\n"), indent=1, sort_keys=True)
    return results, doc


def main():
    ap = argparse.ArgumentParser(prog="fixreview")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("manifest"); r.add_argument("--finding", nargs="*")
    r.add_argument("--no-slither", action="store_true", help="skip the Slither delta and the attack-surface diff")
    r.add_argument("--no-impact", action="store_true", help="skip the fix impact report (tests, coverage, surface, layout)")
    r.add_argument("--no-cache", action="store_true", help="re-run the impact checks instead of using cached results")
    r.add_argument("--out")
    sub.add_parser("doctor", help="check that everything fixreview needs is installed")
    a = ap.parse_args()
    if a.cmd == "doctor":
        bad = tool_problems()
        print("\n".join(["Missing:"] + ["  - " + b for b in bad]) if bad else "Ready: " + toolchain()["line"])
        print("Target repos are looked for in " + os.environ["FIXREVIEW_CLONES"])
        sys.exit(1 if bad else 0)
    if a.cmd == "run":
        res, doc = run_manifest(a.manifest, a.finding, not a.no_slither, a.out, not a.no_impact, not a.no_cache)
        print("\nSUMMARY")
        for x in res:
            print(f"  {x['finding']['id']:16} {x['status']:18} ref={x['finding'].get('reference_status', '')}")
        if doc:
            s = doc["summary"]
            print(f"  impact: tests {s['tests']['PASS->FAIL']} newly failing ({s['tests']['unavailable']} pair(s) unavailable); "
                  f"coverage {s['coverage']['uncovered']} uncovered changed line(s); surface {s['surface']['changes']} change(s); "
                  f"layout {s['layout']['contracts_with_flagged_changes']} contract(s) flagged")


if __name__ == "__main__":
    main()
