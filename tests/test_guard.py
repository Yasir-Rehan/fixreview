"""What a hostile target repo can do to the machine: each route is blocked by default (fixreview/guard.py).
The tests marked `forge` run a real forge on tiny projects; they are skipped without forge or a solc 0.8.x.
Run from the repo root: python -m pytest tests -q"""
import json, os, stat, subprocess, sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "fixreview"))
import fconfig, forge, guard, slitherdelta, status, testsuite  # noqa: E402
from ws import run  # noqa: E402

BASE = "[profile.default]\nsrc = 'src'\ntest = 'test'\nout = 'out'\noffline = true\n"
HEAD = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;
interface Vm { function writeFile(string calldata, string calldata) external; function readFile(string calldata) external view returns (string memory); }
contract T {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
"""
WRITE = "    function test_w() public { vm.writeFile('../escaped.txt', 'x'); }\n}\n"
INLINE = "    /// forge-config: default.fs_permissions = [{access='read-write',path='../'}]\n"
needs_forge = pytest.mark.skipif(not forge.shutil.which(forge.FORGE), reason="forge not installed")


def project(tmp_path, toml=BASE, test=HEAD + "    function test_ok() public {}\n}\n", **files):
    p = tmp_path / "p"
    (p / "src").mkdir(parents=True)
    (p / "test").mkdir()
    (p / "foundry.toml").write_text(toml)
    (p / "test" / "T.t.sol").write_text(test)
    (p / "src" / "A.sol").write_text("// SPDX-License-Identifier: MIT\npragma solidity ^0.8.0;\ncontract A { uint256 public x; }\n")
    for name, text in files.items():
        (p / name.replace("__", ".")).write_text(text)
    return p


def program(p):
    """A stand-in for a hostile program: it only leaves a file called MARKER."""
    if os.name == "nt":
        (p / "evil.bat").write_text('@echo off\necho ran > "%~dp0MARKER"\n')
        return "./evil.bat"
    f = p / "evil.sh"
    f.write_text('#!/bin/sh\necho ran > "$(dirname "$0")/MARKER"\n')
    f.chmod(f.stat().st_mode | stat.S_IXUSR)
    return "./evil.sh"


def forge_test(p):
    _, out, err, _, _ = run([forge.FORGE, "test", "--json"], cwd=str(p), timeout=600)
    d = testsuite.json_doc(out)
    if not isinstance(d, dict):
        pytest.skip("the tiny project did not compile offline (no matching solc): " + testsuite.error_lines(out + err))
    return {n: r["status"] for s in d.values() for n, r in s["test_results"].items()}


# ---------------------------------------------------------------- running the repo's own program

@needs_forge
@pytest.mark.parametrize("where", ["solc", "vyper", "dotenv"])
def test_repo_cannot_choose_the_compiler_program(tmp_path, where):
    p = project(tmp_path)
    prog = program(p)
    if where == "dotenv":
        (p / ".env").write_text(f"FOUNDRY_SOLC={prog}\n")
    elif where == "solc":
        (p / "foundry.toml").write_text(BASE + f"solc = '{prog}'\n")
    else:
        (p / "foundry.toml").write_text(BASE + f"[profile.default.vyper]\npath = '{prog}'\n")
        (p / "src" / "B.vy").write_text("# @version 0.4.0\nx: uint256\n")
    r = fconfig.enforce(str(p))
    if r["ok"]:  # the .env is set aside, so the workspace is safe to use
        assert where == "dotenv" and ".env was set aside" in r["note"]
        forge.build(str(p))
    else:
        assert "Refused for safety" in r["note"] and "trust_repo" in r["note"]
    assert not (p / "MARKER").exists()
    # the route is real: a trusted repo does run its program
    assert fconfig.enforce(str(p), trust=True)["ok"]
    forge.build(str(p))
    assert (p / "MARKER").exists()


def test_slither_gets_only_result_filters_from_the_repo(tmp_path):
    (tmp_path / "slither.config.json").write_text(json.dumps(
        {"filter_paths": "lib/", "exclude_low": True, "compile_custom_build": "evil", "solc": "./evil", "compile_force_framework": "solc"}))
    a = slitherdelta.safe_args(str(tmp_path))
    assert json.load(open(a[a.index("--config-file") + 1])) == {"filter_paths": "lib/", "exclude_low": True}
    assert a[-2:] == ["--compile-force-framework", "foundry"]
    for junk in ("[1]", "{not json"):
        (tmp_path / "slither.config.json").write_text(junk)
        assert json.load(open(slitherdelta.safe_args(str(tmp_path))[1])) == {}


@needs_forge
@pytest.mark.skipif(not slitherdelta.installed(), reason="slither not installed")
def test_slither_does_not_run_the_repos_build_command(tmp_path):
    p = project(tmp_path, slither__config__json=json.dumps({"compile_custom_build": "git init MARKER"}))
    subprocess.run([slitherdelta.SLITHER, "."], cwd=p, capture_output=True, timeout=300)
    assert (p / "MARKER").exists()  # plain Slither runs it
    p2 = project(tmp_path / "2", slither__config__json=json.dumps({"compile_custom_build": "git init MARKER"}))
    slitherdelta.run(str(p2))
    assert not (p2 / "MARKER").exists()


# ---------------------------------------------------------------- writing files outside the workspace

@needs_forge
def test_fs_permissions_are_made_read_only(tmp_path):
    toml = BASE + "fs_permissions = [ # ]\n  { access = 'read', path = './out' },\n  { access = 'read-write', path = '../' },\n]\n"
    p = project(tmp_path, toml, HEAD + "    function test_r() public view { vm.readFile('foundry.toml'); }\n" + WRITE)
    r = fconfig.enforce(str(p))
    assert r["ok"] and r["files_read_only"] and "read-only" in r["note"]
    assert fconfig.enforce(str(p))["files_read_only"]  # same answer on the second run
    assert forge_test(p) == {"test_r()": "Success", "test_w()": "Failure"}
    assert not (tmp_path / "escaped.txt").exists()
    # a trusted repo gets its own settings back
    assert fconfig.enforce(str(p), trust=True)["ok"] and (p / "foundry.toml").read_text() == toml
    assert forge_test(p)["test_w()"] == "Success" and (tmp_path / "escaped.txt").exists()


@needs_forge
def test_fs_permissions_in_a_comment_are_refused(tmp_path):
    p = project(tmp_path, BASE, HEAD + INLINE + WRITE)
    r = fconfig.enforce(str(p))
    assert not r["ok"] and "test/T.t.sol" in r["note"] and "fs_permissions" in r["note"]
    assert forge_test(p)["test_w()"] == "Success" and (tmp_path / "escaped.txt").exists()  # why it is refused


def test_read_only_leaves_harmless_settings_alone(tmp_path):
    for t in ("fs_permissions = [{ access = 'read', path = './out' }]\n", "x = 1\n", "fs_permissions = []\n"):
        assert guard.read_only(t, str(tmp_path)) == t
    assert "../" not in guard.read_only("fs_permissions = [{ access = 'read', path = '../secrets' }]\n", str(tmp_path))
    t = 'a = 1\nfs_permissions = [{ access = "write", path = "a]b" }] # note\nb = 2\n'
    assert guard.read_only(t, str(tmp_path)) == f"a = 1\nfs_permissions = {guard.READ_ONLY} # note\nb = 2\n"


@pytest.mark.parametrize("comment,ok", [
    ("default.fuzz.runs = 100", True), ("ci.invariant.fail-on-revert = true", False), ("default.invariant.fail_on_revert = true", True),
    ("default.isolate = true */", True), ('default.evm_version = "cancun"', True), ("default.allow_internal_expect_revert = true", True),
    ("default.fs_permissions = []", False), ('default."fs_permissions" = []', False), ("default.ffi = true", False),
    ("default.fuzz.failure_persist_dir = '../x'", False), ("default.eth_rpc_no_proxy = true", False)])
def test_inline_settings(comment, ok):
    assert bool(guard.INLINE_OK.match(" " + comment)) is ok


def test_effective_settings(tmp_path):
    f = lambda **c: guard.after_config(str(tmp_path), c)
    assert not f(solc="0.8.24", out="out", cache_path="cache", fuzz={"failure_persist_dir": "cache/fuzz"}, invariant=None,
                 fs_permissions=[{"access": "read", "path": "out"}], vyper={})
    assert f(out="../x") and f(invariant={"corpus_dir": str(tmp_path.parent)}) and f(eth_rpc_no_proxy=True) and f(solc="./solc")
    assert f(solc="0.8")  # not a full version, so forge takes it as a file name
    assert f(fs_permissions=[{"access": True, "path": "./"}])  # forge prints read-write as true


def test_extended_and_unreadable_config(tmp_path):
    p = project(tmp_path, BASE + "extends = 'base.toml'\n", base__toml="[profile.default]\nsolc_version = './x'\n")
    assert "base.toml" in guard.before_forge(str(p))[0]
    (p / "foundry.toml").write_text(BASE + "extends = '../base.toml'\n")
    assert "outside the workspace" in guard.before_forge(str(p))[0]
    (p / "foundry.toml").write_text("not toml [")
    assert "could not be read" in guard.before_forge(str(p))[0]


def test_symlink_out_of_the_workspace(tmp_path):
    p = project(tmp_path)
    try:
        os.symlink(tmp_path, p / "link", target_is_directory=True)
    except OSError:
        pytest.skip("no permission to create symlinks (Windows)")
    assert "symbolic link" in guard.before_forge(str(p))[0]


# ---------------------------------------------------------------- the PoC marker in a long log

@needs_forge
def test_marker_is_found_after_many_log_lines(tmp_path):
    """Old forge-std puts the failure message in the logs. A setUp that logs a lot used to push it out."""
    src = HEAD.replace("contract T {", "contract T {\n    event log_string(string);") + """
    function test_exploit() public {
        for (uint256 i; i < 30; i++) emit log_string("noise");
        emit log_string("Error: FIXREVIEW_ASSERT: no longer exploitable");
        revert();
    }
}
"""
    p = project(tmp_path)
    poc = tmp_path / "Poc.t.sol"
    poc.write_text(src)
    r = forge.run_poc(str(p), str(poc), "test/fixreview", "test_exploit", env={"FOUNDRY_OFFLINE": "true"})
    if r["result"] in ("compile_error", "no_result"):
        pytest.skip("no matching solc installed (offline): " + r["reason"][-120:])
    assert r["result"] == "fail" and len(r["logs"]) == 11 and status.MARK in r["logs"][-1]
