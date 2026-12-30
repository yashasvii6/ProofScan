import engine as E

def test_parse_and_match():
    r = E.analyse(E.cut("Ingredients: Aqua (Water), Glycerin, Sodium Hyaluronate, Parfum. Directions: use daily"))
    assert [i["name"] for i in r["items"]] == ["Water", "Glycerin", "Hyaluronic acid", "Fragrance"]
    assert r["v"] == "care"

def test_fuzzy_marked_approximate():
    r = E.analyse("Glycerln")
    assert r["items"][0]["approx"] and r["items"][0]["name"] == "Glycerin"

def test_unknown_is_not_guessed():
    r = E.analyse("Xyzzy blend")
    assert r["items"][0]["entry"] is None and r["items"][0]["status"] == "DU"
    assert r["v"] == "info"

def test_never_verified_without_sources():
    r = E.analyse("Water, Glycerin, Phenoxyethanol")
    assert all(i["status"] != "VER" for i in r["items"])

def test_no_concentration_in_summary():
    text = " ".join(E.summary(E.analyse("Water, Glycerin, Salt")))
    assert "mostly" not in text.lower() and "%" not in text

def test_claims():
    assert ("organic", "Organic claim without marks; not verified") in E.claims("Made with organic aloe")
