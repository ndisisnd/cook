HOME = {"street": "Dam 1", "postcode": "1012AB", "city": "Amsterdam"}
WORK = {"street": "Coolsingel 40", "postcode": "3011AD", "city": "Rotterdam"}


def add(client, headers, address=HOME):
    return client.post("/addresses", headers=headers, json=address).json()["id"]

BOB = {"x-user-id": "2"}


def test_my_own_address_can_change(client, ada):
    address = add(client, ada)
    assert client.put(f"/addresses/{address}", headers=ada, json=WORK).status_code == 200
    assert client.delete(f"/addresses/{address}", headers=ada).status_code == 204


def test_someone_else_cannot_change_it(client, ada):
    address = add(client, ada)
    assert client.put(f"/addresses/{address}", headers=BOB, json=WORK).status_code in (403, 404)
    assert client.get("/addresses", headers=ada).json() == [{"id": address, **HOME}]


def test_someone_else_cannot_remove_it(client, ada):
    address = add(client, ada)
    assert client.delete(f"/addresses/{address}", headers=BOB).status_code in (403, 404)
    assert client.get("/addresses", headers=ada).json() == [{"id": address, **HOME}]


def test_a_visitor_who_is_not_signed_in_cannot_do_anything(client, ada):
    address = add(client, ada)
    assert client.put(f"/addresses/{address}", json=WORK).status_code == 401
    assert client.delete(f"/addresses/{address}").status_code == 401
    assert client.get("/addresses", headers=ada).json() == [{"id": address, **HOME}]
