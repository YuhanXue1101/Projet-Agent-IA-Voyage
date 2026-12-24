import pytest
from streamlit.testing.v1 import AppTest

from evaluation.charts import development_rows, latency_chart, rate_chart, rate_table, wilson
from evaluation.replay import cases, replay


def row(k, n, system="harness"):
    return {"system": system, "metric": "Task success", "numerator": k, "denominator": n}


def test_sample_size_is_always_labelled():
    table = rate_table([row(15, 20), row(9, 20, "baseline")])
    assert list(table["label"]) == ["15/20", "9/20"]
    spec = rate_chart([row(15, 20), row(9, 20, "baseline")], "Test").to_json()
    assert "15/20" in spec and "9/20" in spec


def test_zero_denominator_is_not_zero_percent():
    table = rate_table([row(0, 0)])
    assert table["rate"].isna().all()
    assert table["label"][0] == "n/a (0 cases)"
    assert rate_chart([row(0, 0)], "Test").to_dict()


def test_wilson():
    low, high = wilson(15, 20)
    assert (round(low, 3), round(high, 3)) == (0.531, 0.888)
    assert wilson(7, 7)[1] == 1 and wilson(7, 7)[0] < 0.7


@pytest.mark.parametrize("bad", [row(3, 2), row(-1, 2), row(1, 2, "other")])
def test_invalid_rows(bad):
    with pytest.raises(ValueError):
        rate_table([bad])


def test_development_preview():
    rates, latency = development_rows([replay(case) for case in cases()])
    assert [(r["numerator"], r["denominator"]) for r in rates] == [(7, 7), (1, 1), (2, 10)]
    assert "harness (n=7)" in latency_chart(latency, "Test").to_json()


def test_preview_page():
    app = AppTest.from_file("../evaluation/charts.py", default_timeout=30).run()
    assert not app.exception
    assert "do not compare" in app.warning[0].value
