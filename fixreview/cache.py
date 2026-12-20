"""Per-workspace result cache for the fix-impact checks. A workspace is one commit, so the key only has to
cover the command, the settings and the tool versions. Timeouts are never cached."""
import hashlib, json, os

SCHEMA = "impact-cache-3"


def cached(path, name, key, fn, use_cache=True):
    h = hashlib.sha256(json.dumps([SCHEMA, name, key], sort_keys=True, default=str).encode()).hexdigest()[:16]
    p = os.path.join(path, f".fixreview_{name}_{h}.json")
    if use_cache and os.path.exists(p):
        try:
            r = json.load(open(p, encoding="utf8"))
            r["cached"] = True
            return r
        except ValueError:
            pass
    r = fn()
    if not r.get("timed_out"):
        json.dump(r, open(p, "w", encoding="utf8", newline="\n"), sort_keys=True)
    r["cached"] = False
    return r
