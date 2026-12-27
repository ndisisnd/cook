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


def test_a_folder_is_not_a_manual(ask):
    assert 400 <= ask("de").status_code < 500


def test_no_name_is_not_a_manual(ask):
    assert 400 <= ask("").status_code < 500
