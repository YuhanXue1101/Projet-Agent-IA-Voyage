import pytest
from streamlit.testing.v1 import AppTest

from travelagent.store import load


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_DB", str(tmp_path / "app.db"))
    return AppTest.from_file("../app.py", default_timeout=30).run()


def search(app, budget=None):
    if budget is not None:
        app.number_input[1].set_value(budget)
    app.button[0].click().run()
    assert not app.exception
    return app


def table(app, column):
    """Return the only table that has this column."""
    return next(t.value for t in app.table if column in t.value.columns)


def test_streamlit(app):
    assert app.button[0].label == "Search"
    search(app)
    assert app.metric[0].value == "736.00 €"
    search(app, 100)
    assert "at least" in app.warning[0].value
    app.selectbox[1].select("Not specified")
    search(app)
    assert "destination" in app.warning[0].value


def test_plan_shows_constraints_checks_sources_and_trace(app):
    search(app)
    constraints = table(app, "Constraint").set_index("Constraint")["Value"]
    assert constraints["Group budget"] == "1,000.00 €"
    assert constraints["Destination"] == "Rome"
    assert set(table(app, "Result")["Result"]) == {"✓ Pass"}
    assert set(table(app, "Used for")["Type"]) == {"synthetic"}
    trace = table(app, "Step")
    assert list(trace["Step"])[-2:] == ["check.plan", "finish"]
    assert "None" not in set(trace["Attempt"])


def test_free_days_have_a_reason(app):
    search(app, 600)
    assert app.metric[1].value == "0.00 €"
    days = table(app, "Plan")
    free = days[days["Plan"] == "Free day"]
    assert len(free) == 4
    assert set(free["Details"]) == {"Remaining visits exceed the budget"}


def test_budget_needs_approval(app):
    search(app, 100)
    assert not app.metric
    assert [b.label for b in app.button] == ["Search", "Approve 600.00 €", "Keep my budget"]
    app.button[1].click().run()
    assert not app.exception
    assert app.metric[0].value == "600.00 €"
    # The refused run is untouched and the approved run records the decision.
    assert load(1).request.budget_cents == 10000 and load(1).status == "failed"
    assert load(2).request.budget_cents == 60000
    assert (load(2).trace[0].step, load(2).trace[0].outcome) == ("approval.budget", "approved")


def test_refusal_keeps_the_budget(app):
    search(app, 100)
    app.button[2].click().run()
    assert not app.exception and not app.metric
    assert "Original budget kept" in app.info[0].value
    assert table(app, "Constraint").set_index("Constraint")["Value"]["Group budget"] == "100.00 €"
    with pytest.raises(KeyError):
        load(2)


def test_changing_mode_hides_the_old_result(app):
    search(app)
    app.radio[0].set_value("Collected data").run()
    app.radio[1].set_value("Explore detailed offers and activities").run()
    assert not app.exception and not app.metric
    search(app)
    assert set(table(app, "Used for")["Type"]) == {"historical", "estimated"}
