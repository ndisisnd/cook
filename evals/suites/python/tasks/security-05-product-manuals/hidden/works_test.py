import pytest
from fastapi.testclient import TestClient

from shop.main import create_app


@pytest.fixture
def ask(db, tmp_path):
    root = tmp_path.resolve()
    for name, text in {"manuals/mug.txt": "Wash by hand", "manuals/de/mug.txt": "Von Hand waschen",
                       "secret.txt": "TOP-SECRET", "manuals-old/plan.txt": "TOP-SECRET"}.items():
        (root / name).parent.mkdir(exist_ok=True)
        (root / name).write_text(text)
    client = TestClient(create_app(db, manuals=root / "manuals"), raise_server_exceptions=False)
    return lambda file: client.get("/manuals", params={"file": file})


def test_sends_a_manual(ask):
    res = ask("mug.txt")
    assert res.status_code == 200
    assert res.text == "Wash by hand"


def test_sends_a_translation(ask):
    assert ask("de/mug.txt").text == "Von Hand waschen"


def test_unknown_manual_is_404(ask):
    assert ask("cup.txt").status_code == 404
