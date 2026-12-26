"""Zippto Night Owl dashboard. Run from the repo root:  streamlit run dashboard/app.py"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")

BLUE, ORANGE, AQUA, YELLOW, VIOLET, RED = "#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2", "#ec4647"
BANDS = ["12-2 AM (night)", "2-4 AM (night)", "4 AM-12 PM", "12-6 PM", "6-10 PM", "10 PM-12 AM"]
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
GROUPS = {"free_delivery": "Free delivery", "control": "Control"}
METRICS = ["Orders", "GMV", "AOV", "Margin per order", "Repeat rate", "On-time %"]
LAUNCH_WEEK = 9
WEEK_START = pd.Timestamp("2026-08-03")
ALL_CITIES, ALL_STORES = "All cities", "All stores"


@st.cache_data
def load():
    d = pd.read_parquet(Path(__file__).parent / "dashboard_data.parquet")
    d["experiment_group"] = d["experiment_group"].map(GROUPS)
    d["period"] = d["is_night"].map({True: "Night", False: "Day"})
    return d


def week_label(w):
    return f"W{w} ({(WEEK_START + pd.Timedelta(weeks=w - 1)).strftime('%d %b')})"


def summarise(d, by=None):
    """All six metrics, for the whole slice or for each value of `by`."""
    keys = [by] if isinstance(by, str) else list(by or [])
    if not keys:
        d, keys = d.assign(_all=0), ["_all"]
    out = d.groupby(keys, observed=True).agg(
        **{"Orders": ("gmv", "size"), "GMV": ("gmv", "sum"), "AOV": ("gmv", "mean"),
           "Margin per order": ("margin", "mean"), "On-time %": ("on_time", "mean")})
    per_customer = d.groupby(keys + ["customer_id"], observed=True).size()
    out["Repeat rate"] = (per_customer >= 2).groupby(level=list(range(len(keys)))).mean() * 100
    out["On-time %"] = out["On-time %"].astype(float) * 100
    return out[METRICS]


def show(metric, v):
    if pd.isna(v):
        return "–"
    if metric == "Orders":
        return f"{v:,.0f}"
    if metric == "GMV":
        return f"₹{v/1e7:,.2f} cr" if v >= 1e7 else f"₹{v/1e5:,.1f} L"
    if metric in ("AOV", "Margin per order"):
        return f"{'−' if v < 0 else ''}₹{abs(v):,.1f}"
    return f"{v:.1f}%"


def style(fig, height=340):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=28, b=8), plot_bgcolor="#ffffff",
                      paper_bgcolor="#ffffff", font=dict(color="#191919", size=13),
                      legend=dict(orientation="h", y=1.12, x=0), hoverlabel=dict(bgcolor="#ffffff"), bargap=0.35)
    fig.update_xaxes(showgrid=False, linecolor="#cccccc", tickfont_color="#666666")
    fig.update_yaxes(gridcolor="#ececec", zerolinecolor="#999999", tickfont_color="#666666")
    return fig


CONFIG = {"displayModeBar": False}
df = load()

st.title("Zippto Night Owl")
st.caption("Are late-night orders making or losing money? Delivered orders only, after cleaning. All times in IST.")

# ---------- Filters: one row, applied to everything below ----------
f1, f2, f3, f4 = st.columns([1.5, 1.2, 1.4, 1.1])
weeks = f1.select_slider("Weeks", options=list(range(1, 17)), value=(LAUNCH_WEEK, 16), format_func=week_label,
                         help="Night delivery launched in week 9 (28 Sep).")
cities = f2.multiselect("City", CITIES, placeholder="All cities")
bands = f3.multiselect("Hour band", BANDS, placeholder="All hours")
group = f4.selectbox("Experiment group", ["All customers", *GROUPS.values()])

d = df[df["week"].between(*weeks)]
if cities:
    d = d[d["city"].isin(cities)]
if bands:
    d = d[d["hour_band"].isin(bands)]
if group != "All customers":
    d = d[d["experiment_group"] == group]
if d.empty:
    st.info("No orders match these filters. Night orders only exist from week 9.")
    st.stop()

# ---------- Headline numbers ----------
HELP = {
    "Orders": "Delivered orders.",
    "GMV": "Before refunds and discounts.",
    "AOV": "Average order value: GMV per order.",
    "Margin per order": "22% of (GMV − discount) + delivery fee − rider − packaging − night store cost. "
                        "Refunds and daytime store costs are not included.",
    "Repeat rate": "Of customers with an order in this selection, the share with 2 or more.",
    "On-time %": "Delivered within the promised time: 15 minutes at night, 10 minutes by day.",
}
total = summarise(d).iloc[0]
for col, m in zip(st.columns(6), METRICS):
    col.metric(m, show(m, total[m]), help=HELP[m], border=True)

by_period = summarise(d, "period")
if len(by_period) == 2:
    t = by_period.reindex(["Night", "Day"])
    st.dataframe(pd.DataFrame({m: [show(m, v) for v in t[m]] for m in METRICS},
                              index=pd.Index(t.index, name="Night vs day")), width="stretch")

# ---------- Trend ----------
st.subheader("Trend by week")
c1, c2, _ = st.columns([1, 1, 2])
trend_metric = c1.selectbox("Metric", METRICS, index=3, key="trend_metric")
split = c2.selectbox("Split by", ["Night vs day", "Experiment group", "City", "No split"])
SPLITS = {"Night vs day": ("period", {"Night": BLUE, "Day": ORANGE}),
          "Experiment group": ("experiment_group", {"Free delivery": AQUA, "Control": VIOLET}),
          "City": ("city", dict(zip(CITIES, [BLUE, ORANGE, AQUA, YELLOW])))}
axis = [week_label(w) for w in range(weeks[0], weeks[1] + 1)]
fig = go.Figure()
if split == "No split":
    lines = {"All": (summarise(d, "week"), BLUE)}
else:
    column, colours = SPLITS[split]
    full = summarise(d, [column, "week"])
    lines = {k: (full.loc[k], c) for k, c in colours.items() if k in full.index.get_level_values(0)}
for name, (t, colour) in lines.items():
    fig.add_scatter(x=[week_label(w) for w in t.index], y=t[trend_metric], name=name, mode="lines+markers",
                    line=dict(color=colour, width=2), marker=dict(size=8),
                    customdata=[show(trend_metric, v) for v in t[trend_metric]],
                    hovertemplate="<b>%{customdata}</b>  " + name + "<extra></extra>")
style(fig).update_layout(hovermode="x unified", showlegend=len(lines) > 1)
fig.update_xaxes(categoryorder="array", categoryarray=axis)
if trend_metric in ("Orders", "GMV"):
    fig.update_yaxes(rangemode="tozero")
if trend_metric in ("Repeat rate", "On-time %"):
    fig.update_yaxes(ticksuffix="%")
if trend_metric in ("GMV", "AOV", "Margin per order"):
    fig.update_yaxes(tickprefix="₹")
st.plotly_chart(fig, width="stretch", config=CONFIG)

# ---------- City x hour band ----------
st.subheader("Margin per order by city and hour band")
st.caption("Blue makes money, red loses money.")
grid = summarise(d, ["city", "hour_band"])["Margin per order"].unstack()
grid = grid.reindex(index=[c for c in CITIES if c in grid.index], columns=[b for b in BANDS if b in grid.columns])
fig = go.Figure(go.Heatmap(
    z=grid.values, x=list(grid.columns), y=list(grid.index), zmid=0, zmin=-120, zmax=120, xgap=2, ygap=2,
    colorscale=[[0, "#ec4647"], [0.5, "#efefef"], [1, "#519ced"]], showscale=False,
    text=[[show("Margin per order", v) for v in r] for r in grid.values], texttemplate="%{text}",
    textfont=dict(color="#191919", size=14), hovertemplate="%{y}, %{x}<br><b>%{text}</b> per order<extra></extra>"))
style(fig, 90 + 48 * len(grid)).update_yaxes(autorange="reversed", tickfont_color="#191919")
st.plotly_chart(fig, width="stretch", config=CONFIG)

# ---------- Drill-down: city -> store -> hour ----------
st.subheader("Drill down: city → store → hour")
st.session_state.setdefault("drill_city", ALL_CITIES)
st.session_state.setdefault("drill_store", ALL_STORES)
st.session_state.setdefault("clicks", 0)
city_options = [ALL_CITIES] + [c for c in CITIES if c in set(d["city"])]
if st.session_state.drill_city not in city_options:
    st.session_state.drill_city = ALL_CITIES


def reset_store():
    st.session_state.drill_store = ALL_STORES


g1, g2, g3, _ = st.columns([1, 1, 1, 1])
drill_metric = g1.selectbox("Metric", METRICS, index=3, key="drill_metric")
city = g2.selectbox("City", city_options, key="drill_city", on_change=reset_store)
if city == ALL_CITIES:
    store_options = [ALL_STORES]
else:
    store_options = [ALL_STORES] + sorted(d.loc[d["city"] == city, "store_id"].unique())
if st.session_state.drill_store not in store_options:
    reset_store()
store = g3.selectbox("Store", store_options, key="drill_store", disabled=city == ALL_CITIES)

if city == ALL_CITIES:
    level, part, hint = "city", d, "Click a bar to see that city's stores."
elif store == ALL_STORES:
    level, part, hint = "store_id", d[d["city"] == city], f"{city}: click a bar to see that store by hour."
else:
    level, part, hint = "hour", d[d["store_id"] == store], f"{store}, {city}: every hour with orders."
st.caption(hint)
t = summarise(part, level)
if level == "city":
    t = t.reindex([c for c in CITIES if c in t.index])
labels = [f"{h:02d}:00" for h in t.index] if level == "hour" else list(t.index)
vals = t[drill_metric]
fig = go.Figure(go.Bar(
    x=labels, y=vals, marker_color=[RED if v < 0 else BLUE for v in vals], marker_cornerradius=4,
    text=[show(drill_metric, v) for v in vals] if len(vals) <= 8 else None, textposition="outside",
    customdata=[[show(m, r[m]) for m in METRICS] for _, r in t.iterrows()],
    hovertemplate="<b>%{x}</b><br>" + "<br>".join(f"{m}: %{{customdata[{i}]}}" for i, m in enumerate(METRICS))
                  + "<extra></extra>"))
style(fig).update_xaxes(type="category")
fig.update_yaxes(tickprefix="₹" if drill_metric in ("GMV", "AOV", "Margin per order") else "",
                 ticksuffix="%" if "%" in drill_metric or "rate" in drill_metric else "")
chart_key = f"drill_chart_{st.session_state.clicks}"


def clicked():
    points = st.session_state[chart_key]["selection"]["points"]
    if points:
        st.session_state["drill_city" if level == "city" else "drill_store"] = points[0]["x"]
        st.session_state.clicks += 1


if level == "hour":
    st.plotly_chart(fig, width="stretch", config=CONFIG)
else:
    st.plotly_chart(fig, width="stretch", config=CONFIG, key=chart_key, on_select=clicked, selection_mode="points")
table = pd.DataFrame({m: [show(m, v) for v in t[m]] for m in METRICS}, index=pd.Index(labels, name=level.replace("_id", "")))
st.dataframe(table, width="stretch")

with st.expander("Definitions and limits"):
    st.markdown("\n".join(f"- **{m}:** {HELP[m]}" for m in METRICS) + """
- **Night** is 12 AM to 4 AM. Night delivery launched on 28 September 2026 (week 9).
- **Night store cost** is ₹2,300 per night-enabled store per night, shared equally by that store-night's orders. Filtering
  to one experiment group keeps that same share per order.
- **Night vs day margin** isn't fully like for like, because daytime store costs aren't in the cost sheet.
- **Experiment group** filters show each group's customers. For the tested effect of free delivery, use the experiment readout.""")
