"""Unit tests for the fix impact report (Phase 6): diff logic of each check on synthetic fixtures, the FFI
switch, manifest settings, and determinism of the rendered report. No forge, Slither or network needed.
Run from the repo root: python -m pytest tests -q"""
import copy, json, os, random, re, sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fixreview"))
import diffcov, fconfig, impact, layout, surface, testsuite  # noqa: E402

# ----------------------------------------------------------------------------- test-suite diff

A = {"test/T.t.sol:T.test_keep": {"status": "PASS", "reason": ""},
     "test/T.t.sol:T.test_breaks": {"status": "PASS", "reason": ""},
     "test/T.t.sol:T.test_heals": {"status": "FAIL", "reason": "x"},
     "test/T.t.sol:T.test_old_name": {"status": "PASS", "reason": ""},
     "test/T.t.sol:T.test_gone": {"status": "PASS", "reason": ""},
     "test/Old.t.sol:M.test_moved": {"status": "PASS", "reason": ""},
     "test/S.t.sol:S.test_setup": {"status": "PASS", "reason": ""}}
B = {"test/T.t.sol:T.test_keep": {"status": "PASS", "reason": ""},
     "test/T.t.sol:T.test_breaks": {"status": "FAIL", "reason": "NotAllowed()"},
     "test/T.t.sol:T.test_heals": {"status": "PASS", "reason": ""},
     "test/T.t.sol:T.test_new_name": {"status": "PASS", "reason": ""},
     "test/T.t.sol:T.test_added": {"status": "FAIL", "reason": "boom"},
     "test/New.t.sol:M.test_moved": {"status": "PASS", "reason": ""},
     "test/S.t.sol:S.test_setup": {"status": "NOT_RUN", "reason": "setUp failed: x"}}
SRC_A = "contract T {\n    function test_old_name() public {\n        assertEq(f(1), 2); // old\n    }\n}\n"
SRC_B = "contract T {\n    function test_new_name() public {\n        assertEq(f(1),  2);\n    }\n}\n"


def test_tests_diff_categories():
    d = testsuite.diff(A, B, lambda f: SRC_A if f == "test/T.t.sol" else None, lambda f: SRC_B if f == "test/T.t.sol" else None)
    cat = {r["test"]: r["category"] for r in d["rows"]}
    assert cat["test/T.t.sol:T.test_breaks"] == "PASS->FAIL"  # the headline: newly failing
    assert cat["test/T.t.sol:T.test_heals"] == "FAIL->PASS"
    assert cat["test/S.t.sol:S.test_setup"] == "PASS->FAIL"  # setUp now fails: NOT_RUN counts as failing
    assert cat["test/T.t.sol:T.test_added"] == "added"
    assert cat["test/T.t.sol:T.test_gone"] == "removed"
    ren = {r["test"]: (r["was"], r["how"]) for r in d["rows"] if r.get("was")}
    assert ren["test/T.t.sol:T.test_new_name"] == ("test/T.t.sol:T.test_old_name", "renamed")  # same body
    assert ren["test/New.t.sol:M.test_moved"] == ("test/Old.t.sol:M.test_moved", "moved")
    k = d["counts"]
    assert (k["PASS->FAIL"], k["FAIL->PASS"], k["added"], k["added_failing"], k["removed"], k["renamed"]) == (2, 1, 1, 1, 1, 2)


def test_tests_diff_rows_are_sorted_and_stable():
    d1 = testsuite.diff(A, B)
    shuffled = lambda x: dict(random.Random(7).sample(sorted(x.items()), len(x)))
    d2 = testsuite.diff(shuffled(A), shuffled(B))
    assert d1 == d2
    assert d1["rows"][0]["category"] == "PASS->FAIL"


def test_run_suite_marks_tests_of_a_failed_setup_not_run(monkeypatch):
    listing = {"test/T.t.sol": {"T": ["test_a", "test_b"]}, "test/U.t.sol": {"U": ["testFuzz_c"], "AbstractBase": ["test_inherited"]}}
    results = {"test/T.t.sol:T": {"test_results": {"setUp()": {"status": "Failure", "reason": "<3>WSL (123 - Relay) ERROR: no bash"}}},
               "test/U.t.sol:U": {"test_results": {"testFuzz_c(uint256)": {"status": "Failure", "reason": "counterexample"}}}}
    calls = []

    def fake_run(cmd, cwd=None, timeout=0, env=None):
        calls.append(cmd)
        return 0, "Compiling...\n" + json.dumps(listing if "--list" in cmd else results), "", 1.0, False
    monkeypatch.setattr(testsuite, "run", fake_run)
    r = testsuite.run_suite("/ws", fuzz_seed="0x1")
    assert r["ok"]
    assert r["tests"]["test/T.t.sol:T.test_a"] == {"status": "NOT_RUN", "reason": "setUp failed: no bash"}
    assert r["tests"]["test/U.t.sol:U.testFuzz_c"]["status"] == "FAIL"
    assert "test/U.t.sol:AbstractBase.test_inherited" not in r["tests"] and r["listed_not_run"] == 1  # abstract: never run
    assert "--fuzz-seed" in calls[1] and calls[1][calls[1].index("--fuzz-seed") + 1] == "0x1"


def test_run_suite_build_failure_is_unavailable(monkeypatch):
    monkeypatch.setattr(testsuite, "run", lambda *a, **k: (1, "", "Error (7576): Undeclared identifier.\nCompiler run failed", 1.0, False))
    r = testsuite.run_suite("/ws")
    assert not r["ok"] and "does not build" in r["reason"] and "Undeclared" in r["reason"]


def test_filter_keys_are_checked():
    assert testsuite.filter_args({"no_match_path": "test/fork/**"}) == ["--no-match-path", "test/fork/**"]
    with pytest.raises(ValueError):
        testsuite.filter_args({"match": "x"})


# ----------------------------------------------------------------------------- diff coverage

LCOV = "TN:\nSF:src/A.sol\nDA:10,3\nDA:11,0\nDA:12,0\nDA:14,1\nDA:15,0\nend_of_record\nSF:src/B.sol\nDA:1,1\nend_of_record\n"


def test_uncovered_new_line_is_reported():
    cov = {f: {str(k): v for k, v in d.items()} for f, d in diffcov.parse_lcov(LCOV).items()}
    changed = {"src/A.sol": {"lines": [9, 10, 11, 12, 13, 15], "in_scope": True, "changed": 6, "note": ""},
               "src/C.sol": {"lines": [1], "in_scope": False, "changed": 1, "note": ""}}
    r = diffcov.intersect(cov, changed)
    a = r["files"][0]
    assert (a["executable"], a["covered"], a["uncovered"]) == (4, 1, 3)
    assert a["uncovered_ranges"] == [[11, 12], [15, 15]]  # 13 and 14 are not both changed+executable
    c = r["files"][1]
    assert c["executable"] is None and "no coverage data" in c["note"]
    assert r["totals"]["uncovered"] == 3


def test_map_lines_through_later_edits():
    # later diff: line 3 replaced by 2 lines, 1 line inserted after line 7
    hunks = [(3, 1, 3, 2), (7, 0, 9, 1)]
    m = diffcov.map_lines([1, 3, 5, 8], hunks)
    assert m == {1: 1, 5: 6, 8: 10}  # 3 changed again -> dropped


def test_changed_lines_uses_new_ranges():
    d = {"head": "h", "files": [{"path": "src/A.sol", "kind": "source", "in_scope": True, "new_ranges": [[3, 4], [9, 9]]},
                                {"path": "test/A.t.sol", "kind": "test", "in_scope": False, "new_ranges": [[1, 1]]}]}
    assert diffcov.changed_lines(d) == {"src/A.sol": {"lines": [3, 4, 9], "in_scope": True, "changed": 3, "note": ""}}


# ----------------------------------------------------------------------------- attack surface


def _fn(decl, vis, mods=(), calls=(), payable=False, sd=False, file=None):
    return {"declarer": decl, "declarer_file": file or f"src/{decl}.sol", "visibility": vis, "modifiers": list(mods),
            "calls": list(calls), "selfdestruct": sd, "payable": payable}


def _surf(funcs, name="Vault"):
    return {"contracts": {name: {"file": f"src/{name}.sol", "most_derived": True, "kind": "contract", "functions": funcs},
                          "IVault": {"file": "src/IVault.sol", "most_derived": True, "kind": "interface", "functions": {"x()": _fn("IVault", "external")}}}}


def test_removed_only_owner_is_flagged_as_access_control():
    a = _surf({"setFee(uint256)": _fn("Vault", "external", ["onlyOwner"]), "deposit()": _fn("Vault", "external", payable=True)})
    b = _surf({"setFee(uint256)": _fn("Vault", "external", []), "deposit()": _fn("Vault", "external", payable=True)})
    ch = surface.diff(a, b)
    assert [(c["change"], c["function"], c["detail"], c["access_control"]) for c in ch] == [
        ("modifier_removed", "setFee(uint256)", "onlyOwner", True)]


def test_surface_changes():
    a = _surf({"lock()": _fn("Logic", "public", payable=True, file="src/Logic.sol"),
               "old()": _fn("Vault", "external"), "_h()": _fn("Vault", "internal"),
               "run(address)": _fn("Vault", "external", ["onlyRole"])})
    b = _surf({"lock(uint256)": _fn("Logic", "public", calls=["msg.sender.call{value}"], payable=True, file="src/Logic.sol"),
               "_h()": _fn("Vault", "public"), "fresh()": _fn("Vault", "external", payable=True),
               "run(address)": _fn("Vault", "external", ["onlyRole"], calls=["target.delegatecall", "token.transfer"], sd=True)})
    got = {(c["change"], c["function"], c["detail"]) for c in surface.diff(a, b)}
    assert ("signature_changed", "lock(uint256)", "lock() -> lock(uint256)") in got
    assert ("low_level_call_added", "lock(uint256)", "msg.sender.call{value}") in got  # compared across the signature change
    assert ("function_removed", "old()", "no longer present") in got
    assert ("function_added", "fresh()", "no modifiers") in got
    assert ("function_added", "_h()", "now public (was internal); no modifiers") in got
    assert ("visibility_changed", "_h()", "internal -> public") in got
    assert ("delegatecall_added", "run(address)", "target.delegatecall") in got
    assert ("external_call_added", "run(address)", "token.transfer") in got
    assert ("selfdestruct_added", "run(address)", "selfdestruct") in got
    assert not any(c[1] == "x()" for c in got)  # interfaces are not attack surface


def test_surface_maps_changes_to_finding_scope():
    ch = [{"change": "modifier_removed", "contract": "Vault", "function": "setFee(uint256)", "file": "src/Vault.sol"},
          {"change": "function_added", "contract": "Other", "function": "f()", "file": "src/Other.sol"}]
    surface.map_to_findings(ch, [("F-1", ["src/Vault.sol"], ["setFee"]), ("F-2", ["src/Vault.sol"], ["withdraw"])])
    assert ch[0]["findings"] == ["F-1"] and ch[1]["findings"] == []


TABLE = """
Contract Vault
Contract vars: ['fee']
Inheritance:: ['Base']

+------------------+------------+---------------+--------+-------+-------------------------------------+-----------------------------------------------+-----------------------+
| Function         | Visibility | Modifiers     | Read   | Write | Internal Calls                      | External Calls                                | Cyclomatic Complexity |
+------------------+------------+---------------+--------+-------+-------------------------------------+-----------------------------------------------+-----------------------+
| pay(address)     | external   | ['onlyOwner'] | ['fee']| []    | ['SOLIDITY_CALL selfdestruct(a)']   | ['a.call{value: fee}()', 'abi.encode(x|y)']   | 2                     |
|                  |            |               |        |       |                                     | ['IERC20(t).transfer(a,1)']                   |                       |
| f()              | public     | []            | []     | []    | []                                  | []                                            | 1                     |
+------------------+------------+---------------+--------+-------+-------------------------------------+-----------------------------------------------+-----------------------+
"""


def test_text_table_parser_handles_multiline_cells_and_pipes():
    (title, header, rows), = [t for t in surface.parse_tables(TABLE)]
    assert title == "Contract Vault" and header[0] == "Function" and len(rows) == 2
    assert surface._lists(rows[0][6]) == ["a.call{value: fee}()", "abi.encode(x|y)", "IERC20(t).transfer(a,1)"]
    assert surface.callee("a.call{value: fee, gas: 5}()") == "a.call{gas,value}"
    assert surface.callee("IERC20(t).transfer(a,1)") == "IERC20(t).transfer"


# ----------------------------------------------------------------------------- storage layout


def _row(label, slot, off=0, typ="uint256", contract="Vault", ns=""):
    return {"contract": contract, "label": label, "slot": str(slot), "offset": off, "type": typ, "namespace": ns}


def test_inserted_storage_variable_is_flagged():
    a = [_row("owner", 0, typ="address"), _row("fee", 1), _row("__gap", 2, typ="uint256[48]")]
    b = [_row("owner", 0, typ="address"), _row("paused", 1, typ="bool"), _row("fee", 2), _row("__gap", 3, typ="uint256[47]")]
    got = [(c["change"], c["variable"]) for c in layout.diff(a, b)]
    assert ("inserted_before_existing", "Vault.paused") in got
    assert ("shifted", "Vault.fee") in got and ("shifted", "Vault.__gap") in got
    assert ("gap_changed", "Vault.__gap") in got
    assert got[0][0] == "inserted_before_existing"


def test_layout_removed_type_changed_appended_reordered():
    a = [_row("a", 0), _row("b", 1), _row("c", 2)]
    b = [_row("b", 0), _row("a", 1, typ="int256"), _row("d", 5)]
    got = {(c["change"], c["variable"]) for c in layout.diff(a, b)}
    assert ("removed", "Vault.c") in got
    assert ("type_changed", "Vault.a") in got
    assert ("appended", "Vault.d") in got
    assert ("reordered", "(regular storage)") in got


def test_namespaced_storage_does_not_hide_appends():
    ns = "openzeppelin.storage.Initializable"
    huge = "108904022758810753673719992590105913556127789646572562039383141376366747609600"
    a = [_row("x", 0), _row(f"{ns}._initialized", huge, typ="uint64", contract="Initializable", ns=ns)]
    b = [_row("x", 0), _row("y", 1), _row(f"{ns}._initialized", huge, typ="uint64", contract="Initializable", ns=ns)]
    assert [(c["change"], c["variable"]) for c in layout.diff(a, b)] == [("appended", "Vault.y")]


def test_layout_normalize_strips_ast_ids_and_reads_structs():
    lay = {"storage": [{"contract": "src/V.sol:V", "label": "s", "slot": "0", "offset": 0, "type": "t_struct(S)12_storage"}],
           "types": {"t_struct(S)12_storage": {"label": "struct V.S", "members": [
               {"label": "a", "slot": "0", "offset": 0, "type": "t_contract(Token)99"}]}, "t_contract(Token)99": {"label": "contract Token"}}}
    (r,) = layout.normalize(lay)
    assert r["type"] == "struct V.S {a: contract Token @0+0}" and r["contract"] == "V"


# ----------------------------------------------------------------------------- FFI switch and settings


def test_ffi_is_turned_off_in_the_workspace_and_restored_when_allowed(tmp_path, monkeypatch):
    """Regression: FOUNDRY_FFI=false in the environment does not override ffi = true in foundry.toml."""
    toml = tmp_path / "foundry.toml"
    toml.write_bytes(b"[profile.default]\nffi = true\nsrc = 'src'\n[profile.ci]\n  ffi=true\n")
    eff = lambda p, env=None, fb=None, full=False: ({"ffi": "ffi = true" in toml.read_text().replace("ffi=true", "ffi = true")}, "")
    monkeypatch.setattr(fconfig, "forge_config", eff)
    r = fconfig.enforce_ffi(str(tmp_path))
    assert r["ok"] and r["patched"] and r["effective"] is False and "set ffi = false" in r["note"]
    assert toml.read_bytes() == b"[profile.default]\nffi = false\nsrc = 'src'\n[profile.ci]\n  ffi=false\n"
    assert fconfig.enforce_ffi(str(tmp_path))["ok"]  # idempotent
    r = fconfig.enforce_ffi(str(tmp_path), allow=True)
    assert r["ok"] and r["effective"] is True and b"ffi = true" in toml.read_bytes()


def test_ffi_not_confirmed_off_blocks_the_workspace(tmp_path, monkeypatch):
    (tmp_path / "foundry.toml").write_text("[profile.default]\nffi = true\n")
    monkeypatch.setattr(fconfig, "forge_config", lambda *a, **k: ({"ffi": True}, ""))
    r = fconfig.enforce_ffi(str(tmp_path))
    assert not r["ok"] and "could not be confirmed off" in r["note"]


def test_sandbox_env_blocks_network(monkeypatch):
    monkeypatch.setenv("MAINNET_RPC_URL", "https://example.invalid")
    e = fconfig.sandbox_env({"FOUNDRY_ISOLATE": "false"})
    assert e["HTTPS_PROXY"] == e["HTTP_PROXY"] == fconfig.DEAD_PROXY and e["MAINNET_RPC_URL"] == ""
    assert e["FOUNDRY_ISOLATE"] == "false"


def test_impact_settings_defaults_and_validation():
    s = impact.settings({})
    assert all(s[c]["enabled"] for c in impact.CHECKS)
    s = impact.settings({"impact": {"tests": {"filter": {"no_match_path": "test/fork/*"}}, "layout": {"enabled": False}}})
    assert s["coverage"]["filter"] == {"no_match_path": "test/fork/*"} and not s["layout"]["enabled"]
    with pytest.raises(ValueError):
        impact.settings({"impact": {"fuzz": {}}})
    with pytest.raises(ValueError):
        impact.settings({"impact": {"tests": {"timeout": 5}}})


# ----------------------------------------------------------------------------- report determinism and wording


def _fixture():
    td = testsuite.diff(A, B)
    cov = diffcov.intersect({"src/A.sol": {"10": 1, "11": 0}}, {"src/A.sol": {"lines": [10, 11], "in_scope": True, "changed": 2, "note": ""}})
    ch = surface.map_to_findings(surface.diff(_surf({"setFee(uint256)": _fn("Vault", "external", ["onlyOwner"])}),
                                              _surf({"setFee(uint256)": _fn("Vault", "external")})), [("F-1", ["src/Vault.sol"], [])])
    lay = layout.diff([_row("fee", 0)], [_row("paused", 0, typ="bool"), _row("fee", 1)])
    pair = {"audited": "a" * 40, "fix": "b" * 40, "findings": ["F-1"],
            "tests": {"state": "OK", **td}, "coverage": {"state": "OK", "tests_failed_during_coverage": False, "findings": {"F-1": cov}},
            "surface": {"state": "OK", "changes": ch, "warnings": []},
            "layout": {"state": "OK", "changed_files": ["src/Vault.sol"], "note": "",
                       "contracts": [{"contract": "src/Vault.sol:Vault", "state": "OK", "variables": 2, "upgradeable": ["UUPSUpgradeable"], "changes": lay}]}}
    pair2 = {"audited": "a" * 40, "fix": "c" * 40, "findings": ["F-2"],
             "tests": {"state": "TESTS_UNAVAILABLE", "reason": "fix: the test suite does not build: Error (1)"},
             "coverage": {"state": "COVERAGE_UNAVAILABLE", "reason": "fix: forge coverage produced no report: stack too deep"},
             "surface": {"state": "SURFACE_UNAVAILABLE", "reason": "fix: Slither did not complete"},
             "layout": {"state": "LAYOUT_UNAVAILABLE", "reason": "fix: forge inspect failed", "contracts": []}}
    res = [{"finding": {"id": "F-1", "severity": "High"}, "audited": "a" * 40, "replay": "b" * 40, "status": "MITIGATED",
            "status_reason": "fix: reverts", "diff": {"flags": [("UNRELATED_FILE", "src/X.sol", "x")]},
            "slither": {"ok": True, "base_count": 3, "head_count": 3, "introduced": [], "removed": []}, "seconds": 12, "generated": "2026-01-01"},
           {"finding": {"id": "F-2", "severity": "Low"}, "audited": "a" * 40, "replay": "c" * 40, "no_poc": True, "status": "NO_POC",
            "status_reason": "no PoC supplied", "diff": {"flags": []}, "slither": None}]
    doc = {"settings": impact.settings({}), "toolchain": {"line": "fixreview 0.2.0, forge 1.10.1"}, "overrides": ["FFI: off."],
           "commits": {"a" * 40: {"forge_config": {"solc": "0.8.24", "ffi": False}, "ffi": "FFI: off."}},
           "pairs": [pair, pair2]}
    doc["summary"] = impact.summarize(doc["pairs"], res)
    return doc, res


def test_report_is_deterministic():
    doc, res = _fixture()
    md1 = impact.render("demo", doc, res)
    j1 = json.dumps(impact.strip_volatile({"findings": res, "impact": doc}), sort_keys=True, indent=1)
    doc2, res2 = copy.deepcopy(doc), copy.deepcopy(res)
    res2[0]["seconds"], res2[0]["generated"] = 99, "2027-12-31"  # run-dependent fields must not matter
    assert impact.render("demo", doc2, res2) == md1
    assert json.dumps(impact.strip_volatile({"findings": res2, "impact": doc2}), sort_keys=True, indent=1) == j1
    assert '"seconds":' not in j1 and '"generated":' not in j1


def test_report_content_and_wording():
    doc, res = _fixture()
    md = impact.render("demo", doc, res)
    for needle in ("**2 newly failing**", "1 of them failing at the fix commit", "TESTS_UNAVAILABLE", "COVERAGE_UNAVAILABLE", "SURFACE_UNAVAILABLE", "LAYOUT_UNAVAILABLE",
                   "stack too deep", "modifier_removed (AC)", "inserted_before_existing", "relevant mainly for upgradeable contracts",
                   "| F-1 | `src/A.sol` | yes | 2 | 2 | 1 | 11 |", "exploitability not assessed"):
        assert needle in md, needle
    assert not re.search(r"\b(bugs?|vulnerab\w*|secure|insecure)\b", md, re.I)
