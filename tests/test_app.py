from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_streamlit_navigation_and_interactive_controls():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    assert app.sidebar.radio[0].value == "Executive Overview"
    assert len(app.get("plotly_chart")) == 2

    app.sidebar.radio[0].set_value("Quantum Computing Lab").run()
    assert not app.exception
    assert app.get("plotly_chart")

    app.sidebar.radio[0].set_value("Quantum Algorithms").run()
    assert not app.exception
    assert app.metric[0].value == "3 × 5"

    app.sidebar.radio[0].set_value("Cryptography Benchmarks").run()
    app.button[0].click().run()
    assert not app.exception
    assert app.success

    app.sidebar.radio[0].set_value("Enterprise Risk Assessment").run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 121
    app.selectbox[0].set_value("Urgent").run()
    assert len(app.dataframe[0].value) == 34
    app.selectbox[1].set_value("Retention overlaps horizon").run()
    assert 0 < len(app.dataframe[0].value) <= 25
    app.slider[0].set_value(25).run()
    assert not app.exception
    assert app.dataframe[0].value.empty
    app.selectbox[1].set_value("All").run()
    assert len(app.dataframe[0].value) == 9
    app.sidebar.radio[0].set_value("Reports").run()
    assert any("25-year scenario" in line.value for line in app.caption)


def test_guided_demo_and_hybrid_page():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.button[0].click().run()
    assert not app.exception
    assert app.sidebar.radio[0].value == "Quantum Computing Lab"
    app.sidebar.radio[0].set_value("Hybrid Key Establishment").run()
    next(button for button in app.button if button.label == "Run hybrid exchange").click().run()
    assert not app.exception
    assert any("Hybrid peers opened" in result.value for result in app.success)
    app.sidebar.radio[0].set_value("Reports").run()
    next(button for button in app.button if button.label == "Finish guide").click().run()
    assert app.sidebar.radio[0].value == "Executive Overview"
    assert any("Guided demo complete" in line.value for line in app.success)
