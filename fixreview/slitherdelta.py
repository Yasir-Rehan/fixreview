"""Slither delta between two workspaces. Slither runs as an external process from its own venv
(AGPL-3.0; never imported). Results are cached per workspace."""
import json, os, re, shutil

from ws import sh


def find_slither(env=os.environ, nt=(os.name == "nt")):
    """$FIXREVIEW_SLITHER, else the repo's own venv (Scripts/slither.exe on Windows, bin/slither elsewhere), else PATH."""
    if env.get("FIXREVIEW_SLITHER"):
        s = os.path.expanduser(env["FIXREVIEW_SLITHER"])
        return os.path.abspath(s) if os.sep in s or "/" in s else (shutil.which(s) or s)
    venv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "slither-venv")
    local = os.path.join(venv, "Scripts", "slither.exe") if nt else os.path.join(venv, "bin", "slither")
    if os.path.isfile(local):
        return os.path.normpath(local)
    return shutil.which("slither") or os.path.normpath(local)


SLITHER = find_slither()
FILTER = r"(^|/|\\)(lib|node_modules|test|tests|test-foundry|script|scripts)(/|\\)"


# Slither and crytic-compile read slither.config.json from the target repo, and some of its keys run programs
# (compile_custom_build is a shell command). Only these result filters are taken from it.
CONFIG_OK = ("filter_paths", "include_paths", "detectors_to_run", "detectors_to_exclude", "detectors_to_include",
             "exclude_dependencies", "exclude_informational", "exclude_low", "exclude_medium", "exclude_high", "exclude_optimization")


def safe_args(path):
    """Arguments for every Slither run: Foundry only, with a config file that holds nothing but result filters."""
    try:
        theirs = json.load(open(os.path.join(path, "slither.config.json"), encoding="utf8"))
    except (OSError, ValueError):
        theirs = {}
    conf = os.path.join(path, ".fixreview_slither_config.json")
    keep = {k: theirs[k] for k in CONFIG_OK if k in theirs} if isinstance(theirs, dict) else {}
    json.dump(keep, open(conf, "w", encoding="utf8", newline="\n"), sort_keys=True)
    return ["--config-file", conf, "--compile-force-framework", "foundry"]


def installed():
    return os.path.isfile(SLITHER) or bool(shutil.which(SLITHER))


def run(path, timebox=900, env=None):
    cache = os.path.join(path, ".fixreview_slither_v2.json")
    if os.path.exists(cache):
        return json.load(open(cache, encoding="utf8"))
    out_json = os.path.join(path, ".fixreview_slither_raw.json")
    if os.path.exists(out_json): os.remove(out_json)
    # Ignore the target's own triage file (slither.db.json): Slither applies it on POSIX but its
    # forward-slash paths never match on Windows, so honouring it would make results OS-dependent.
    empty_db = os.path.join(path, ".fixreview_slither_db.json")
    if os.path.exists(empty_db): os.remove(empty_db)
    rc, out, dt = sh([SLITHER, ".", *safe_args(path), "--json", out_json, "--filter-paths", FILTER, "--triage-database", empty_db,
                      "--exclude-informational", "--exclude-optimization"], cwd=path, timeout=timebox, env=env)
    if not os.path.exists(out_json):
        res = {"ok": False, "error": out.strip()[-400:], "seconds": round(dt), "detectors": []}
    else:
        raw = json.load(open(out_json, encoding="utf8"))
        dets = []
        for d in (raw.get("results") or {}).get("detectors", []):
            elems = sorted({(e.get("type_specific_fields", {}).get("parent", {}).get("name", "") + "." + e.get("name", ""))
                            for e in d.get("elements", []) if e.get("type") in ("function", "variable", "contract", "node")})
            desc = re.sub(r"\s*\([^()]*#\d+(?:-\d+)?\)", "", d.get("description", "")).strip()
            dets.append({"check": d["check"], "impact": d["impact"], "confidence": d["confidence"],
                         "key": d["check"] + "|" + "|".join(elems) + "|" + re.sub(r"\s+", " ", desc)[:300],
                         "description": desc[:400]})
        res = {"ok": raw.get("success", True), "error": raw.get("error"), "seconds": round(dt), "detectors": dets}
    json.dump(res, open(cache, "w", encoding="utf8", newline="\n"), indent=1)
    return res


def delta(a, b):
    if not (a["ok"] and b["ok"]):
        return {"ok": False, "error": (a.get("error") or "") + " / " + (b.get("error") or "")}
    ka = {d["key"]: d for d in a["detectors"]}
    kb = {d["key"]: d for d in b["detectors"]}
    new = [kb[k] for k in kb if k not in ka]
    gone = [ka[k] for k in ka if k not in kb]
    return {"ok": True, "base_count": len(ka), "head_count": len(kb), "introduced": new, "removed": gone}
