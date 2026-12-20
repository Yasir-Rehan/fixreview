# Fix-review evidence: taraxa-bridge

Fix impact report (test-suite diff, diff coverage, attack-surface and storage-layout diffs): [impact.md](impact.md)

| Finding | Severity | Replay status | Reference status | Flags | Slither introduced |
|---|---|---|---|---|---|
| [CTRL-1-prefix](CTRL-1-prefix.md) |  | NOT_MITIGATED | expect NOT_MITIGATED | 1 | 0 |
| [CTRL-4-prefix](CTRL-4-prefix.md) |  | NOT_MITIGATED | expect NOT_MITIGATED | 1 | 0 |
| [CTRL-2-invalid](CTRL-2-invalid.md) |  | POC_INVALID | expect POC_INVALID | 0 | 0 |
| [CTRL-1-unlisted](CTRL-1-unlisted.md) |  | REVERT_UNEXPECTED | expect REVERT_UNEXPECTED | 0 | 0 |

Only MITIGATED passes. Every other status, and every flag, is a pointer for review, exploitability not assessed; it is not a verdict and does not imply a missed issue.
