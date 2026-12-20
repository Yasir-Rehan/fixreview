"""Storage-layout diff: `forge inspect <file>:<Contract> storageLayout --json` at the audited and fix commits.

Contracts inspected: deployable contracts in source files (not lib/, test/, script/) whose compilation sources
include a Solidity source file changed between the two commits (or every such contract, with all_contracts).
Flags: removed variables, shifted or reordered slots, type changes (struct members compared too), variables
inserted before existing ones, appended variables, and storage-gap changes. ERC-7201 namespaced variables are
compared within their namespace. Relevant mainly for upgradeable contracts.
"""
import json, os, re

import diffscope, forge, testsuite
from ws import run

UPGRADE_MARKERS = re.compile(r"^(Initializable|UUPSUpgradeable|ERC1967\w*|TransparentUpgradeableProxy|BeaconProxy|UpgradeableBeacon|Proxy)\.sol$")
GAP = re.compile(r"^_*gap$|^__gap\w*$", re.I)


def _norm(p):
    return (p or "").replace("\\", "/")


def artifacts(path, out_dir="out"):
    """{"file:Contract": {"sources": [...], "deployable": bool}} from forge's build artifacts."""
    res, root = {}, os.path.join(path, out_dir or "out")
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x != "build-info"]
        for fn in files:
            if not fn.endswith(".json"):
                continue
            try:
                a = json.load(open(os.path.join(d, fn), encoding="utf8"))
            except (ValueError, OSError):
                continue
            md = a.get("metadata")
            if isinstance(md, str):
                try:
                    md = json.loads(md)
                except ValueError:
                    md = None
            if not isinstance(md, dict):
                continue
            code = ((a.get("deployedBytecode") or {}).get("object") or "")
            for f, name in ((md.get("settings") or {}).get("compilationTarget") or {}).items():
                res[f"{_norm(f)}:{name}"] = {"sources": sorted(_norm(s) for s in (md.get("sources") or {})),
                                             "deployable": code not in ("", "0x")}
    return res


def candidates(arts, changed_files, all_contracts=False):
    out = []
    for t, a in sorted(arts.items()):
        f = t.rsplit(":", 1)[0]
        if diffscope.TEST_RE.search(f) or diffscope.DEP_RE.search(f) or not a["deployable"]:
            continue
        if all_contracts or f in changed_files or any(s in changed_files for s in a["sources"]):
            out.append(t)
    return out


def upgrade_markers(sources, rows=()):
    m = sorted({os.path.basename(s)[:-4] for s in sources if UPGRADE_MARKERS.search(os.path.basename(s))})
    if any(r["namespace"] for r in rows):
        m.append("ERC-7201 namespaced storage")
    return m


def type_sig(types, t, depth=0):
    """A comparable description of a storage type, without solc's AST ids."""
    info = types.get(t) or {}
    sig = info.get("label") or re.sub(r"\)\d+", ")", t)
    if depth >= 4:
        return sig
    if info.get("members"):
        sig += " {" + "; ".join(f"{m['label']}: {type_sig(types, m['type'], depth + 1)} @{m['slot']}+{m['offset']}" for m in info["members"]) + "}"
    else:
        for k in ("value", "base"):
            inner = types.get(info.get(k)) or {}
            if inner.get("members") or inner.get("value") or inner.get("base"):
                sig += f" [{k}: {type_sig(types, info[k], depth + 1)}]"
    return sig


def normalize(layout):
    types = layout.get("types") or {}
    rows = []
    for s in layout.get("storage") or []:
        m = re.match(r"erc7201\(([^)]*)\)::(.*)$", s.get("type", ""))
        t = m.group(2) if m else s.get("type", "")
        rows.append({"contract": s.get("contract", "").split(":")[-1], "label": s.get("label", ""), "slot": str(s.get("slot")),
                     "offset": int(s.get("offset") or 0), "type": type_sig(types, t) if not m else type_sig(types, t) or t,
                     "namespace": m.group(1) if m else ""})
    return rows


def inspect(path, target, env=None, forge_bin=None, solc=None, timeout=600):
    rc, out, err, dt, to = run([forge_bin or forge.FORGE, "inspect", target, "storageLayout", "--json"] + (["--use", solc] if solc else []),
                               cwd=path, timeout=timeout, env=env)
    if to:
        return {"ok": False, "reason": f"timeout after {timeout}s", "seconds": round(dt), "timed_out": True}
    d = testsuite.json_doc(out)
    if not isinstance(d, dict) or "storage" not in d:
        return {"ok": False, "reason": testsuite.error_lines(out + err), "seconds": round(dt)}
    return {"ok": True, "reason": "", "rows": normalize(d), "seconds": round(dt)}


def diff(a, b):
    """a, b: normalized rows of one contract at the audited and fix commits. Returns change records."""
    key = lambda r: (r["namespace"], r["contract"], r["label"])
    pos = lambda r: (int(r["slot"]), r["offset"])
    ka, kb = {key(r): r for r in a}, {key(r): r for r in b}
    ch = []
    for k in sorted(set(ka) - set(kb)):
        r = ka[k]
        ch.append({"change": "removed", "variable": _name(r), "detail": f"was slot {r['slot']} +{r['offset']} ({r['type']})"})
    for ns in sorted({k[0] for k in kb} | {k[0] for k in ka}):
        kept = [k for k in kb if k in ka and k[0] == ns]
        last_kept = max((pos(kb[k]) for k in kept), default=None)
        for k in sorted((k for k in kb if k not in ka and k[0] == ns), key=lambda k: pos(kb[k])):
            r = kb[k]
            if last_kept is not None and pos(r) < last_kept:
                ch.append({"change": "inserted_before_existing", "variable": _name(r), "detail": f"slot {r['slot']} +{r['offset']} ({r['type']})"})
            else:
                ch.append({"change": "appended", "variable": _name(r), "detail": f"slot {r['slot']} +{r['offset']} ({r['type']})"})
        order_a = [k for k in sorted((k for k in ka if k[0] == ns and k in kb), key=lambda k: pos(ka[k]))]
        order_b = [k for k in sorted(kept, key=lambda k: pos(kb[k]))]
        if order_a != order_b:
            ch.append({"change": "reordered", "variable": ns or "(regular storage)",
                       "detail": "relative order of existing variables changed: " + ", ".join(_name(kb[k]) for k in order_b)[:300]})
    for k in sorted(set(ka) & set(kb)):
        x, y = ka[k], kb[k]
        if pos(x) != pos(y):
            ch.append({"change": "shifted", "variable": _name(y), "detail": f"slot {x['slot']} +{x['offset']} -> slot {y['slot']} +{y['offset']}"})
        if x["type"] != y["type"]:
            kind = "gap_changed" if GAP.match(y["label"]) else "type_changed"
            ch.append({"change": kind, "variable": _name(y), "detail": f"{x['type'][:150]} -> {y['type'][:150]}"})
    order = ["removed", "inserted_before_existing", "shifted", "reordered", "type_changed", "gap_changed", "appended"]
    ch.sort(key=lambda c: (order.index(c["change"]), c["variable"], c["detail"]))
    return ch


def _name(r):
    return (f"[{r['namespace']}] " if r["namespace"] else "") + f"{r['contract']}.{r['label']}"
