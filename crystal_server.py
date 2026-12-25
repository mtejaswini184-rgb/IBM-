"""Crystal Wrench web page: a one-page dashboard served from Python's standard library.

Run:  python crystal_server.py          then open http://127.0.0.1:8000
"""

import argparse
import json
import os
import statistics
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import crystal_wrench as cw
from km_wachter import SERVICE_INTERVAL_KM, WARN_AT_PERCENT

PAGE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crystal_page.html")
CAR_FIELDS = ["car_id", "risk", "distance_points", "workload_points", "rule_flag", "broke_down",
              "data_issue", "km_since_service", "avg_daily_km", "load_factor", "odometer_km", "age_years"]


def build_payload() -> dict:
    """Everything the page shows, computed from the real data and the real rule."""
    rows = cw.load_history()
    scored = cw.score_all(rows)
    jump_band = [r for r in rows if cw.STEP_JUMP_KM <= r["km_since_service"] < cw.STEP_END_KM]
    return {
        "rule": {"interval_km": SERVICE_INTERVAL_KM, "warn_percent": WARN_AT_PERCENT,
                 "flag_at_km": SERVICE_INTERVAL_KM * WARN_AT_PERCENT / 100},
        "comparison": cw.compare_with_rule(scored),
        "watchlist": cw.watchlist_summary(scored),
        "factors": cw.factor_table(rows),
        "model": {
            "distance_max": cw.DISTANCE_MAX, "workload_max": cw.WORKLOAD_MAX,
            "step_start_km": cw.STEP_START_KM, "step_jump_km": cw.STEP_JUMP_KM,
            "step_end_km": cw.STEP_END_KM, "curve": cw.distance_curve(),
            "jump_band_cars": len(jump_band),
            "jump_band_rate": sum(r["broke_down"] for r in jump_band) / len(jump_band),
            "workload_correlation": statistics.correlation([r["avg_daily_km"] for r in rows],
                                                           [r["load_factor"] for r in rows]),
        },
        "limits": {
            "cars": len(rows),
            "breakdowns": sum(r["broke_down"] for r in rows),
            "impossible": sorted(c["car_id"] for c in scored if c["data_issue"]),
            "over_interval": sum(1 for r in rows if r["km_since_service"] > SERVICE_INTERVAL_KM),
        },
        "cars": [{k: c[k] for k in CAR_FIELDS} for c in scored],
    }


class Handler(BaseHTTPRequestHandler):
    """Serves the page at / and its data at /api/data. Everything else is a 404."""

    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(PAGE_PATH, "rb") as f:
                self._send(200, "text/html; charset=utf-8", f.read())
        elif path == "/api/data":
            body = json.dumps(build_payload()).encode("utf-8")
            self._send(200, "application/json; charset=utf-8", body)
        else:
            self._send(404, "text/plain; charset=utf-8", b"Not found")


def make_server(port: int = 8000) -> ThreadingHTTPServer:
    """Create the server, listening on this computer only (127.0.0.1)."""
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Crystal Wrench dashboard")
    parser.add_argument("--port", type=int, default=8000, help="port to listen on (default 8000)")
    parser.add_argument("--open", action="store_true", help="open the page in your browser")
    args = parser.parse_args()
    server = make_server(args.port)
    url = f"http://127.0.0.1:{args.port}"
    print(f"Crystal Wrench is running at {url}  (press Ctrl+C to stop)")
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
