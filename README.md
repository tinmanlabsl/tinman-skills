# Tinman Skills

Capture local session observations and return advisory policy decisions. A host must explicitly enforce its own policy. The generic recorder works independently of the evaluator, viewer and OpenClaw.

[Improvement checklist](IMPROVEMENTS.md)

## Record a synthetic session

Install with `pip install .`. Run `python -m tinman_skills tests/sample.json --producer example.calendar --workspace ./scratch --origin synthetic`. Rows need an immutable ID, optional session_id, timestamp and boolean review or blocked. The local rule is advisory. No action is executed. Only derived identifiers and decision fields enter the separate JSONL feed. Keep one writer per directory. Archive and close before rotation. Use Recorder.register for explicit Python readers, or call policy or normalize independently.

## Recover a local recording

Keep one writer per workspace. Stop it before rotating the feed, then create a fresh recorder. A detected file change counts as a dropped write. If the last line lacks a newline, the recorder refuses to append. Keep the original file, verify the last complete line in a separate copy and resume in a fresh workspace. Session IDs and evidence origins must stay consistent when replaying the same event. Use JSON booleans for policy flags.

## Test an installed copy

Run `python -m pip install . pytest` in a fresh virtual environment, then `python -I -m pytest -q`. No framework account or credentials are required.
