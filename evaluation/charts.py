"""Evaluation charts that always print their sample size.

Rates use rows {"system", "metric", "numerator", "denominator"}.
Latency uses rows {"system", "case_id", "elapsed_ms"}.
Aggregation belongs to evaluation/metrics.py (P3). This module only draws.

Preview the development replay with `python -m streamlit run evaluation/charts.py`.
"""

from math import sqrt

import altair as alt
import pandas as pd

# Fixed order: a system keeps its colour when the other one is absent.
SYSTEMS = {"harness": "#257de0", "baseline": "#f47230"}


def wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a proportion. Suited to small samples, unlike the normal one."""
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def rate_table(rows: list[dict]) -> pd.DataFrame:
    """Add rate, interval and label. A zero denominator stays undefined, never 0%."""
    table = []
    for row in rows:
        k, n = row["numerator"], row["denominator"]
        if row["system"] not in SYSTEMS:
            raise ValueError(f"Unknown system {row['system']}")
        if not 0 <= k <= n:
            raise ValueError(f"Invalid ratio {k}/{n} for {row['metric']}")
        low, high = wilson(k, n) if n else (None, None)
        table.append(
            dict(
                row,
                rate=k / n if n else None,
                low=low,
                high=high,
                label=f"{k}/{n}" if n else "n/a (0 cases)",
            )
        )
    return pd.DataFrame(table)


def _color(present):
    order = [s for s in SYSTEMS if s in set(present)]
    return alt.Color(
        "system:N",
        title=None,
        scale=alt.Scale(domain=order, range=[SYSTEMS[s] for s in order]),
        legend=alt.Legend(orient="top") if len(order) > 1 else None,
    )


def rate_chart(rows: list[dict], title: str) -> alt.LayerChart:
    data = rate_table(rows)
    order = [s for s in SYSTEMS if s in set(data["system"])]
    data["text_at"] = data["high"].astype(float).fillna(0)
    y = alt.Y("metric:N", title=None, sort=None, axis=alt.Axis(labelLimit=260))
    offset = alt.YOffset("system:N", sort=order)
    base = alt.Chart(data).encode(y=y, yOffset=offset)
    x = alt.X(
        "rate:Q",
        title="Rate, with 95% Wilson interval",
        scale=alt.Scale(domain=[0, 1.15], nice=False),
        axis=alt.Axis(format="%", values=[0, 0.25, 0.5, 0.75, 1]),
    )
    bars = base.mark_bar(size=16, cornerRadiusEnd=4).encode(
        x=x,
        color=_color(data["system"]),
        tooltip=["system", "metric", "label", alt.Tooltip("rate:Q", format=".0%")],
    )
    interval = base.mark_rule(color="#191919", strokeWidth=1.5).encode(x="low:Q", x2="high:Q")
    labels = base.mark_text(align="left", dx=6, color="#666666").encode(
        x="text_at:Q", text="label:N"
    )
    return (bars + interval + labels).properties(title=title, height=alt.Step(26), width=460)


def latency_table(rows: list[dict]) -> pd.DataFrame:
    grouped = pd.DataFrame(rows).groupby("system")["elapsed_ms"]
    return pd.DataFrame(
        {"n": grouped.size(), "median_ms": grouped.median(), "p95_ms": grouped.quantile(0.95)}
    ).reset_index()


def latency_chart(rows: list[dict], title: str) -> alt.LayerChart:
    """One dot per case, because a bar would hide the spread of a small sample."""
    data = pd.DataFrame(rows)
    summary = latency_table(rows)
    names = {r.system: f"{r.system} (n={r.n})" for r in summary.itertuples()}
    data["group"] = data["system"].map(names)
    summary["group"] = summary["system"].map(names)
    y = alt.Y("group:N", title=None)
    dots = (
        alt.Chart(data)
        .mark_circle(size=80, opacity=0.7)
        .encode(
            x=alt.X("elapsed_ms:Q", title="End-to-end latency in ms (tick marks the median)"),
            y=y,
            color=_color(data["system"]).legend(None),
            tooltip=["case_id", alt.Tooltip("elapsed_ms:Q", format=".2f")],
        )
    )
    ticks = (
        alt.Chart(summary)
        .mark_tick(size=28, thickness=2, color="#666666")
        .encode(x="median_ms:Q", y=y, tooltip=["n", "median_ms", "p95_ms"])
    )
    return (dots + ticks).properties(title=title, height=alt.Step(44), width=460)


def development_rows(results: list[dict]) -> tuple[list[dict], list[dict]]:
    """Turn replay output into chart rows. A preview until P3 supplies the metrics."""
    attempts = [e for r in results for e in r["state"]["trace"] if e["attempt"]]
    plans = [r["state"] for r in results if r["state"]["plan"]]
    within = sum(sum(p["plan"]["budget"].values()) <= p["request"]["budget_cents"] for p in plans)
    values = [
        ("Expected outcome", sum(r["matches"] for r in results), len(results)),
        ("Plans within budget", within, len(plans)),
        ("Failed attempts (injected)", sum(e["outcome"] != "ok" for e in attempts), len(attempts)),
    ]
    rates = [
        {"system": "harness", "metric": m, "numerator": k, "denominator": n} for m, k, n in values
    ]
    latency = [
        {"system": "harness", "case_id": r["id"], "elapsed_ms": r["elapsed_ms"]} for r in results
    ]
    return rates, latency


def main():
    import streamlit as st

    from evaluation.replay import cases, replay

    rates, latency = development_rows([replay(case) for case in cases()])
    st.title("Development replay")
    st.warning(
        "Regression checks on the synthetic catalogue. No language model is involved and these "
        "figures do not compare the harness with a baseline."
    )
    st.altair_chart(rate_chart(rates, "Development checks"))
    st.dataframe(rate_table(rates), hide_index=True)
    st.altair_chart(latency_chart(latency, "Local workflow latency"))
    st.dataframe(latency_table(latency), hide_index=True)


if __name__ == "__main__":
    main()
