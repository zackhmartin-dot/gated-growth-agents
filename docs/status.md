# Status

Last updated 2026-12-26.

| Part | State | Evidence |
|---|---|---|
| Nine gate scripts | Tested | 63 tests in total, in `tests/`, run in CI |
| Outbound guard | Tested as a script, with real hook input format | same |
| 45 job files | Checked for structure, links and scripts. **Not run with a live model** | same tests |
| Sample outputs | Real, not hand-written | Rebuilt and compared on every test run |
| Plugin structure | Passes `claude plugin validate`, and installs from a local copy | Run 2026-12-26 on Claude Code 2.1.358 |
| Guard inside a live session | **Not tested** | |
| Skills and agents with a live model | **Not tested** | Fifteen cases ready in `evals/` |
| Use on real company data | **None** | All data here is fictional |

## To finish the proof

1. Sign in to Claude Code and run `python3 evals/run_evals.py`.
2. Read each answer against its `human_check` line. Replace `pending` with pass or fail, and a reason.
3. Commit the results file, failures included.
4. Fix the skill, never the case. Run again.

A skill counts as proven here after three passes on different inputs.
