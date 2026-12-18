from streamlit.testing.v1 import AppTest


def test_streamlit(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_DB", str(tmp_path / "app.db"))
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.button[0].click().run()
    assert not app.exception
    assert app.metric[0].value == "736.00 €"
    app.number_input[1].set_value(100)
    app.button[0].click().run()
    assert not app.exception
    assert "minimum" in app.warning[0].value
    app.selectbox[1].select("À préciser")
    app.button[0].click().run()
    assert not app.exception
    assert "destination" in app.warning[0].value
