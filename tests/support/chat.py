"""Trusted loopback clients for synthetic chat tests."""

from fastapi.testclient import TestClient

from backend.demo import WEB_ORIGIN


def connect(app) -> TestClient:
    return TestClient(
        app,
        base_url="http://127.0.0.1:8000",
        client=("127.0.0.1", 5001),
        headers={"Origin": WEB_ORIGIN, "X-AfterHours": "demo"},
    )


def turn(client: TestClient, revision: int, kind: str, **args):
    return client.post("/local/turn", json={"revision": revision, "intent": {"kind": kind, **args}})
