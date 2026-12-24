"""A second workspace's administrator tries every route against the first's meeting."""

import json
from uuid import uuid4

from fastapi.testclient import TestClient

from meeting_intelligence.config import Settings, get_settings
from meeting_intelligence.main import app


def test_no_route_reaches_another_workspace() -> None:
    keys = {name: f"wk-{uuid4().hex}{uuid4().hex}" for name in ("acme", "beta")}
    settings = Settings(
        RAEBURN_ENV="test",
        RAEBURN_API_KEY=f"bootstrap-{uuid4().hex}{uuid4().hex}",
        DATABASE_URL="sqlite+pysqlite:///:memory:",
        RAEBURN_WORKSPACE_API_KEYS=json.dumps(
            {
                key: {"workspace_id": name, "role": "admin", "subject": f"{name}-admin"}
                for name, key in keys.items()
            }
        ),
    )
    acme = {"x-api-key": keys["acme"]}
    beta = {"x-api-key": keys["beta"]}
    meeting = f"cross-{uuid4().hex}"
    body = {
        "meeting_id": meeting,
        "title": "Private",
        "transcript": (
            "We decided to create a GitHub issue. Sarah will create the GitHub "
            "issue by Friday."
        ),
        "context": {"repository": "Raebu/example"},
    }
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        client = TestClient(app)
        created = client.post("/v1/meetings/analyse", headers=acme, json=body)
        assert created.status_code == 200
        commands = [item["id"] for item in created.json()["integration_commands"]]
        decision = {"command_ids": commands, "approved_by": "beta-admin"}

        assert client.get(f"/v1/meetings/{meeting}", headers=beta).status_code == 404
        assert (
            client.get(f"/v1/meetings/{meeting}/export", headers=beta).status_code
            == 404
        )
        assert client.delete(f"/v1/meetings/{meeting}", headers=beta).status_code == 404
        for action in ("approve", "reject"):
            response = client.post(
                f"/v1/approvals/{meeting}/{action}", headers=beta, json=decision
            )
            assert response.status_code == 404
        pending = client.get("/v1/approvals", headers=beta).json()
        assert meeting not in json.dumps(pending)

        approved = client.post(
            f"/v1/approvals/{meeting}/approve",
            headers=acme,
            json={"command_ids": commands, "approved_by": "acme-admin"},
        )
        assert approved.status_code == 200
        jobs = client.get("/v1/dispatch", headers=acme).json()
        mine = [job for job in jobs if job["meeting_id"] == meeting]
        assert mine
        assert meeting not in json.dumps(
            client.get("/v1/dispatch", headers=beta).json()
        )
        for job in mine:
            job_id = job.get("id") or job["job_id"]
            for action in ("retry", "cancel"):
                response = client.post(f"/v1/dispatch/{job_id}/{action}", headers=beta)
                assert response.status_code >= 400

        assert client.get(f"/v1/meetings/{meeting}", headers=acme).status_code == 200
    finally:
        app.dependency_overrides.clear()
