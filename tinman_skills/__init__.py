"""Portable, passive observation capture. No host operations."""

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path


def key(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def policy(row):
    if not isinstance(row, dict) or any(
        type(row[name]) is not bool for name in ("blocked", "review") if name in row
    ):
        raise ValueError("Policy flags must be booleans")
    verdict = (
        "deny" if row.get("blocked") else "review" if row.get("review") else "allow"
    )
    return {
        "verdict": verdict,
        "should_proceed": verdict == "allow",
        "enforced": False,
        "reason_code": "local_" + verdict,
    }


def normalize(row, producer, clock, origin="unknown"):
    if not re.fullmatch(
        r"[a-zA-Z0-9][a-zA-Z0-9.:_-]{0,100}", producer
    ) or origin not in ("unknown", "observed", "synthetic", "estimated"):
        raise ValueError("Invalid producer or evidence origin")
    if not isinstance(row, dict) or not row.get("id"):
        raise ValueError("Missing source identity")
    local = key(producer, row["id"])
    session = key(producer, row.get("session_id") or row["id"])
    stamp = row.get("timestamp")
    observed = (
        datetime.fromisoformat(stamp.replace("Z", "+00:00")) if stamp else clock()
    )
    if not observed.tzinfo:
        observed = observed.replace(tzinfo=timezone.utc)
    return {
        "v": 2,
        "id": local,
        "producer": producer,
        "producer_version": "0.1.0.dev1",
        "run_id": session,
        "ts": observed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "kind": "policy.reviewed",
        "execution_mode": "replay",
        "evidence_origin": origin,
        "evidence_refs": [local],
        "data": {**policy(row), "time_inferred": not bool(stamp)},
    }


def _identity(event):
    # Replaying a row without an explicit timestamp recomputes the capture time.
    return (
        event["run_id"],
        event["evidence_origin"],
        event["data"],
        None if event["data"]["time_inferred"] else event["ts"],
    )


class Recorder:
    """Single writer per workspace. Reopen after rotating the local feed."""

    def __init__(
        self, workspace, *, clock=lambda: datetime.now(timezone.utc), sink=None
    ):
        self.clock = clock
        self.path = Path(workspace) / "observations.v2.jsonl"
        self.sources = {
            "records": iter,
            "file": lambda path: json.loads(Path(path).read_bytes()),
        }
        self.written = self.dropped = 0
        self.seen = {}
        self.sink = sink or self.append
        if not sink and self.path.exists():
            with self.path.open("rb") as stream:
                for line in stream:
                    if not line.endswith(b"\n"):
                        raise ValueError(
                            "Incomplete recording. Preserve the file before recovery."
                        )
                    row = json.loads(line)
                    identity = _identity(row)
                    if self.seen.setdefault(row["id"], identity) != identity:
                        raise ValueError("Conflicting event identity in recording")
            self._revision = self._file_revision()
        else:
            self._revision = None

    def _file_revision(self):
        try:
            stat = self.path.stat()
        except FileNotFoundError:
            return None
        return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)

    def register(self, name, reader):
        if name in self.sources or not callable(reader):
            raise ValueError("Invalid or duplicate source")
        self.sources[name] = reader

    def append(self, event):
        if self._file_revision() != self._revision:
            raise ValueError("Recording changed. Reopen the workspace.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event) + "\n")
        self._revision = self._file_revision()

    def monitor(self, source, records, producer, origin="unknown"):
        decisions = []
        for row in self.sources[source](records):
            event = normalize(row, producer, self.clock, origin)
            decisions.append(
                dict(**event["data"], evidence_refs=event["evidence_refs"])
            )
            if event["id"] in self.seen:
                if self.seen[event["id"]] != _identity(event):
                    raise ValueError("Conflicting event identity")
                continue
            try:
                self.sink(event)
            except Exception:  # noqa: BLE001 - a custom sink failure counts as a drop.
                self.dropped += 1
                continue
            self.seen[event["id"]] = _identity(event)
            self.written += 1
        return decisions
