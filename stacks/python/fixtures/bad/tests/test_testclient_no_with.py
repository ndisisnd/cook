# expect: pattern testclient-needs-with
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI(max_body_size=1_048_576)


def test_root():
    client = TestClient(app)
    assert client.get("/").status_code == 404
