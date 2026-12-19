# Tinman skills improvement checklist

Run `python -m pytest -q` against temporary files. Keep policy evaluation advisory.

## Verified locally

- [x] Capture with no dependency on a server, OpenClaw or a model.
- [x] Preserve namespaced identity across restarts, omit raw content and report write failures.
- [x] Reject invalid flags, conflicting origins or sessions, and a recording without a final newline. Detect rotation before the next append.

## Before release

- [ ] Test concurrent writers and recovery after partial writes before supporting multiple writers.
- [ ] Document adapter capability negotiation and prove compatibility with the optional OpenClaw wrapper.
- [ ] Define retention and explicit redaction failure handling for each supported input.
