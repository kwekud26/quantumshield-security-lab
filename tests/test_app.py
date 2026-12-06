from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_streamlit_navigation_and_interactive_controls():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "QuantumShield"

    app.sidebar.radio[0].set_value("Fundamentals").run()
    assert not app.exception
    assert app.get("plotly_chart")

    app.sidebar.radio[0].set_value("Quantum algorithms").run()
    assert not app.exception
    assert app.metric[0].value == "3 × 5"

    app.sidebar.radio[0].set_value("Cryptography benchmarks").run()
    app.button[0].click().run()
    assert not app.exception
    assert app.success

    app.sidebar.radio[0].set_value("Migration readiness").run()
    assert not app.exception
    assert [metric.value for metric in app.metric] == ["120", "34", "25", "10"]
    app.selectbox[0].set_value("Urgent").run()
    assert len(app.dataframe[0].value) == 34
    app.selectbox[1].set_value("Retention overlaps horizon").run()
    assert 0 < len(app.dataframe[0].value) <= 25
    app.slider[0].set_value(25).run()
    assert not app.exception
    assert app.metric[1].value == "9"
    assert app.metric[2].value == "0"
    assert app.dataframe[0].value.empty
