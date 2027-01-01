# AWS footprint

Written and checked in CI (`fmt`, `validate`, `tflint`). **Not applied yet.**

| Folder | Holds |
|---|---|
| `bootstrap/` | a monthly budget of $10 with alerts at $5 and $10, then the state bucket, which depends on it |
| `main/` | a read-only role for GitHub Actions (OIDC), a write-only identity for the server, a backup bucket, an alarm for a missing heartbeat |

Points worth a look:

- **No AWS key is stored in GitHub.** GitHub's token is exchanged for one-hour credentials. The role trusts one repository by its name and by GitHub's numbers for it, because a name can be given up and taken by somebody else ([iam-github.tf](main/iam-github.tf)).
- **CI can plan and never apply.** It plans without a state lock, because a lock would need write access.
- **The server can add a backup and cannot read one back** ([iam-backup-writer.tf](main/iam-backup-writer.tf)).
- **Silence is an alarm.** Missing data counts as a failure, so a server that is off is noticed too ([heartbeat.tf](main/heartbeat.tf)).
