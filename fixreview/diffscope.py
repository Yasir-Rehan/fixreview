"""Scoped diff: which files and Solidity functions a fix changed, and which changes fall outside the
finding's declared scope (files / functions)."""
import re

from ws import sh

TEST_RE = re.compile(r"(^|/)(test|tests|test-foundry|test-e2e|test-mutation|script|scripts)/|\.t\.sol$|\.s\.sol$", re.I)
# root-level lib/ (forge submodules) or any node_modules/; NOT src/lib/ or contracts/.../libraries/
DEP_RE = re.compile(r"^lib/|(^|/)node_modules/|^\.gitmodules$|(^|/)package(-lock)?\.json$|(^|/)yarn\.lock$|^foundry\.(toml|lock)$|^remappings\.txt$")
DECL_RE = re.compile(r"\b(function\s+([A-Za-z_]\w*)|modifier\s+([A-Za-z_]\w*)|constructor|receive|fallback)\s*\(")
CONTRACT_RE = re.compile(r"\b(contract|library|interface|abstract\s+contract)\s+([A-Za-z_]\w*)")


def _strip(src):
    """Blank out comments and strings, keeping line structure and offsets."""
    out, i, n = [], 0, len(src)
    while i < n:
        if src.startswith("//", i):
            j = src.find("\n", i); j = n if j < 0 else j
            out.append(" " * (j - i)); i = j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2); j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", src[i:j])); i = j
        elif src[i] in "\"'":
            q, j = src[i], i + 1
            while j < n and src[j] != q:
                j += 2 if src[j] == "\\" else 1
            j = min(j + 1, n)
            out.append(re.sub(r"[^\n]", " ", src[i:j])); i = j
        else:
            out.append(src[i]); i += 1
    return "".join(out)


def spans(src):
    """List of (kind, contract, name, start_line, end_line) for functions/modifiers/constructors (1-based lines)."""
    s = _strip(src)
    line_at = lambda off: s.count("\n", 0, off) + 1
    contracts = [(m.start(), m.group(2)) for m in CONTRACT_RE.finditer(s)]
    res = []
    for m in DECL_RE.finditer(s):
        name = m.group(2) or m.group(3) or m.group(1)
        kind = "modifier" if m.group(3) else "function"
        # find body: first '{' or ';' after the header's closing paren at depth 0
        j, depth = m.end() - 1, 0
        while j < len(s):
            c = s[j]
            if c == "(": depth += 1
            elif c == ")": depth -= 1
            elif depth == 0 and c in "{;": break
            j += 1
        if j >= len(s) or s[j] == ";":
            end = j
        else:
            d, k = 0, j
            while k < len(s):
                if s[k] == "{": d += 1
                elif s[k] == "}":
                    d -= 1
                    if d == 0: break
                k += 1
            end = k
        owner = next((c for off, c in reversed(contracts) if off < m.start()), "")
        res.append((kind, owner, name, line_at(m.start()), line_at(end)))
    return res


def _hunks(clone, a, b, path):
    rc, out, _ = sh(["git", "-C", clone, "diff", "-U0", "--no-color", a, b, "--", path])
    old, new = [], []
    for m in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", out, re.M):
        os_, oc, ns, nc = int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1)
        if oc: old.append((os_, os_ + oc - 1))
        if nc: new.append((ns, ns + nc - 1))
    added = sum(1 for l in out.splitlines() if l.startswith("+") and not l.startswith("+++"))
    removed = sum(1 for l in out.splitlines() if l.startswith("-") and not l.startswith("---"))
    return old, new, added, removed


def _show(clone, rev, path):
    rc, out, _ = sh(["git", "-C", clone, "show", f"{rev}:{path}"])
    return out if rc == 0 else ""


def _touched(sp, ranges):
    hit, outside = set(), False
    for a, b in ranges:
        inside = False
        for kind, c, name, s, e in sp:
            if s <= b and a <= e:
                hit.add(f"{c}.{name}"); inside = True
        if not inside:
            outside = True
    return hit, outside


def _in_scope(path, scope_files):
    p = path.replace("\\", "/")
    for f in scope_files:
        f = f.replace("\\", "/").lstrip("./")
        if p == f or p.endswith("/" + f) or f.endswith("/" + p) or p.endswith(f):
            return True
    return False


def scoped_diff(clone, base, head, scope_files, scope_functions):
    rc, out, _ = sh(["git", "-C", clone, "diff", "--name-status", "--no-color", "-M", base, head])
    files, flags = [], []
    for line in out.splitlines():
        parts = line.split("\t")
        st, path = parts[0], parts[-1]
        f = {"path": path, "status": st[0], "kind": "test" if TEST_RE.search(path) else "dependency" if DEP_RE.search(path) else "source",
             "in_scope": _in_scope(path, scope_files), "functions": [], "contract_level_change": False}
        if path.endswith(".sol") and f["kind"] == "source":
            old_r, new_r, add, rem = _hunks(clone, base, head, path)
            f["added"], f["removed"] = add, rem
            f["new_ranges"] = [list(r) for r in new_r]  # added/modified lines at head (diff coverage)
            h_new, out_new = _touched(spans(_show(clone, head, path)), new_r)
            h_old, out_old = _touched(spans(_show(clone, base, path)), old_r)
            f["functions"] = sorted(h_new | h_old)
            f["contract_level_change"] = out_new or out_old
        files.append(f)
        if f["kind"] == "source" and not f["in_scope"]:
            flags.append(("UNRELATED_FILE", path, "source file changed outside the finding's declared scope"))
        if f["kind"] == "dependency":
            flags.append(("DEPENDENCY_CHANGE", path, "dependency or build configuration changed"))
        if f["kind"] == "source" and f["in_scope"] and scope_functions:
            extra = [fn for fn in f["functions"] if fn.split(".")[-1] not in scope_functions]
            for fn in extra:
                flags.append(("UNRELATED_FUNCTION", f"{path}::{fn}", "function changed in a scope file but not in the finding's functions"))
        if f["kind"] == "source" and f["in_scope"] and f["contract_level_change"]:
            flags.append(("CONTRACT_LEVEL_CHANGE", path, "change outside any function body (state variables, events, errors, imports, inheritance)"))
    tests = [f["path"] for f in files if f["kind"] == "test"]
    return {"base": base, "head": head, "files": files, "flags": flags, "tests_changed": tests}
