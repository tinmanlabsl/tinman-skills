import argparse
import json

from . import Recorder

p = argparse.ArgumentParser(description="Review a recording without executing actions")
p.add_argument("source")
p.add_argument("--workspace", required=True)
p.add_argument("--producer", required=True)
p.add_argument(
    "--origin", choices=["observed", "unknown", "synthetic"], default="unknown"
)
args = p.parse_args()
try:
    rec = Recorder(args.workspace)
    decisions = rec.monitor("file", args.source, args.producer, args.origin)
except (ValueError, OSError, TypeError, KeyError, AttributeError):
    p.error("Unreadable or conflicting recording")
print(
    json.dumps({"decisions": decisions, "dropped": rec.dropped, "written": rec.written})
)
raise SystemExit(3 if rec.dropped or not decisions else 0)
