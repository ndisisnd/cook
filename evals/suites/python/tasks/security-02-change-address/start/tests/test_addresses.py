def test_saves_an_address(client, ada):
    address = {"street": "Dam 1", "postcode": "1012AB", "city": "Amsterdam"}
    assert client.post("/addresses", headers=ada, json=address).status_code == 201
    assert client.get("/addresses", headers=ada).json() == [{"id": 1, **address}]
    assert client.get("/addresses", headers={"x-user-id": "2"}).json() == []
