"""Nested submodules that git itself cannot place (path too long on Windows) are fetched another way, at the pinned
commit. Run from the repo root: python -m pytest tests -q"""
import os, subprocess, sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixreview"))
import ws  # noqa: E402

ID = dict(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


def git(cwd, *a):
    return subprocess.run(["git", "-c", "protocol.file.allow=always", "-C", str(cwd), *a], check=True, capture_output=True,
                          text=True, env=dict(os.environ, **ID)).stdout.strip()


def make(d, text, sub=None, url=None):
    d.mkdir()
    git(d, "init", "-q")
    (d / "F.sol").write_text(text)
    if sub:
        git(d, "submodule", "add", "-q", sub.as_posix(), "lib/" + sub.name)
        if url:
            git(d, "config", "-f", ".gitmodules", f"submodule.lib/{sub.name}.url", url)
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "x")
    return d


def test_nested_submodules_are_filled_at_the_pin(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")  # local test repos only
    monkeypatch.setitem(ws.ENV, "GIT_ALLOW_PROTOCOL", "file")
    c = make(tmp_path / "c", "c1")
    b = make(tmp_path / "b", "b1", c)
    a = make(tmp_path / "a", "a1", b)
    (c / "F.sol").write_text("c2: newer than the pin")
    git(c, "commit", "-qam", "newer")
    top = tmp_path / "top"
    git(tmp_path, "clone", "-q", a.as_posix(), "top")  # nothing below is checked out yet
    assert not (top / "lib/b/F.sol").exists()
    assert ws.fill_nested(str(top)) == []
    assert (top / "lib/b/F.sol").read_text() == "b1" and (top / "lib/b/lib/c/F.sol").read_text() == "c1"


def test_unreachable_submodule_is_reported(tmp_path):
    b = make(tmp_path / "b", "b1")
    a = make(tmp_path / "a", "a1", b, url=(tmp_path / "gone").as_posix())
    git(tmp_path, "clone", "-q", a.as_posix(), "top")
    assert ws.fill_nested(str(tmp_path / "top")) == ["lib/b"]


def test_submodule_url_cannot_run_a_command(tmp_path):
    b = make(tmp_path / "b", "b1")
    marker = tmp_path / "MARKER"
    a = make(tmp_path / "a", "a1", b, url=f"ext::git init {marker.as_posix()}")
    git(tmp_path, "clone", "-q", a.as_posix(), "top")
    assert ws.fill_nested(str(tmp_path / "top")) == ["lib/b"] and not marker.exists()


@pytest.mark.parametrize("url,parent,want", [
    ("https://x.y/a", "https://h/o/r", "https://x.y/a"), ("../s.git", "https://h/o/r.git", "https://h/o/s.git"),
    ("./s", "git@h:o/r", "git@h:o/r/s")])
def test_relative_urls(url, parent, want):
    assert ws._abs_url(url, parent) == want


def test_submodule_path_cannot_leave_the_repo(tmp_path, monkeypatch):
    (tmp_path / "r").mkdir()
    (tmp_path / "r" / ".gitmodules").write_text("x")
    conf = "submodule.a.path ../victim\nsubmodule.a.url u\nsubmodule.b.path lib/ok\nsubmodule.b.url u\n"
    pins = "".join(f"160000 commit {'1' * 40}\t{p}\n" for p in ("../victim", "lib/ok"))
    monkeypatch.setattr(ws, "_git", lambda cwd, *a, **k: (0, conf if a[0] == "config" else pins, ""))
    assert [p for p, _, _ in ws._submodules(str(tmp_path), "HEAD", str(tmp_path / "r" / ".gitmodules"))] == ["lib/ok"]
