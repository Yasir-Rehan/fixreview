"""Unit tests for fixreview v0 pure logic: replay status, Solidity spans, path rules.
Run from the repo root: python -m pytest tests -q"""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fixreview"))
import diffscope  # noqa: E402
from status import classify, STATUSES, PASSING  # noqa: E402

OK = {"ok": True, "summary": "ok"}
BAD = {"ok": False, "summary": "boom"}
B_OK = {"ok": True, "summary": "compiled", "seconds": 1}
B_BAD = {"ok": False, "summary": "Error (1234)", "seconds": 1}


def run(base, fix, setup=(OK, OK), builds=(B_OK, B_OK), mit=()):
    return classify({"audited": setup[0], "fix": setup[1]}, {"audited": builds[0], "fix": builds[1]}, base, fix, list(mit))[0]


P = {"result": "pass", "reason": ""}


def test_every_status_reachable():
    got = {
        run(P, P, setup=(BAD, OK)), run(P, P, builds=(B_OK, B_BAD)),
        run({"result": "compile_error", "reason": "x"}, P), run({"result": "fail", "reason": "FIXREVIEW_ASSERT: x"}, P),
        run(P, {"result": "compile_error", "reason": "x"}), run(P, {"result": "fail", "reason": "Custom()"}),
        run(P, {"result": "fail", "reason": "FIXREVIEW_ASSERT: no longer"}), run(P, P),
    }
    assert got == set(STATUSES)
    assert PASSING == {"MITIGATED"}


def test_setup_beats_build_beats_poc():
    assert run(P, P, setup=(OK, BAD), builds=(B_BAD, B_BAD)) == "SETUP_FAILED"
    assert run({"result": "compile_error", "reason": ""}, P, builds=(B_BAD, B_OK)) == "BUILD_FAILED"


def test_baseline_setup_failure_is_broken_not_invalid():
    assert run({"result": "setup_failed", "reason": "r"}, P) == "BASELINE_BROKEN"
    assert run({"result": "no_result", "reason": "timeout"}, P) == "BASELINE_BROKEN"


def test_listed_revert_mitigates_unlisted_does_not():
    f = {"result": "fail", "reason": "SafeERC20FailedOperation(0xabc)"}
    assert run(P, f, mit=["SafeERC20FailedOperation"]) == "MITIGATED"
    assert run(P, f, mit=["Other"]) == "REVERT_UNEXPECTED"
    assert run(P, f) == "REVERT_UNEXPECTED"


def test_legacy_forge_std_assert_in_logs():
    # forge-std < 1.8: assertion logs "Error: <msg>" and sets a flag; reason is None
    f = {"result": "fail", "reason": "None", "logs": ["Error: FIXREVIEW_ASSERT: x", "Error: Assertion Failed"]}
    assert run(P, f) == "MITIGATED"
    assert run(P, {"result": "fail", "reason": "None", "logs": []}) == "REVERT_UNEXPECTED"


def test_fix_setup_failure_needs_update():
    assert run(P, {"result": "setup_failed", "reason": "r"}) == "POC_NEEDS_UPDATE"


SRC = """// SPDX
pragma solidity ^0.8.0;
contract A {
    uint x; // { not a brace }
    modifier only() { require(msg.sender != address(0), "}"); _; }
    function f(uint a) external returns (uint) {
        if (a > 0) { return a; }
        /* } */
        return 1;
    }
    function g() external;
    constructor() { x = 1; }
}
library L { function h(uint a) internal pure returns (uint) { return a; } }
"""


def test_spans():
    s = {(c, n): (a, b) for k, c, n, a, b in diffscope.spans(SRC)}
    assert s[("A", "only")] == (5, 5)
    assert s[("A", "f")] == (6, 10)
    assert s[("A", "g")] == (11, 11)
    assert s[("A", "constructor")] == (12, 12)
    assert s[("L", "h")] == (14, 14)


def test_path_rules():
    dep = lambda p: bool(diffscope.DEP_RE.search(p))
    test = lambda p: bool(diffscope.TEST_RE.search(p))
    assert dep("lib/forge-std") and dep(".gitmodules") and dep("package.json") and dep("a/node_modules/x.sol")
    assert not dep("src/lib/BridgeBase.sol") and not dep("contracts/tokenbridge/libraries/vault/MasterVault.sol")
    assert test("test/Foo.t.sol") and test("test-foundry/X.t.sol") and test("script/Deploy.s.sol")
    assert not test("src/connectors/X.sol")


def test_scope_suffix_match():
    m = diffscope._in_scope
    assert m("src/lib/BridgeBase.sol", ["bridge/src/lib/BridgeBase.sol"])
    assert m("contracts/tokenbridge/libraries/vault/MasterVault.sol", ["tokenbridge/libraries/vault/MasterVault.sol"])
    assert not m("src/lib/Maths.sol", ["src/lib/BridgeBase.sol"])
