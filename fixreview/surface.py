"""Attack-surface diff from Slither printers (Slither runs as an external process and is never imported).

One Slither run per commit with three printers:
- contract-summary (JSON): each contract's file, upgradeability flags, and every function with its visibility
  and declaring contract;
- function-summary (text table: its JSON output only carries the modifiers table in Slither 0.11.3): each
  function's direct modifiers, internal calls (selfdestruct) and external call expressions;
- entry-points (text table): payable on the state-changing entry points of concrete contracts.
Text tables are parsed by column position, taken from the table's border line.

The diff covers externally callable functions of the most-derived, non-interface contracts in source files
(lib/, test/, script/ and node_modules/ excluded): functions added, removed or with a changed signature,
visibility changes, direct modifiers added or removed (access-control-like names highlighted), direct
external calls, low-level calls, delegatecall and selfdestruct added or removed, and payable changes.
"""
import ast, json, os, re

import diffscope
from slitherdelta import SLITHER, safe_args
from ws import sh

PRINTERS = "contract-summary,function-summary,entry-points"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
AC = re.compile(r"^(only[A-Z_]\w*|only|auth\w*|requiresAuth|restricted|protected|\w*[Oo]wner\w*|\w*[Aa]dmin\w*|\w*[Rr]ole\w*|\w*[Gg]overn\w*|\w*[Aa]uth\w*|\w*[Gg]uardian\w*|\w*[Ww]ard\w*)$")
LOW = re.compile(r"\.(call|delegatecall|staticcall)(\{[^{}]*\})?$")
NOT_CALLS = ("abi.", "new ", "type(", "string.concat", "bytes.concat", "super.")


def _norm(p):
    return (p or "").replace("\\", "/")


def parse_tables(text):
    """Pretty tables in Slither's text output -> [(preceding title line, header, rows)]. A row continues on the
    next line when its first cell is empty (multi-line cells are joined with newlines)."""
    lines = ANSI.sub("", text).splitlines()
    tables, i, title = [], 0, ""
    while i < len(lines):
        line = lines[i]
        if line.startswith("+-") and i + 2 < len(lines) and lines[i + 1].startswith("|"):
            cuts = [j for j, ch in enumerate(line) if ch == "+"]
            cell = lambda l: [l[cuts[k] + 1:cuts[k + 1]].strip() if len(l) > cuts[k] else "" for k in range(len(cuts) - 1)]
            header = cell(lines[i + 1])
            rows, j = [], i + 3
            while j < len(lines) and not lines[j].startswith("+-"):
                if lines[j].startswith("|"):
                    c = cell(lines[j])
                    if c and c[0] == "" and rows:
                        rows[-1] = [a + ("\n" + b if b else "") for a, b in zip(rows[-1], c)]
                    else:
                        rows.append(c)
                j += 1
            tables.append((title, header, rows))
            i = j + 1
            continue
        if line.startswith("Contract ") and not line.startswith(("Contract vars:", "Contract  ")):
            title = line.strip()
        i += 1
    return tables


def _lists(cell):
    """A cell holding one Python list repr per line (Slither chunks long lists) -> flat list of strings."""
    out = []
    for part in (cell or "").splitlines():
        part = part.strip()
        if not part:
            continue
        try:
            v = ast.literal_eval(part)
            out += [str(x) for x in (v if isinstance(v, (list, tuple)) else [v])]
        except (ValueError, SyntaxError):
            out.append(part)
    return out


def callee(expr):
    """'IERC20(t).safeTransfer(a,b)' -> 'IERC20(t).safeTransfer'; 'x.call{value: v}()' -> 'x.call{value}'."""
    e = expr.strip()
    if e.endswith(")"):
        depth = 0
        for i in range(len(e) - 1, -1, -1):
            if e[i] == ")":
                depth += 1
            elif e[i] == "(":
                depth -= 1
                if depth == 0:
                    e = e[:i]
                    break
    m = re.search(r"\{([^{}]*)\}$", e)
    if m:
        keys = sorted(k.split(":")[0].strip() for k in m.group(1).split(",") if k.strip())
        e = e[:m.start()] + "{" + ",".join(keys) + "}"
    return e


def _kinds(path, files):
    """contract name -> kind (contract / abstract contract / library / interface), from the source files."""
    kinds = {}
    for f in sorted(files):
        try:
            src = diffscope._strip(open(os.path.join(path, f), encoding="utf8", errors="replace").read())
        except OSError:
            continue
        for m in diffscope.CONTRACT_RE.finditer(src):
            kinds.setdefault(m.group(2), re.sub(r"\s+", " ", m.group(1)))
    return kinds


def parse(raw, path=None):
    """Slither JSON (with the three printers) -> {contract: {...}}, only contracts in source files."""
    pr = {p.get("printer"): p for p in ((raw.get("results") or {}).get("printers") or [])}
    contracts, warnings = {}, []
    for e in (pr.get("contract-summary") or {}).get("elements", []):
        f = _norm((e.get("source_mapping") or {}).get("filename_relative"))
        if not f or diffscope.TEST_RE.search(f) or diffscope.DEP_RE.search(f):
            continue
        af = e.get("additional_fields") or {}
        funcs = {}
        for fe in af.get("elements", []):
            if fe.get("type") != "function":
                continue
            ts = fe.get("type_specific_fields") or {}
            sig = ts.get("signature") or fe.get("name")
            par = ts.get("parent") or {}
            funcs[sig] = {"declarer": par.get("name", ""), "declarer_file": _norm((par.get("source_mapping") or {}).get("filename_relative")),
                          "visibility": (fe.get("additional_fields") or {}).get("visibility", ""),
                          "modifiers": [], "calls": [], "selfdestruct": False, "payable": None}
        if e["name"] in contracts:
            warnings.append(f"duplicate contract name {e['name']} ({f}); the first one is used")
            continue
        contracts[e["name"]] = {"file": f, "most_derived": bool(af.get("is_most_derived")), "upgradeable": bool(af.get("is_upgradeable")),
                                "proxy": bool(af.get("is_upgradeable_proxy")), "functions": funcs}
    if path:
        kinds = _kinds(path, {c["file"] for c in contracts.values()})
        for name, c in contracts.items():
            c["kind"] = kinds.get(name, "contract")
    fs = (pr.get("function-summary") or {}).get("description", "")
    # "most derived" among source contracts: Slither's own flag counts test contracts as heirs, so a source
    # contract that only a test inherits would drop out; use the Inheritance lines of function-summary instead
    bases = set()
    for m in re.finditer(r"^Contract (\S+)\nContract vars: .*\nInheritance:: (\[.*\])$", ANSI.sub("", fs), re.M):
        if m.group(1) in contracts:
            bases |= set(_lists(m.group(2)))
    for name, c in contracts.items():
        c["most_derived"] = name not in bases
    for title, header, rows in parse_tables(fs):
        m = re.match(r"^Contract (\S+)$", title)
        if not m or m.group(1) not in contracts or not header or header[0] != "Function":
            continue
        idx = {h: k for k, h in enumerate(header)}
        funcs = contracts[m.group(1)]["functions"]
        for r in rows:
            fn = funcs.get(r[idx["Function"]])
            if fn is None:
                continue
            fn["modifiers"] = sorted(set(fn["modifiers"]) | set(_lists(r[idx["Modifiers"]])))
            calls = {callee(x) for x in _lists(r[idx["External Calls"]])}
            fn["calls"] = sorted(set(fn["calls"]) | {c for c in calls if c and not c.startswith(NOT_CALLS)})
            fn["selfdestruct"] = fn["selfdestruct"] or bool(re.search(r"\b(selfdestruct|suicide)\(", r[idx["Internal Calls"]]))
    ep = (pr.get("entry-points") or {}).get("description", "")
    for title, header, rows in parse_tables(ep):
        m = re.match(r"^Contract (\S+) \(", title)
        if not m or m.group(1) not in contracts or not header or header[0] != "Function":
            continue
        funcs = contracts[m.group(1)]["functions"]
        for fn in funcs.values():
            if fn["payable"] is None:
                fn["payable"] = False
        for r in rows:
            fn = funcs.get(r[0])
            if fn is not None:
                fn["payable"] = "payable" in [x.strip() for x in r[1].split(",")]
    return {"contracts": contracts, "warnings": warnings}


def run(path, timebox=900, env=None):
    """One Slither run with the three printers. Caching is done by the caller (cache.cached)."""
    out_json = os.path.join(path, ".fixreview_surface_raw.json")
    if os.path.exists(out_json):
        os.remove(out_json)
    rc, out, dt = sh([SLITHER, ".", *safe_args(path), "--print", PRINTERS, "--json", out_json], cwd=path, timeout=timebox, env=env)
    if rc == 124:
        return {"ok": False, "reason": f"timeout after {timebox}s", "seconds": round(dt), "timed_out": True}
    if not os.path.exists(out_json):
        tail = [l for l in ANSI.sub("", out).strip().splitlines() if l.strip()][-3:]
        return {"ok": False, "reason": "Slither did not complete: " + " | ".join(tail)[-400:], "seconds": round(dt)}
    raw = json.load(open(out_json, encoding="utf8"))
    if not raw.get("success", True):
        return {"ok": False, "reason": "Slither reported an error: " + str(raw.get("error"))[-400:], "seconds": round(dt)}
    return {"ok": True, "reason": "", "seconds": round(dt), **parse(raw, path)}


def _entry(fn, sig):
    return fn["visibility"] in ("public", "external") and not sig.startswith(("constructor", "slitherConstructor"))


def _scope(c):
    return c.get("most_derived") and c.get("kind", "contract") != "interface"


def index(surface):
    """(declarer, signature) -> function record plus the most-derived contracts that expose it."""
    idx = {}
    for cname, c in sorted(surface["contracts"].items()):
        if not _scope(c):
            continue
        for sig, fn in sorted(c["functions"].items()):
            k = (fn["declarer"] or cname, sig)
            rec = idx.setdefault(k, dict(fn, contracts=[]))
            rec["contracts"].append(cname)
            if fn.get("payable") is not None:
                rec["payable"] = fn["payable"]
    return idx


def _ac(mods):
    return [m for m in mods if AC.match(m)]


def diff(a, b):
    """a, b: parse() outputs at the audited and fix commits. Returns change records, sorted."""
    ch = []

    def add(kind, decl, sig, file, contracts, detail, ac=False):
        ch.append({"change": kind, "contract": decl, "function": sig, "file": file, "contracts": sorted(set(contracts)),
                   "detail": detail, "access_control": bool(ac)})

    ca, cb = a["contracts"], b["contracts"]
    for name in sorted(set(ca) | set(cb)):
        x, y = ca.get(name), cb.get(name)
        if not ((x and _scope(x)) or (y and _scope(y))):
            continue
        if x is None or not _scope(x):
            n = sum(1 for s, f in y["functions"].items() if _entry(f, s))
            add("contract_added", name, "", y["file"], [name], f"new contract with {n} external/public function(s)")
            continue
        if y is None or not _scope(y):
            add("contract_removed", name, "", x["file"], [name], "contract no longer present")
    # entry points per contract, grouped by declaring contract and signature
    groups = {}
    for name in sorted(set(ca) & set(cb)):
        x, y = ca[name], cb[name]
        if not (_scope(x) and _scope(y)):
            continue
        ea = {s for s, f in x["functions"].items() if _entry(f, s)}
        eb = {s for s, f in y["functions"].items() if _entry(f, s)}
        removed, added = sorted(ea - eb), sorted(eb - ea)
        by = lambda ss: {n: [s for s in ss if s.split("(")[0] == n] for n in {s.split("(")[0] for s in ss}}
        ra, rb = by(removed), by(added)
        for n in sorted(set(ra) & set(rb)):
            if len(ra[n]) == 1 and len(rb[n]) == 1:
                old, new = ra[n][0], rb[n][0]
                fy = y["functions"][new]
                groups.setdefault(("signature_changed", fy["declarer"], new, fy["declarer_file"], f"{old} -> {new}", False), []).append(name)
                removed.remove(old); added.remove(new)
        for s in added:
            fy = y["functions"][s]
            was = x["functions"].get(s)
            mods = fy["modifiers"]
            det = (f"now {fy['visibility']} (was {was['visibility']}); " if was else "") + ("modifiers: " + ", ".join(mods) if mods else "no modifiers")
            groups.setdefault(("function_added", fy["declarer"], s, fy["declarer_file"], det, bool(_ac(mods))), []).append(name)
        for s in removed:
            fx = x["functions"][s]
            now = y["functions"].get(s)
            det = f"now {now['visibility']}" if now else "no longer present"
            groups.setdefault(("function_removed", fx["declarer"], s, fx["declarer_file"], det, False), []).append(name)
    for (kind, decl, sig, file, det, flag), cs in sorted(groups.items()):
        add(kind, decl, sig, file, cs, det, ac=flag)
    # per-function attributes, deduplicated across the contracts that inherit the function
    ia, ib = index(a), index(b)
    # a function whose signature changed is compared with its old version, under the new signature
    renamed = {(c["contract"], c["detail"].split(" -> ")[0]): (c["contract"], c["function"]) for c in ch if c["change"] == "signature_changed"}
    pairs = [(k, k) for k in sorted(set(ia) & set(ib))] + sorted((o, n) for o, n in renamed.items() if o in ia and n in ib)
    for ka_, k in pairs:
        x, y = ia[ka_], ib[k]
        decl, sig = k
        cs, file = sorted(set(x["contracts"]) | set(y["contracts"])), y["declarer_file"]
        if x["visibility"] != y["visibility"]:
            add("visibility_changed", decl, sig, file, cs, f"{x['visibility']} -> {y['visibility']}")
        for m in sorted(set(y["modifiers"]) - set(x["modifiers"])):
            add("modifier_added", decl, sig, file, cs, m, ac=bool(AC.match(m)))
        for m in sorted(set(x["modifiers"]) - set(y["modifiers"])):
            add("modifier_removed", decl, sig, file, cs, m, ac=bool(AC.match(m)))
        for c in sorted(set(y["calls"]) - set(x["calls"])):
            kind = "delegatecall_added" if re.search(r"delegatecall", c, re.I) else "low_level_call_added" if LOW.search(c) else "external_call_added"
            add(kind, decl, sig, file, cs, c)
        for c in sorted(set(x["calls"]) - set(y["calls"])):
            kind = "delegatecall_removed" if re.search(r"delegatecall", c, re.I) else "low_level_call_removed" if LOW.search(c) else "external_call_removed"
            add(kind, decl, sig, file, cs, c)
        if y["selfdestruct"] != x["selfdestruct"]:
            add("selfdestruct_added" if y["selfdestruct"] else "selfdestruct_removed", decl, sig, file, cs, "selfdestruct")
        if x.get("payable") is not None and y.get("payable") is not None and x["payable"] != y["payable"]:
            add("payable_changed", decl, sig, file, cs, f"payable: {x['payable']} -> {y['payable']}")
    order = ["function_added", "function_removed", "signature_changed", "visibility_changed", "modifier_removed", "modifier_added",
             "delegatecall_added", "low_level_call_added", "external_call_added", "selfdestruct_added", "payable_changed",
             "delegatecall_removed", "low_level_call_removed", "external_call_removed", "selfdestruct_removed", "contract_added", "contract_removed"]
    ch.sort(key=lambda r: (order.index(r["change"]), r["file"], r["contract"], r["function"], r["detail"]))
    return ch


def map_to_findings(changes, findings):
    """findings: [(id, scope_files, scope_functions)]. Adds 'findings' (ids whose scope covers the change)."""
    for c in changes:
        hit = []
        for fid, files, funcs in findings:
            if c["file"] and diffscope._in_scope(c["file"], files):
                name = c["function"].split("(")[0]
                if not funcs or not name or name in funcs:
                    hit.append(fid)
        c["findings"] = sorted(hit)
    return changes
