import altair as alt
import streamlit as st
import core

st.set_page_config(page_title="Maintenance Control Room", layout="wide")
BLUE, RED, AMBER, INK = "#3987e5", "#d03b3b", "#f5b942", "#8b9bb0"
st.markdown("""<style>
.block-container {padding-top: 3rem; max-width: 1400px}
[data-testid="stMetric"] {background:#1b2533; border-radius:14px; padding:16px 20px; border-left:4px solid #f5b942}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load(extra_team=None, extra=0):
    crews = dict(core.CREWS)
    if extra_team:
        crews[extra_team] += extra
    df = core.make_orders(crews=crews)
    return df, core.late_share(df)


@st.cache_data
def today():
    df = load()[0]
    return core.dispatch_list(df), core.repeat_assets(df), core.weekly_late(df), core.evaluate(df)


def style(chart, height):
    return (chart.properties(height=height).configure(background="transparent").configure_view(stroke=None)
            .configure_axis(labelColor=INK, titleColor=INK, gridColor="#263447", domain=False, ticks=False, labelFontSize=12)
            .configure_legend(labelColor=INK, title=None, orient="top"))


df, base = load()
live, repeats, weekly, proof = today()

st.title("Maintenance Control Room")
st.caption("All data is made up. Independent demo, not affiliated with any company. Snapshot: 15 Dec 2026, 09:00.")
pick = st.multiselect("Team", list(core.CREWS), placeholder="All teams")
teams = pick or list(core.CREWS)
live, weekly = live[live.team.isin(teams)], weekly[weekly.team.isin(teams)]
recent = df[df.team.isin(teams) & (df.created <= "2026-12-15 09:00") & (df.created > "2026-09-16 09:00")]
done = recent[recent.closed <= "2026-12-15 09:00"]

a, b, c, d = st.columns(4)
a.metric("On time, last 90 days", f"{1 - done.late.mean():.0%}")
b.metric("Open jobs now", len(live))
c.metric("Overdue now", int((live.hours_left < 0).sum()))
d.metric("Waiting on a part", int(live.needs_part.sum()))

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("Late jobs by week")
    w = weekly.groupby("created")[["sum", "size"]].sum().reset_index()
    w["share"] = w["sum"] / w["size"]
    base_line = alt.Chart(w).encode(x=alt.X("created:T", title=None),
                                    y=alt.Y("share:Q", title=None, axis=alt.Axis(format="%")),
                                    tooltip=[alt.Tooltip("created:T", title="Week ending"),
                                             alt.Tooltip("share:Q", title="Late", format=".0%")])
    st.altair_chart(style(base_line.mark_area(color=AMBER, opacity=.15) + base_line.mark_line(color=AMBER, strokeWidth=2.5)
                          + base_line.mark_circle(color=AMBER, size=60), 260), width="stretch", theme=None)
with right:
    st.subheader("Open work by team")
    t = live.assign(state=live.hours_left.lt(0).map({True: "Overdue", False: "Still in time"}))
    t = t.groupby(["team", "state"]).size().reset_index(name="jobs")
    bars = alt.Chart(t).mark_bar(cornerRadiusEnd=4, stroke="#0f1720", strokeWidth=2).encode(
        y=alt.Y("team:N", title=None, sort="-x"), x=alt.X("jobs:Q", title=None),
        color=alt.Color("state:N", scale=alt.Scale(domain=["Still in time", "Overdue"], range=[BLUE, RED])),
        order=alt.Order("state:N", sort="descending"), tooltip=["team", "state", "jobs"])
    st.altair_chart(style(bars, 260), width="stretch", theme=None)

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("Where the trouble is: jobs in 90 days")
    h = recent.groupby(["building", "asset_type"]).size().reset_index(name="jobs")
    heat = alt.Chart(h).encode(x=alt.X("building:N", title=None, axis=alt.Axis(labelAngle=0, labelExpr="slice(datum.label, -2)")),
                               y=alt.Y("asset_type:N", title=None))
    cells = heat.mark_rect(stroke="#0f1720", strokeWidth=2, cornerRadius=4).encode(
        color=alt.Color("jobs:Q", scale=alt.Scale(range=["#1b2533", AMBER], interpolate="lab"), legend=None),
        tooltip=["building", "asset_type", "jobs"])
    nums = heat.mark_text(fontSize=11).encode(text="jobs:Q", color=alt.condition(
        alt.datum.jobs > h.jobs.quantile(.8), alt.value("#0f1720"), alt.value("#dbe4f0")))
    st.altair_chart(style(cells + nums, 290), width="stretch", theme=None)
    st.caption("Columns are building numbers. Brighter means more jobs.")
with right:
    st.subheader("Repeat offenders")
    r = repeats[repeats.asset_type.map(lambda k: core.ASSETS[k][0]).isin(teams)].head(8)
    rb = alt.Chart(r).mark_bar(color=AMBER, cornerRadiusEnd=4).encode(
        y=alt.Y("asset:N", title=None, sort="-x", axis=alt.Axis(labelLimit=230)),
        x=alt.X("jobs:Q", title=None, scale=alt.Scale(domainMax=int(r.jobs.max() * 1.12) + 1 if len(r) else 10)),
        tooltip=["asset", "jobs", "late"])
    st.altair_chart(style(rb + rb.mark_text(align="left", dx=5, color="#dbe4f0").encode(text="jobs:Q"), 290),
                    width="stretch", theme=None)

st.subheader("What if we add or remove a technician?")
x, y, z = st.columns([2, 2, 3], gap="large")
team = x.selectbox("Team", list(core.CREWS), index=list(core.CREWS).index("Plumbing"))
change = y.radio("Change", [-1, 1, 2], index=1, horizontal=True,
                 format_func=lambda n: f"{n:+d} technician{'s' if abs(n) > 1 else ''}")
new = load(team, change)[1][team]
z.metric(f"{team}: jobs finished late, last 90 days", f"{new:.0%}",
         f"{(new - base[team]) * 100:+.0f} points from {base[team]:.0%} today", delta_color="inverse")

st.subheader("Do these first")
show = live.assign(risk=live.risk * 100)[["action", "order", "priority", "asset", "team", "hours_left", "risk"]]
st.dataframe(show.rename(columns={"action": "Action", "order": "Work order", "priority": "Priority", "asset": "Asset",
                                  "team": "Team", "hours_left": "Hours left", "risk": "Late risk at logging"}),
             hide_index=True, width="stretch", height=390, column_config={
                 "Hours left": st.column_config.NumberColumn(format="%.0f"),
                 "Late risk at logging": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f%%")})

with st.expander("How it was tested"):
    st.write(f"The model learns only from jobs closed before the test period, then ranks {proof['jobs_tested']:,} later "
             f"jobs. The riskiest 20% holds {proof['caught_model']:.0%} of the jobs that ran late. It uses priority, "
             "asset type, team queue, parts, repeat history and time of day.")
