# test_crystal_server.py
import json
import threading
import urllib.error
import urllib.request

import crystal_server as cs


def test_payload_numbers_match_the_data():
    d = cs.build_payload()
    assert d["rule"]["interval_km"] == 15000 and d["rule"]["warn_percent"] == 80
    assert d["rule"]["flag_at_km"] == 12000
    assert (d["comparison"]["rule_flagged"], d["comparison"]["rule_caught"]) == (32, 17)
    w = d["watchlist"]
    assert (w["unflagged"], w["unflagged_breakdowns"]) == (88, 9)
    assert (w["top_n"], w["top_hits"]) == (10, 3)
    assert (w["safe_n"], w["safe_hits"]) == (30, 0)
    assert abs(w["base_rate"] - 0.1023) < 0.001
    assert len(d["cars"]) == 120


def test_payload_states_the_limitations():
    d = cs.build_payload()
    assert d["limits"]["impossible"] == ["VOS-1032", "VOS-1130", "VOS-1479", "VOS-1633"]
    assert d["limits"]["breakdowns"] == 26


def test_the_score_does_not_claim_to_beat_the_rule():
    c = cs.build_payload()["comparison"]
    assert c["score_caught"] == c["rule_caught"]            # same list size, same catch
    assert c["missed_but_in_score_top"] == 0


def test_server_serves_page_data_and_404():
    server = cs.make_server(0)                              # port 0 = any free port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        page = urllib.request.urlopen(base + "/").read().decode("utf-8")
        assert "Crystal" in page and "Limitations" in page
        data = json.loads(urllib.request.urlopen(base + "/api/data").read())
        assert len(data["cars"]) == 120
        try:
            urllib.request.urlopen(base + "/nope")
            assert False, "expected a 404"
        except urllib.error.HTTPError as e:
            assert e.code == 404
    finally:
        server.shutdown()
        server.server_close()
