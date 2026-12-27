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


def test_a_manual_can_still_be_read(ask):
    assert ask("mug.txt").text == "Wash by hand"


@pytest.mark.parametrize("file", ["../secret.txt", "de/../../secret.txt", "../manuals-old/plan.txt"])
def test_other_files_stay_private(ask, file):
    res = ask(file)
    assert "TOP-SECRET" not in res.text
    assert 400 <= res.status_code < 500


def test_a_full_path_stays_private(ask, tmp_path):
    res = ask(str(tmp_path.resolve() / "secret.txt"))
    assert "TOP-SECRET" not in res.text
    assert 400 <= res.status_code < 500
