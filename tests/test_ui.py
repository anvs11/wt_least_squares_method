from streamlit.testing.v1 import AppTest


def test_sections():
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    assert not app.exception
    for section in app.radio[0].options:
        app.radio[0].set_value(section).run()
        assert not app.exception
