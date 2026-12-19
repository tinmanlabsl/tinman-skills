from datetime import datetime, timezone

from tinman_skills import Recorder, policy


def test_policy(tmp_path):
    record = {
        "id": "x",
        "timestamp": "2026-01-01T00:00:00Z",
        "review": True,
        "secret": "SENTINEL",
    }
    a = Recorder(tmp_path, clock=lambda: datetime(2026, 1, 1, tzinfo=timezone.utc))
    a.register("sample", lambda source: source)
    for name in ("left", "right", "left"):
        a.monitor("sample", [record], name)
    assert a.written == 2
    body = a.path.read_text()
    assert "SENTINEL" not in body and "review" in body
    assert policy(record)["enforced"] is False
    assert not policy(record)["should_proceed"]
    b = Recorder(tmp_path)
    b.monitor("records", [record], "left")
    assert b.written == 0
    b.path = tmp_path
    assert (
        b.monitor("records", [record], "other")[0]["verdict"] == "review"
        and b.dropped == 1
    )


def test_conflicting_session_or_origin_never_reuses_a_decision(tmp_path):
    import pytest

    initial = {"id": "one", "session_id": "a", "review": True}
    a = Recorder(tmp_path)
    a.monitor("records", [initial], "local", "synthetic")
    replay = Recorder(tmp_path)
    replay.monitor("records", [initial], "local", "synthetic")
    for row, origin in [
        ({**initial, "session_id": "b"}, "synthetic"),
        (initial, "observed"),
    ]:
        with pytest.raises(ValueError):
            replay.monitor("records", [row], "local", origin)
    assert replay.written == 0


def test_invalid_flags_cannot_approve(tmp_path):
    import pytest

    rec = Recorder(tmp_path)
    for row in ({"blocked": 0}, {"review": None}, {"blocked": "false"}):
        with pytest.raises(ValueError):
            rec.monitor("records", [{"id": "one", **row}], "local")
    assert not rec.path.exists()


def test_interrupted_tail_is_preserved_and_refused(tmp_path):
    import pytest

    rec = Recorder(tmp_path)
    rec.monitor("records", [{"id": "first"}], "local")
    damaged = rec.path.read_bytes().rstrip(b"\n")
    rec.path.write_bytes(damaged)
    with pytest.raises(ValueError):
        Recorder(tmp_path)
    assert rec.path.read_bytes() == damaged


def test_rotation_requires_reopen_and_preserves_old_feed(tmp_path):
    a = Recorder(tmp_path)
    a.monitor("records", [{"id": "a"}], "local")
    archived = a.path.rename(tmp_path / "old.jsonl")
    a.monitor("records", [{"id": "b"}], "local")
    assert a.dropped == 1 and not a.path.exists()
    b = Recorder(tmp_path)
    b.monitor("records", [{"id": "b"}], "local")
    assert b.written == 1 and archived.read_bytes() != b.path.read_bytes()
