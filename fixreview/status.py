"""Replay status. Only MITIGATED passes; every other status needs the auditor's attention."""

STATUSES = {
    "SETUP_FAILED": "Workspace could not be prepared (checkout, submodules or install step) at the audited or fix commit.",
    "BUILD_FAILED": "The project does not compile at the audited or fix commit, so no PoC result is meaningful.",
    "BASELINE_BROKEN": "The PoC does not compile or its setUp fails on the audited commit: the evidence harness is broken.",
    "POC_INVALID": "The PoC runs on the audited commit but does not demonstrate the issue (exploit assertion fails or reverts).",
    "POC_NEEDS_UPDATE": "The PoC demonstrated the issue on the audited commit but does not compile or set up on the fix commit "
                        "(interfaces changed). Adapt the PoC; no conclusion about the fix.",
    "REVERT_UNEXPECTED": "On the fix commit the PoC reverts for a reason not listed as the expected mitigation. "
                         "Could be the fix or an unrelated break; needs review.",
    "MITIGATED": "The PoC demonstrated the issue on the audited commit, and on the fix commit the exploit assertion fails "
                 "or the call reverts with a listed mitigation error.",
    "NOT_MITIGATED": "The PoC still passes on the fix commit: the demonstrated behaviour is still present.",
}
PASSING = {"MITIGATED"}
MARK = "FIXREVIEW_ASSERT"


def classify(setup, builds, base, fix, mitigation_reverts):
    """setup/builds: dicts audited/fix -> {ok,...}; base/fix: run_poc results. Returns (status, reason)."""
    for side in ("audited", "fix"):
        if not setup[side]["ok"]:
            return "SETUP_FAILED", f"{side}: {setup[side]['summary']}"
    for side in ("audited", "fix"):
        if not builds[side]["ok"]:
            return "BUILD_FAILED", f"{side}: {builds[side]['summary']}"
    if base["result"] in ("compile_error", "setup_failed", "no_result"):
        return "BASELINE_BROKEN", f"audited: {base['result']}: {base['reason']}"
    if base["result"] == "fail":
        return "POC_INVALID", f"audited: PoC failed: {base['reason']}"
    if fix["result"] in ("compile_error", "setup_failed"):
        return "POC_NEEDS_UPDATE", f"fix: {fix['result']}: {fix['reason']}"
    if fix["result"] == "no_result":
        return "POC_NEEDS_UPDATE", f"fix: no result: {fix['reason']}"
    if fix["result"] == "pass":
        return "NOT_MITIGATED", "fix: PoC still passes"
    reason = (fix.get("reason") or "")
    if reason in ("None", ""):
        reason = ""
    marked = " | ".join(str(x) for x in (fix.get("logs") or []) if MARK in str(x))
    if MARK in reason or marked:
        reason = reason or marked
        return "MITIGATED", f"fix: exploit assertion no longer holds ({reason[:200]})"
    hit = [m for m in mitigation_reverts if m in reason]
    if hit:
        return "MITIGATED", f"fix: reverts with expected mitigation error {hit[0]} ({reason[:200]})"
    return "REVERT_UNEXPECTED", f"fix: reverted with unlisted reason: {reason[:300]}"
