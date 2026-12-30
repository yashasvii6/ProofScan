from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")

def test_samples_render_without_error():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    at.radio[0].set_value("Try a sample").run()
    for s in ["Hydrating Face Serum", "Millet Crunch Snack", "Coconut Hair Oil"]:
        at.selectbox[1].set_value(s).run()
        assert not at.exception
    at.selectbox[1].set_value("Hydrating Face Serum").run()
    assert any("Use with care" in m.value for m in at.markdown)

def test_typed_ingredients_flow():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.radio[0].set_value("Type ingredients").run()
    at.text_area[0].set_value("Ingredients: Aqua, Glycerin, Xyzzy").run()
    at.button[0].click().run()
    assert not at.exception
    assert any("recognised" in c.value for c in at.caption) or any("recognised" in s.value for s in at.subheader)
