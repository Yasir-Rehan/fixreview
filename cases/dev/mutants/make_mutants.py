"""Synthetic mutated fixes (SYNTHETIC; dev set only). Each mutant = one local commit on top of the real
fix commit with one textual mutation of the fix; created with git plumbing (no checkout touched, never
pushed), stored under refs/fixreview/mutants/<id>. Writes one manifest per project.
Run from the repo root (clones are found as in the README):  python -I cases/dev/mutants/make_mutants.py
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CL = os.environ.get("FIXREVIEW_CLONES") or os.path.join(HERE, "..", "..", "..", "clones")
TARAXA, YBB = CL + "/Taraxa-project_bridge", CL + "/OffchainLabs_token-bridge-contracts"
YBB_FIX = "6813a97a66c54c16a3d1a5692b45569ffae5fa22"

# (id, clone, base commit, file, old, new, kind, expected, original finding)
M = [
    ("M-TARA1-remove", TARAXA, "8897359", "src/connectors/ERC20LockingConnectorLogic.sol",
     "IERC20(token).safeTransfer(transfers[i].account, transfers[i].amount);", "IERC20(token).transfer(transfers[i].account, transfers[i].amount);",
     "remove", "NOT_MITIGATED", "TOB-TARA-1"),
    ("M-TARA1-swap", TARAXA, "8897359", "src/connectors/ERC20LockingConnectorLogic.sol",
     "IERC20(token).safeTransfer(transfers[i].account, transfers[i].amount);", 'require(IERC20(token).transfer(transfers[i].account, transfers[i].amount), "TRANSFER_FAILED");',
     "swap-revert", "REVERT_UNEXPECTED", "TOB-TARA-1"),
    ("M-TARA2-remove", TARAXA, "c905118", "src/lib/Maths.sol",
     "if (b == type(int256).min) {", "if (false) {", "remove", "NOT_MITIGATED", "TOB-TARA-2"),
    ("M-TARA2-weaken", TARAXA, "c905118", "src/lib/Maths.sol",
     "if (b == type(int256).min) {", "if (b == type(int256).min + 1) {", "weaken", "NOT_MITIGATED", "TOB-TARA-2"),
    ("M-TARA4-remove", TARAXA, "dd50260", "src/eth/TaraClient.sol",
     "            if (i > 0) {\n                if (", "            if (false) {\n                if (", "remove", "NOT_MITIGATED", "TOB-TARA-4"),
    ("M-TARA4-weaken", TARAXA, "dd50260", "src/eth/TaraClient.sol",
     "            if (i > 0) {\n                if (", "            if (i > 1) {\n                if (", "weaken", "MITIGATED (PoC repeats one signature 6x, so skipping only the first pair is not caught)", "TOB-TARA-4"),
    ("M-TARA4-swap", TARAXA, "dd50260", "src/eth/TaraClient.sol",
     "revert DuplicateSignatures(ECDSA.recover(h, signatures[i].r, signatures[i].vs));", 'revert("DUPLICATE");',
     "swap-revert", "REVERT_UNEXPECTED", "TOB-TARA-4"),
    ("M-YBB3-remove", YBB, YBB_FIX, "contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol",
     'require(msg.value == 0, "NO_VALUE");', "", "remove", "NOT_MITIGATED", "TOB-ARBYIELD-3"),
    ("M-YBB3-weaken", YBB, YBB_FIX, "contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol",
     'require(msg.value == 0, "NO_VALUE");', 'require(msg.value <= 1 ether, "NO_VALUE");', "weaken", "NOT_MITIGATED", "TOB-ARBYIELD-3"),
    ("M-YBB3-swap", YBB, YBB_FIX, "contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol",
     'require(msg.value == 0, "NO_VALUE");', 'require(msg.value == 0, "ETH_NOT_ALLOWED");', "swap-revert", "REVERT_UNEXPECTED", "TOB-ARBYIELD-3"),
    ("M-YBB4-remove", YBB, YBB_FIX, "contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol",
     "return interfaceId == this.outboundTransferCustomRefundWithSlippageTolerance.selector\n            || super.supportsInterface(interfaceId);",
     "return super.supportsInterface(interfaceId);", "remove", "NOT_MITIGATED", "TOB-ARBYIELD-4"),
    ("M-YBB5-remove", YBB, YBB_FIX, "contracts/tokenbridge/libraries/vault/MasterVault.sol",
     "if (amountToWithdraw > maxWithdrawAmount) amountToWithdraw = maxWithdrawAmount;", "", "remove", "NOT_MITIGATED", "TOB-ARBYIELD-5"),
    ("M-YBB5-weaken", YBB, YBB_FIX, "contracts/tokenbridge/libraries/vault/MasterVault.sol",
     "if (amountToWithdraw > maxWithdrawAmount) amountToWithdraw = maxWithdrawAmount;",
     "if (amountToWithdraw > maxWithdrawAmount * 2) amountToWithdraw = maxWithdrawAmount * 2;", "weaken", "NOT_MITIGATED", "TOB-ARBYIELD-5"),
]


def git(clone, *a, env=None, inp=None, raw=False):
    """raw=True: bytes in/out, no newline translation (text-mode stdin on Windows turns \n into \r\n)."""
    r = subprocess.run(["git", "-C", clone, *a], capture_output=True, input=inp,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT="0", **(env or {})))
    if r.returncode: sys.exit(f"git {a} failed: {r.stderr.decode('utf8', 'replace')}")
    return r.stdout if raw else r.stdout.decode("utf8")


def make(mid, clone, base, path, old, new, kind):
    base = git(clone, "rev-parse", base + "^{commit}").strip()
    src = git(clone, "show", f"{base}:{path}", raw=True)  # exact blob bytes
    eol = b"\r\n" if b"\r\n" in src else b"\n"
    o, n = old.encode("utf8").replace(b"\n", eol), new.encode("utf8").replace(b"\n", eol)
    assert src.count(o) == 1, f"{mid}: expected exactly one match, found {src.count(o)}"
    blob = git(clone, "hash-object", "-w", "--stdin", inp=src.replace(o, n)).strip()
    idx = os.path.join(HERE, f".idx_{mid}")
    e = {"GIT_INDEX_FILE": idx}
    git(clone, "read-tree", base, env=e)
    mode = git(clone, "ls-tree", base, path).split()[0]
    git(clone, "update-index", "--cacheinfo", f"{mode},{blob},{path}", env=e)
    tree = git(clone, "write-tree", env=e).strip()
    os.remove(idx)
    who = {"GIT_AUTHOR_NAME": "fixreview-synthetic", "GIT_AUTHOR_EMAIL": "synthetic@localhost", "GIT_COMMITTER_NAME": "fixreview-synthetic",
           "GIT_COMMITTER_EMAIL": "synthetic@localhost", "GIT_AUTHOR_DATE": "2026-12-09T00:00:00Z", "GIT_COMMITTER_DATE": "2026-12-09T00:00:00Z"}
    c = git(clone, "commit-tree", tree, "-p", base, "-m", f"SYNTHETIC MUTANT {mid} ({kind}) of {path}", env=who).strip()
    git(clone, "update-ref", f"refs/fixreview/mutants/{mid}", c)
    return base, c


ORIG = {  # PoC and mitigation settings copied from the real dev manifests
    "TOB-TARA-1": ("../taraxa_bridge/pocs/TARA1_UncheckedTransfer.t.sol", ["SafeERC20FailedOperation"], ["src/connectors/ERC20LockingConnectorLogic.sol"]),
    "TOB-TARA-2": ("../taraxa_bridge/pocs/TARA2_MathsAddMin.t.sol", [], ["src/lib/Maths.sol"]),
    "TOB-TARA-4": ("../taraxa_bridge/pocs/TARA4_DuplicateSignatures.t.sol", ["DuplicateSignatures", "SignaturesNotSorted"], ["src/eth/TaraClient.sol"]),
    "TOB-ARBYIELD-3": ("../token_bridge/pocs/YBB3_OrbitAcceptsEth.t.sol", ["NO_VALUE"], ["contracts/tokenbridge/ethereum/gateway/L1OrbitYbbERC20Gateway.sol"]),
    "TOB-ARBYIELD-4": ("../token_bridge/pocs/YBB4_SupportsInterface.t.sol", [], ["contracts/tokenbridge/ethereum/gateway/AbsYbbGateway.sol"]),
    "TOB-ARBYIELD-5": ("../token_bridge/pocs/YBB5_IlliquidFeeDistribution.t.sol", [], ["contracts/tokenbridge/libraries/vault/MasterVault.sol"]),
}


HEAD = {
    TARAXA: open(os.path.join(HERE, "..", "taraxa_bridge", "manifest.toml"), encoding="utf8").read().split("[[finding]]")[0],
    YBB: open(os.path.join(HERE, "..", "token_bridge", "manifest.toml"), encoding="utf8").read().split("[[finding]]")[0],
}


def main():
    if not CL:
        sys.exit("set FIXREVIEW_CLONES to the folder holding the target clones")
    out = {TARAXA: [], YBB: []}
    for mid, clone, base, path, old, new, kind, exp, orig in M:
        b, c = make(mid, clone, base, path, old, new, kind)
        poc, mit, scope = ORIG[orig]
        out[clone].append(f'''[[finding]]
id = "{mid}"
title = "SYNTHETIC {kind} mutant of the {orig} fix"
severity = "synthetic"
fix = "{c}"
diff_base = "{b}"
scope_files = {scope}
poc = "{poc}"
mitigation_reverts = {mit}
reference_status = "SYNTHETIC; expected {exp}"
''')
        print(mid, c[:10], "on", b[:10])
    for clone, name in ((TARAXA, "taraxa"), (YBB, "token_bridge")):
        head = HEAD[clone].replace('name = "', 'name = "SYNTHETIC-mutants-', 1)
        open(os.path.join(HERE, f"{name}_mutants.toml"), "w", encoding="utf8", newline="\n").write(
            "# SYNTHETIC MUTANTS (dev set). Generated by make_mutants.py; do not edit by hand.\n" + head + "\n".join(out[clone]))


if __name__ == "__main__":
    main()
