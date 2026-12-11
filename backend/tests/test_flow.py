"""Exercise the depth-sheet -> first-net dispatch flow without a live database.

A tiny fake connection serves the canned rows the domain layer reads and records
the writes it issues, so ordering, parameters and idempotency are still covered.
"""
from domain import depth_rounds


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def executemany(self, sql, rows):
        self.conn.executed.extend([(sql, row) for row in rows])


class FakeConn:
    def __init__(self, round_row, sightings, samples):
        self.round_row = round_row
        self.sightings = sightings
        self.samples = samples
        self.executed = []
        self.claims = []

    def cursor(self):
        return FakeCursor(self)

    def execute(self, sql, params=()):
        self.executed.append((sql, params))
        normalized = " ".join(sql.split())
        if normalized.startswith("SELECT depth_fraction FROM known_sink_depths"):
            return _Rows([{"depth_fraction": s} for s in self.samples])
        if normalized.startswith("SELECT * FROM drop_rounds WHERE id"):
            return _Rows([self.round_row])
        if normalized.startswith("SELECT s.*,p.serial"):
            return _Rows(self.sightings)
        if normalized.startswith("SELECT g.*,t.depth_cm"):
            return _Rows([{"id": 1, "tank_id": 1, "depth_cm": 40.0, "code": "G",
                           "operator_id": 9, "round_code": "R", "job_id": 1,
                           "state": "queued", "low_mode_cm": None, "deep_mode_cm": None,
                           "low_weight": None, "fit_log_likelihood": None,
                           "window_count": self.round_row.get("window_count"),
                           "urgent_piece_id": self.round_row.get("urgent_piece_id"),
                           "first_net_piece_id": self.round_row.get("first_net_piece_id")}])
        if normalized.startswith("SELECT id FROM drop_rounds"):
            return _Rows([{"id": 1}])
        if normalized.startswith("SELECT c.*,u.username"):
            return _Rows(self.claims)
        if normalized.startswith("INSERT INTO net_claims"):
            claim = {"id": 1, "round_id": params[0], "piece_id": params[1],
                     "team_id": params[2], "claim_key": params[3]}
            self.claims.append({**claim, "team": "operator", "team_role": "operator",
                                "serial": "PIECE-03"})
            return _Rows([claim])
        if normalized.startswith("SELECT serial FROM floating_pieces"):
            return _Rows([{"serial": "PIECE-03"}])
        return _Rows([])


class _Rows(list):
    def fetchone(self):
        return self[0] if self else None

    def fetchall(self):
        return self


def _canned():
    samples = [0.2, 0.4, 0.6, 0.3, 0.5, 0.1] * 4 + [0.8, 0.9, 0.7, 0.85, 0.95, 0.75] * 4
    sightings = [
        {"piece_id": 1, "serial": "PIECE-01", "depth_cm": 4.0, "zone": None},
        {"piece_id": 2, "serial": "PIECE-02", "depth_cm": 6.0, "zone": None},
        {"piece_id": 3, "serial": "PIECE-03", "depth_cm": 33.0, "zone": None},
        {"piece_id": 4, "serial": "PIECE-04", "depth_cm": 35.0, "zone": None},
    ]
    return samples, sightings


def test_run_sets_first_net_and_summary():
    samples, sightings = _canned()
    row = {"id": 1, "group_id": 1, "state": "queued", "window_count": 1,
           "urgent_piece_id": 2, "first_net_piece_id": None}
    conn = FakeConn(row, sightings, samples)
    depth_rounds.run(conn, 1)
    updates = [p for sql, p in conn.executed if "SET state='mapped'" in sql]
    assert updates, "round should be finalised"
    params = updates[0]
    # low_mode_cm, deep_mode_cm, low_weight, likelihood, estimate, chosen, code, reason, id
    assert params[4] == pytest_approx(1.0, abs=1e-9)
    assert params[5] in {1, 2}  # shallowest of the four
    sighting_updates = [p for sql, p in conn.executed if "SET shallow_probability" in sql]
    assert len(sighting_updates) == 4
    # (shallow_probability, raw_shallow_probability, zone, round, piece)
    assert all(0.0 <= p[0] <= 1.0 and 0.0 <= p[1] <= 1.0 for p in sighting_updates)
    assert abs(sum(p[0] for p in sighting_updates) - 1.0) < 1e-9


def test_empty_window_has_no_first_net():
    samples, sightings = _canned()
    row = {"id": 1, "group_id": 1, "state": "queued", "window_count": 0,
           "urgent_piece_id": None, "first_net_piece_id": None}
    conn = FakeConn(row, sightings, samples)
    depth_rounds.run(conn, 1)
    params = [p for sql, p in conn.executed if "SET state='mapped'" in sql][0]
    assert params[5] is None
    assert params[6] == "shallow_empty"


def test_claim_is_idempotent_for_same_team_and_blocked_for_other():
    samples, sightings = _canned()
    row = {"id": 1, "group_id": 1, "state": "mapped", "window_count": 1,
           "urgent_piece_id": None, "first_net_piece_id": 1}
    conn = FakeConn(row, sightings, samples)
    user = {"id": 7, "username": "operator", "role": "operator"}
    first = depth_rounds.claim_net(conn, 1, type("B", (), {"claim_key": "k1"})(), user)
    assert first["idempotent"] is False and first["piece_id"] == 1
    again = depth_rounds.claim_net(conn, 1, type("B", (), {"claim_key": "k1"})(), user)
    assert again["idempotent"] is True
    try:
        depth_rounds.claim_net(conn, 1, type("B", (), {"claim_key": "k2"})(), {"id": 8, "username": "other", "role": "operator"})
    except Exception as exc:
        assert getattr(exc, "status", None) == 409
    else:
        raise AssertionError("a second team must not claim the same first net")


def test_empty_shallow_refuses_claim():
    samples, sightings = _canned()
    row = {"id": 1, "group_id": 1, "state": "mapped", "window_count": 0,
           "urgent_piece_id": None, "first_net_piece_id": None}
    conn = FakeConn(row, sightings, samples)
    try:
        depth_rounds.claim_net(conn, 1, type("B", (), {"claim_key": "k"})(), {"id": 7, "username": "operator", "role": "operator"})
    except Exception as exc:
        assert getattr(exc, "status", None) == 409
    else:
        raise AssertionError("no net should be dispatchable")


def pytest_approx(value, abs=1e-9):
    import pytest
    return pytest.approx(value, abs=abs)
