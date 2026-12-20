"""Workspaces: one cached git worktree per (repo, commit), submodules initialised, optional install step."""
import os, posixpath, re, shutil, signal, stat, subprocess, sys, tempfile, time

import guard

# NoDefault...: on Windows, cmd.exe would otherwise run an npx.cmd or git.exe that sits in the target repo
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", NoDefaultCurrentDirectoryInExePath="1")
ENV["PATH"] = os.path.expanduser("~/.foundry/bin") + os.pathsep + ENV.get("PATH", "")


def _kill_tree(p):
    """Kill the process and everything it started (forge -> solc, npx -> yarn -> node)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGKILL)  # the child leads its own session (start_new_session)
    except (OSError, ProcessLookupError):
        p.kill()


def run(cmd, cwd=None, timeout=900, env=None):
    """Run a command; keep stdout and stderr apart. Returns (rc, stdout, stderr, seconds, timed_out).
    On timeout the whole process tree is killed (forge -> solc, npx -> yarn -> node)."""
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         env=dict(ENV, **(env or {})), encoding="utf8", errors="replace",
                         shell=isinstance(cmd, str), start_new_session=(os.name != "nt"))
    try:
        out, err = p.communicate(timeout=timeout)
        return p.returncode, out, err, time.time() - t0, False
    except subprocess.TimeoutExpired:
        _kill_tree(p)
        try:
            out, err = p.communicate(timeout=30)
        except subprocess.TimeoutExpired:  # a grandchild still holds the pipes
            out, err = "", ""
        return 124, out or "", err or "", time.time() - t0, True


def sh(cmd, cwd=None, timeout=900, env=None):
    rc, out, err, dt, timed_out = run(cmd, cwd, timeout, env)
    if timed_out:
        return 124, f"TIMEOUT after {timeout}s\n" + (out or "")[-2000:], dt
    return rc, out + err, dt


def resolve(clone, rev):
    rc, out, _ = sh(["git", "-C", clone, "rev-parse", "--verify", "-q", rev + "^{commit}"], timeout=60)
    return out.strip() if rc == 0 else None


def parent(clone, sha):
    return resolve(clone, sha + "^1")


def submodule_pins(path):
    """Top-level submodules not at the commit the superproject pins ('-' missing, '+' other commit, 'U' conflict)."""
    rc, out, _ = sh(["git", "submodule", "status"], cwd=path, timeout=120)
    return [l.strip() for l in out.splitlines() if l[:1] in "-+U"]


def _git(cwd, *a, timeout=900):
    """git for URLs that come from the target repo: only the transports git allows for submodules."""
    rc, out, err, _, _ = run(["git", "-c", "core.longpaths=true", *a], cwd=cwd, timeout=timeout, env={"GIT_PROTOCOL_FROM_USER": "0"})
    return rc, out, err


def _rmtree(p):
    def writable(f, path, _):  # git marks its object files read-only, which stops Windows from deleting them
        try:
            os.chmod(path, stat.S_IWRITE)
            f(path)
        except OSError:
            pass
    shutil.rmtree(p, **{"onexc" if sys.version_info >= (3, 12) else "onerror": writable})


def _submodules(git_cwd, rev, gitmodules):
    """[(path, url, pinned commit)] of the repo at git_cwd; rev=None reads the index."""
    if not os.path.isfile(gitmodules):
        return []
    _, out, _ = _git(git_cwd, "config", "-f", gitmodules, "--get-regexp", r"^submodule\..*\.(path|url)$")
    conf = {}
    for line in out.splitlines():
        key, _, val = line.partition(" ")
        name, _, field = key[len("submodule."):].rpartition(".")
        conf.setdefault(name, {})[field] = val
    _, out, _ = _git(git_cwd, *(["ls-tree", "-r", rev] if rev else ["ls-files", "-s"]))
    pins = {}
    for line in out.splitlines():
        meta, _, path = line.partition("\t")
        f = meta.split()
        if f and f[0] == "160000":
            pins[path] = f[2] if rev else f[1]
    base = os.path.dirname(gitmodules)  # the paths come from the target repo: never follow one out of it
    return [(c["path"], c["url"], pins[c["path"]]) for c in conf.values() if c.get("path") in pins and c.get("url")
            and ".." not in c["path"].split("/") and guard._inside(base, c["path"])]


def _abs_url(url, parent_url):
    """Submodule URLs may be relative to the parent repo's URL."""
    if not url.startswith(("./", "../")):
        return url
    m = re.match(r"^(\w+://[^/]+|[^/:]+:)(.*)$", parent_url)
    return m.group(1) + posixpath.normpath(posixpath.join(m.group(2), url)) if m else url


def fill_nested(repo, timeout=900):
    """Fetch the submodules below `repo` (itself checked out) that are not at their pinned commit.
    git cannot do this on Windows once its own folder for the submodule is longer than about 260 characters
    ("'$GIT_DIR' too big", core.longpaths does not help), so they are fetched in a short temporary folder and
    only their files are placed in the workspace. Returns the paths that are still missing."""
    _, out, _ = _git(repo, "config", "remote.origin.url")
    missing = []
    for path, url, sha in _submodules(repo, None, os.path.join(repo, ".gitmodules")):
        target = os.path.join(repo, path)
        head = _git(target, "rev-parse", "HEAD")[1].strip() if os.path.exists(os.path.join(target, ".git")) else ""
        if head == sha:
            missing += [f"{path}/{x}" for x in fill_nested(target, timeout)]
        else:
            missing += [f"{path}/{x}".rstrip("/") for x in _export(target, _abs_url(url, out.strip()), sha, timeout)]
    return missing


def _export(target, url, sha, timeout):
    """Place the files of url@sha, and of its submodules, in target. Returns the missing paths ("" = target itself)."""
    tmp = tempfile.mkdtemp(prefix="fxr")
    try:
        ok = (_git(tmp, "init", "-q")[0] == 0
              and (_git(tmp, "fetch", "-q", "--depth", "1", "--", url, sha, timeout=timeout)[0] == 0
                   or _git(tmp, "fetch", "-q", "--", url, "+refs/*:refs/fxr/*", timeout=timeout)[0] == 0))
        if not ok or _git(tmp, "rev-parse", "-q", "--verify", sha + "^{commit}")[0] != 0:
            return [""]
        if os.path.isdir(target):
            _rmtree(target)
        os.makedirs(target, exist_ok=True)
        if _git(tmp, "--work-tree", os.path.abspath(target), "checkout", "-q", "-f", sha, "--", ".", timeout=timeout)[0] != 0:
            return [""]
        missing = []
        for path, sub_url, sub_sha in _submodules(tmp, sha, os.path.join(target, ".gitmodules")):
            missing += [f"{path}/{x}".rstrip("/") for x in _export(os.path.join(target, path), _abs_url(sub_url, url), sub_sha, timeout)]
        return missing
    finally:
        _rmtree(tmp)


class Workspace:
    def __init__(self, root, clone, sha, install=None, timebox=900, url_overrides=None):
        self.clone, self.sha, self.install, self.timebox = clone, sha, install, timebox
        self.url_overrides = url_overrides or {}
        self.path = os.path.join(root, os.path.basename(clone.rstrip("/\\")) + "_" + sha[:10])
        self.log = []

    def _top_level(self):
        return [p for p, _, _ in _submodules(self.path, None, os.path.join(self.path, ".gitmodules"))]

    def setup(self):
        """Returns (ok, summary). Idempotent: a finished workspace has a .fixreview_ready marker."""
        marker = os.path.join(self.path, ".fixreview_ready")
        if os.path.exists(marker):
            lines = open(marker, encoding="utf8").read().splitlines()
            return True, (lines[1] if len(lines) > 1 else "cached")
        if os.path.exists(self.path):
            _rmtree(self.path)
        sh(["git", "-C", self.clone, "worktree", "prune"])
        rc, out, _ = sh(["git", "-c", "core.longpaths=true", "-C", self.clone, "worktree", "add", "-f", "--detach", self.path, self.sha])
        self.log.append(out)
        if rc != 0:
            return False, "worktree add failed: " + out.strip().splitlines()[-1][:200]
        notes = []
        if self.url_overrides:
            sh(["git", "submodule", "init"], cwd=self.path)
            for sub_path, url in self.url_overrides.items():
                rc, name, _ = sh(["git", "config", "-f", ".gitmodules", "--get-regexp", r"submodule\..*\.path"], cwd=self.path)
                key = next((l.split()[0][: -len(".path")] for l in name.splitlines() if l.split()[1] == sub_path), None)
                if key:
                    sh(["git", "config", key + ".url", url], cwd=self.path)
                    notes.append(f"URL override {sub_path} -> {url} (pinned commit unchanged)")
        rc, out, _ = sh(["git", "-c", "core.longpaths=true", "submodule", "update", "--init", "--recursive"], cwd=self.path, timeout=self.timebox)
        self.log.append(out)
        # strict pin check on top-level submodules: retry each bad one once, non-recursively
        for line in submodule_pins(self.path):
            p = line.split()[1]
            r2, o2, _ = sh(["git", "-c", "core.longpaths=true", "submodule", "update", "--init", p], cwd=self.path, timeout=self.timebox)
            self.log.append(o2)
        bad = submodule_pins(self.path)
        if bad:
            why = [l for l in "\n".join(self.log).splitlines() if "fatal" in l][:2]
            return False, "submodule(s) not at pinned commit: " + "; ".join(b.split()[1] for b in bad) + (" | " + " | ".join(why) if why else "")
        sub_warn = ""
        if rc != 0:
            missing = [f"{p}/{x}" for p in self._top_level() for x in fill_nested(os.path.join(self.path, p), self.timebox)]
            if missing:
                sub_warn = (f"{len(missing)} nested submodule(s) could not be fetched: {', '.join(missing[:3])} "
                            f"(top-level pins verified; delete {os.path.basename(self.path)} in the workspace folder to retry)")
        if notes:
            sub_warn = "; ".join(notes + ([sub_warn] if sub_warn else []))
        if self.install:
            rc, out, _ = sh(self.install, cwd=self.path, timeout=self.timebox)
            self.log.append(out)
            if rc != 0:
                return False, "install step failed: " + out.strip().splitlines()[-1][:200]
        open(marker, "w", encoding="utf8", newline="\n").write(self.sha + "\n" + (sub_warn or "ok") + "\n")
        return True, sub_warn or "ok"
