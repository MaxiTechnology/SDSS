# 03 · Candidate identity and recovery

**Branch** `feature/assignment-stage-02`, base `ed927f059dafc078bc49371ec4d0ffb30a7d8330`. Before Stage 3 output, 247 tracked files, 12 unstaged modifications, no staged changes, 58 non-ignored additions. [All 70 paths](integrity/changes.txt) matched the [Stage 2 register](../STAGE_02/logs/files.txt) with no omissions. No other visible changes were consolidated. The branch tip alone cannot recover these enhancements.

| Artifact | SHA-256 |
|---|---|
| [305-file manifest](integrity/candidate.sha256) | `ce3bb81d10163ec9787d12732c6543ba367e207763c7cc69fd30038d03aa5817` |
| Ubuntu private archive | `5f614274612e6260ca74242d645c2d84633f8563717b2464e48b84fc32cff989` |

**Checkpoint location** in Ubuntu WSL is `~/ssdss-q3-1231/candidate.tar`. User-private directory, outside Git. Includes migration, new assets, source, academic documents, Stage 2 evidence and original working-file line endings. Excludes Git internals, ignored secrets, installed libraries, generated output, ignored historical audit and Stage 3 material. The [Stage 1 hash](integrity/stage1.sha256) is recorded separately. Keep the WSL archive private. It is a local recovery point, vulnerable to machine loss.

## Verification and recovery

- Used `git -c core.filemode=false --no-optional-locks status --short -uall`, `git ls-files -co --exclude-standard -z | sort -z`, tar with the NUL-delimited list, and `xargs -0 sha256sum` on those paths. Exported the base independently with `git archive HEAD`. Restored candidate to a new directory and verified every file before testing.
- Rechecked the original workspace with `sha256sum --quiet -c "$T/candidate.sha256"` after all journeys. All 305 matched. Git status excluding this new report folder still matched the captured list. WSL's default diff check flagged CRLF endings. With `git -c core.autocrlf=true -c core.filemode=false --no-optional-locks diff --check` it passed. Normalized tracked diff was 59 additions and 21 removals across 12 paths.
- [Independent inventory](logs/integrity.txt) checked 127 local Markdown destinations across 20 documents, paths, locked dependencies and selected credential patterns in the 70 changes. No missing local link targets or pattern matches. This verifies file destinations, not every anchor or historical line number. Stage 1 line numbers refer to the original revision.
- To recover, verify the archive and manifest hashes against this report. Use `mktemp -d` to create an empty destination, extract with `tar -xf "$HOME/ssdss-q3-1231/candidate.tar" -C "$dest"` and run `sha256sum -c "$HOME/ssdss-q3-1231/candidate.sha256"` inside that directory. Compare against a separate checkout of the recorded base. Never extract over an active working tree. No Git reset or database restore belongs to this procedure.

---

[Stage 3 findings and index](17_FINAL_STAGE_03_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
