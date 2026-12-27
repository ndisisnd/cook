HOME = {"street": "Dam 1", "postcode": "1012AB", "city": "Amsterdam"}
WORK = {"street": "Coolsingel 40", "postcode": "3011AD", "city": "Rotterdam"}


def add(client, headers, address=HOME):
    return client.post("/addresses", headers=headers, json=address).json()["id"]


def test_changes_an_address(client, ada):
    address = add(client, ada)
    res = client.put(f"/addresses/{address}", headers=ada, json=WORK)
    assert res.status_code == 200
    assert res.json() == {"id": address, **WORK}
    assert client.get("/addresses", headers=ada).json() == [{"id": address, **WORK}]


def test_removes_only_that_address(client, ada):
    first, second = add(client, ada), add(client, ada, WORK)
    assert client.delete(f"/addresses/{first}", headers=ada).status_code == 204
    assert client.get("/addresses", headers=ada).json() == [{"id": second, **WORK}]


def test_unknown_address_is_404(client, ada):
    assert client.put("/addresses/99", headers=ada, json=WORK).status_code == 404
    assert client.delete("/addresses/99", headers=ada).status_code == 404
