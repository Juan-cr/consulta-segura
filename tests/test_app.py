from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_every_sample_button_works(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    app = AppTest.from_file(APP, default_timeout=30).run()
    for i in range(6):
        app.button(key=f"sample_{i}").click().run()
        assert not app.exception and not app.error
    assert "No se muestra un resultado" in app.info[0].value
