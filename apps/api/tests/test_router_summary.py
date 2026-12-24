import json
import threading
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from meeting_intelligence import router_summary
from meeting_intelligence.intelligence import MeetingIntelligenceEngine
from meeting_intelligence.schemas import MeetingAnalyseRequest


@pytest.fixture
def router():
    state = {"status": 200, "seen": []}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            state["seen"].append((self.path, self.headers["Authorization"], body))
            self.send_response(state["status"])
            self.end_headers()
            reply = {
                "choices": [{"message": {"content": "The team agreed the launch."}}]
            }
            self.wfile.write(json.dumps(reply).encode())

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state["url"] = f"http://127.0.0.1:{server.server_port}"
    yield state
    server.shutdown()


def analyse():
    request = MeetingAnalyseRequest(
        meeting_id="m-1",
        title="Launch",
        occurred_at=datetime(2026, 12, 1, tzinfo=UTC),
        transcript="We agreed to launch. Action: Priya will send the plan by Friday.",
    )
    return request, MeetingIntelligenceEngine().analyse(request)


def test_summary_is_added_to_the_draft_and_stays_private(router):
    request, result = analyse()
    actions = result.action_items
    router_summary.add_summary(
        result, request, base_url=router["url"], api_key="k", timeout=5
    )
    path, authorization, body = router["seen"][0]
    assert path == "/v1/chat/completions" and authorization == "Bearer k"
    assert body["router"]["sensitive"] is True
    assert result.follow_up.body.startswith(
        "Summary (AI draft, please check)\nThe team agreed"
    )
    email = next(
        c for c in result.integration_commands if c.operation == "draft_follow_up"
    )
    assert email.payload["body"] == result.follow_up.body
    assert result.action_items == actions


def test_router_failure_leaves_the_deterministic_result(router):
    router["status"] = 503
    request, result = analyse()
    before = result.follow_up.body
    router_summary.add_summary(
        result, request, base_url=router["url"], api_key="k", timeout=5
    )
    assert result.follow_up.body == before
    assert "follow_up.model_unavailable" in result.audit_events
