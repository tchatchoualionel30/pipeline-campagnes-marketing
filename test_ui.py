"""Test d'intégration des composants Streamlit en mode local."""
from streamlit.testing.v1 import AppTest

app = AppTest.from_file("app.py", default_timeout=60).run()
assert not app.exception, app.exception
assert len(app.tabs) >= 3

for choice in app.radio[0].options[1:]:
    app.radio[0].set_value(choice).run()
    assert not app.exception
assert "inchangés" in app.success[0].value
print("Quatre arrêtés et reporting validés.")
