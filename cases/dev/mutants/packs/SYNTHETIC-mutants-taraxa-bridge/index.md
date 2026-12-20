# Fix-review evidence: SYNTHETIC-mutants-taraxa-bridge

Fix impact report (test-suite diff, diff coverage, attack-surface and storage-layout diffs): [impact.md](impact.md)

| Finding | Severity | Replay status | Reference status | Flags | Slither introduced |
|---|---|---|---|---|---|
| [M-TARA1-remove](M-TARA1-remove.md) | synthetic | NOT_MITIGATED | SYNTHETIC; expected NOT_MITIGATED | 0 | 0 |
| [M-TARA1-swap](M-TARA1-swap.md) | synthetic | REVERT_UNEXPECTED | SYNTHETIC; expected REVERT_UNEXPECTED | 0 | 1 |
| [M-TARA2-remove](M-TARA2-remove.md) | synthetic | NOT_MITIGATED | SYNTHETIC; expected NOT_MITIGATED | 0 | 0 |
| [M-TARA2-weaken](M-TARA2-weaken.md) | synthetic | NOT_MITIGATED | SYNTHETIC; expected NOT_MITIGATED | 0 | 0 |
| [M-TARA4-remove](M-TARA4-remove.md) | synthetic | NOT_MITIGATED | SYNTHETIC; expected NOT_MITIGATED | 0 | 1 |
| [M-TARA4-weaken](M-TARA4-weaken.md) | synthetic | MITIGATED | SYNTHETIC; expected MITIGATED (PoC repeats one signature 6x, so skipping only the first pair is not caught) | 0 | 0 |
| [M-TARA4-swap](M-TARA4-swap.md) | synthetic | REVERT_UNEXPECTED | SYNTHETIC; expected REVERT_UNEXPECTED | 0 | 0 |

Only MITIGATED passes. Every other status, and every flag, is a pointer for review, exploitability not assessed; it is not a verdict and does not imply a missed issue.
