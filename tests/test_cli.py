"""A first-time user's mistakes give one clear message, not a traceback.
Run from the repo root: python -m pytest tests -q"""
import os, subprocess, sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "..", "fixreview", "cli.py")
sys.path.insert(0, os.path.join(HERE, "..", "fixreview"))
import cli, forge, slitherdelta  # noqa: E402


def go(*args, **env):
    p = subprocess.run([sys.executable, "-I", CLI, *args], capture_output=True, text=True, env=dict(os.environ, **env))
    assert "Traceback" not in p.stderr, p.stderr
    return p.returncode, p.stdout + p.stderr


def manifest(tmp_path, clone, extra=""):
    m = tmp_path / "m.toml"
    m.write_text(f"[project]\nname = 'x'\nrepo = 'https://example.invalid/x'\nclone = '{clone}'\naudited = 'abc1234'\n"
                 f"[[finding]]\nid = 'F-1'\nfix = 'abc1234'\n{extra}")
    return str(m)


def test_bad_manifests(tmp_path):
    rc, out = go("run", str(tmp_path / "none.toml"))
    assert rc == 1 and "manifest not found" in out
    (tmp_path / "bad.toml").write_text("[project\n")
    assert "not valid TOML" in go("run", str(tmp_path / "bad.toml"))[1]
    (tmp_path / "empty.toml").write_text("[project]\nname = 'x'\n")
    out = go("run", str(tmp_path / "empty.toml"))[1]
    assert "[project] clone" in out and "[project] audited" in out


def test_missing_clone_prints_the_command(tmp_path):
    rc, out = go("run", manifest(tmp_path, "${FIXREVIEW_CLONES}/x"), FIXREVIEW_CLONES=str(tmp_path / "c"))
    assert rc == 1 and "git clone https://example.invalid/x" in out


def test_unknown_finding_and_missing_poc(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    m = manifest(tmp_path, repo.as_posix(), "poc = 'nope.t.sol'\n")
    assert "This manifest has: F-1" in go("run", m, "--finding", "F-9")[1]
    assert "poc file not found" in go("run", m)[1]


def test_missing_tools_are_named(monkeypatch, tmp_path):
    monkeypatch.setattr(slitherdelta, "SLITHER", str(tmp_path / "slither"))
    monkeypatch.setattr(forge, "FORGE", str(tmp_path / "forge"))
    bad = " ".join(cli.tool_problems())
    assert "getfoundry.sh" in bad and "--no-slither" in bad
    assert "Slither" not in " ".join(cli.tool_problems(use_slither=False))


def test_no_slither_does_not_need_slither(monkeypatch, tmp_path):
    monkeypatch.setattr(slitherdelta, "SLITHER", str(tmp_path / "slither"))
    if not cli.found(forge.FORGE):
        pytest.skip("forge not installed")
    assert cli.toolchain(use_slither=False)["slither"] == "not used"


def test_unknown_commit(tmp_path):
    if cli.tool_problems(use_slither=False):
        pytest.skip("forge not installed")
    repo = tmp_path / "r"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    rc, out = go("run", manifest(tmp_path, repo.as_posix()), "--no-slither")
    assert rc == 1 and "audited commit abc1234 not found" in out


def test_shell_scripts_keep_unix_line_endings():
    """The Docker entrypoint did not start when the repo was cloned on Windows (CRLF)."""
    root = os.path.join(HERE, "..")
    f = os.path.join(root, "docker", "entrypoint.sh")
    if not os.path.exists(os.path.join(root, ".gitattributes")):
        pytest.skip("not a checkout")
    assert "*.sh text eol=lf" in open(os.path.join(root, ".gitattributes"), encoding="utf8").read()
    assert b"\r" not in open(f, "rb").read()
