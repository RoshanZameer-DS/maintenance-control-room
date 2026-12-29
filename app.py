"""The screen (ui/index.html) with the Python fault desk behind it. The earlier Streamlit screen is app_classic.py."""
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
import cases
import desk

st.set_page_config(page_title="Maintenance Control Room", layout="wide")
st.markdown("""<style>
header[data-testid="stHeader"], [data-testid="stToolbar"] {display:none}
.block-container {padding:0 !important; max-width:100% !important}
[data-testid="stVerticalBlock"] {gap:0}
iframe {height:100vh !important; display:block}
.stApp {background:#050e10}
</style>""", unsafe_allow_html=True)

screen = components.declare_component("control_room", path=str(Path(__file__).parent / "ui"))
PRI = {p: i for i, p in enumerate((desk.P1, desk.P2, desk.P3, desk.P4), 1)}


def answer(text):
    t = desk.triage(text)
    return {"sure": t["sure"], "danger": t["danger"], "score": round(t["score"], 2),
            "proc": [t["id"], t["title"], PRI[t["priority"]], t["asset_type"], None, t["steps"]]}


@st.cache_data
def fixed():
    """Answers for the example buttons and the test screen, worked out once so they show at once."""
    rows = desk.score(cases.TEST)
    person = lambda v: "Person" if v == "A person" else v
    tests = [{"t": r.Report, "e": person(r.Expected), "g": person(r["Desk said"]), "ok": r.Result.startswith("Correct")}
             for _, r in rows.iterrows()]
    examples = ["Water is dripping from the AC in the ceiling, right onto the desks. Building 11, second floor.",
                "Someone is trapped in the lift in Building 7 and it has stopped between floors.",
                "Something is not right in the back room, can somebody come and have a look?"]
    return tests, {t: answer(t) for t in examples + [c[0] for c in cases.TEST]}


tests, known = fixed()
asked = st.session_state.get("desk")  # the sentence the screen wants matched
if asked and asked not in known:
    known = {**known, asked: answer(asked)}
screen(tests=tests, known=known, key="desk", default=None)
