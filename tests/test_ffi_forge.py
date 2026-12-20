"""FFI with a real forge: if fixreview reports ffi off, a test that calls vm.ffi must actually be refused.
Needs forge and an already-installed solc 0.8.x (the project is compiled offline); skipped otherwise.
Run from the repo root: python -m pytest tests -q"""
import json, os, shutil, sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fixreview"))
import fconfig, forge, testsuite  # noqa: E402
from ws import run  # noqa: E402

TOML = "[profile.default]\nsrc = 'src'\ntest = 'test'\nout = 'out'\noffline = true\nffi = true\n"
TEST = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;
interface Vm { function ffi(string[] calldata) external returns (bytes memory); }
contract FfiTest {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    function test_ffi() public {
        string[] memory c = new string[](2);
        c[0] = "git";
        c[1] = "--version";
        vm.ffi(c);
    }
}
"""


def _project(tmp_path):
    if not (os.path.isfile(forge.FORGE) or shutil.which(forge.FORGE)):
        pytest.skip("forge not installed")
    (tmp_path / "src").mkdir()
    (tmp_path / "test").mkdir()
    (tmp_path / "foundry.toml").write_text(TOML)
    (tmp_path / "test" / "Ffi.t.sol").write_text(TEST)
    return str(tmp_path)


def _run_ffi_test(path):
    rc, out, err, _, _ = run([forge.FORGE, "test", "--json"], cwd=path, timeout=600)
    d = testsuite.json_doc(out)
    if not isinstance(d, dict):
        pytest.skip("the tiny project did not compile offline (no matching solc installed): " + testsuite.error_lines(out + err))
    return d["test/Ffi.t.sol:FfiTest"]["test_results"]["test_ffi()"]


def test_ffi_reported_off_is_really_off(tmp_path):
    path = _project(tmp_path)
    r = fconfig.enforce_ffi(path)
    assert r["ok"] and r["effective"] is False and r["note"].startswith("FFI: off.")
    res = _run_ffi_test(path)
    assert res["status"] == "Failure" and "FFI is disabled" in (res.get("reason") or ""), res
    # and when the manifest allows it, the same test really runs the command
    assert fconfig.enforce_ffi(path, allow=True)["effective"] is True
    assert _run_ffi_test(path)["status"] == "Success"


def test_forge_ignores_foundry_ffi_env(tmp_path):
    """Documents why fixreview edits foundry.toml: FOUNDRY_FFI=false in the environment does not turn ffi off
    (Forge 1.10.1). If a future Forge honours the variable, this test fails and the docs should be revisited."""
    path = _project(tmp_path)
    cfg, err = fconfig.forge_config(path, env={"FOUNDRY_FFI": "false"})
    assert cfg is not None, err
    assert cfg["ffi"] is True
