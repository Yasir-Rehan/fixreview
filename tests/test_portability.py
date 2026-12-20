"""Cross-platform behaviour: tool lookup, timeouts that kill the whole process tree, byte-exact mutants.
Run from the repo root: python -m pytest tests -q"""
import importlib.util, os, subprocess, sys, time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "fixreview"))
import forge, slitherdelta, ws  # noqa: E402


def test_slither_venv_layout_per_os(monkeypatch):
    monkeypatch.setattr(slitherdelta.shutil, "which", lambda _: None)
    monkeypatch.setattr(slitherdelta.os.path, "isfile", lambda _: False)
    assert slitherdelta.find_slither({}, nt=True).endswith(os.path.join("Scripts", "slither.exe"))
    assert slitherdelta.find_slither({}, nt=False).endswith(os.path.join("bin", "slither"))


def test_slither_falls_back_to_path(monkeypatch):
    monkeypatch.setattr(slitherdelta.os.path, "isfile", lambda _: False)
    monkeypatch.setattr(slitherdelta.shutil, "which", lambda n: "/usr/local/bin/" + n)
    assert slitherdelta.find_slither({}, nt=False) == "/usr/local/bin/slither"


def test_slither_env_override(monkeypatch, tmp_path):
    monkeypatch.setattr(slitherdelta.shutil, "which", lambda n: "/opt/bin/" + n)
    assert slitherdelta.find_slither({"FIXREVIEW_SLITHER": "slither"}) == "/opt/bin/slither"  # bare name: PATH lookup
    p = str(tmp_path / "s" / "slither")
    assert slitherdelta.find_slither({"FIXREVIEW_SLITHER": p}) == os.path.abspath(p)


def test_forge_lookup_order(tmp_path):
    for d in ("fd", "xdg/.foundry"):
        (tmp_path / d / "bin").mkdir(parents=True)
        (tmp_path / d / "bin" / ("forge" + forge.EXE)).write_text("")
    fd, xdg = str(tmp_path / "fd"), str(tmp_path / "xdg")
    assert forge.find_forge({"FOUNDRY_DIR": fd, "XDG_CONFIG_HOME": xdg}).startswith(fd)
    assert forge.find_forge({"XDG_CONFIG_HOME": xdg}).startswith(xdg)


def test_timeout_kills_grandchildren():
    # the child starts a grandchild that holds stdout/stderr for 60 s; without a tree kill,
    # communicate() after the timeout waits for the grandchild
    code = ("import subprocess, sys, time; "
            "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); time.sleep(60)")
    t0 = time.time()
    rc, out, _ = ws.sh([sys.executable, "-c", code], timeout=2)
    assert rc == 124 and "TIMEOUT" in out
    assert time.time() - t0 < 20


def _load_make_mutants():
    p = os.path.join(HERE, "..", "cases", "dev", "mutants", "make_mutants.py")
    if not os.path.exists(p):
        pytest.skip("cases/ not present (e.g. the Docker image without the repo mounted)")
    spec = importlib.util.spec_from_file_location("make_mutants", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)  # import only: main() is not run
    return m


def _git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True,
                          env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                                   GIT_COMMITTER_EMAIL="t@t")).stdout


def test_mutant_changes_only_the_mutated_line(tmp_path):
    """Regression: on Windows the old text-mode stdin turned every LF into CRLF, so a one-line mutant
    rewrote the whole file (46/46 lines in the Taraxa pack)."""
    mm = _load_make_mutants()
    repo = str(tmp_path / "r")
    os.makedirs(repo)
    _git(repo, "init", "-q")
    _git(repo, "config", "core.autocrlf", "false")
    src = b"contract A {\n    function f() external {\n        x = 1;\n    }\n}\n"
    open(os.path.join(repo, "A.sol"), "wb").write(src)
    _git(repo, "add", "A.sol")
    _git(repo, "commit", "-q", "-m", "base")
    base, c = mm.make("M-test", repo, "HEAD", "A.sol", "x = 1;", "x = 2;", "weaken")
    assert _git(repo, "show", f"{c}:A.sol") == src.replace(b"x = 1;", b"x = 2;")
    stat = _git(repo, "diff", "--numstat", base, c).decode().split()
    assert stat[:2] == ["1", "1"]
    # deterministic: same inputs give the same commit on every OS
    assert mm.make("M-test", repo, base, "A.sol", "x = 1;", "x = 2;", "weaken")[1] == c
