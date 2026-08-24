from monitors.mrkt import MRKTMonitor

def test_mrkt_parser_common_shape():
    row = {
        "id": "abc",
        "collectionName": "Whip Cupcake",
        "number": 1234,
        "price": 4.25,
        "modelName": "Blueberry Hill",
        "backdropName": "Midnight Blue",
        "symbolName": "Diamond",
        "deepLink": "https://t.me/mrkt/app",
    }
    g = MRKTMonitor.parse_gift(row)
    assert g.id == "mrkt:abc"
    assert g.name == "Whip Cupcake"
    assert g.number == 1234
    assert g.price == 4.25
    assert g.get_attribute("model") == "Blueberry Hill"
    assert g.get_attribute("backdrop") == "Midnight Blue"
    assert g.get_attribute("symbol") == "Diamond"

def test_mrkt_parser_nested_shape():
    row = {
        "gift_id": "xyz",
        "gift_name": "Toy Bear",
        "mint_number": "77",
        "sale_price": {"amount": "9.5"},
        "attributes": [
            {"type": "model", "value": "Pilot"},
            {"type": "background", "value": "Black"},
            {"type": "pattern", "value": "Star"},
        ],
    }
    g = MRKTMonitor.parse_gift(row)
    assert g.number == 77
    assert g.price == 9.5
    assert g.get_attribute("backdrop") == "Black"
    assert g.get_attribute("symbol") == "Star"
