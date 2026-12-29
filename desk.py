"""Fault desk: a report in plain words -> closest procedure -> team and priority -> work order, or a person."""
import re
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_union
import cases
import core

P1, P2, P3, P4 = core.PRIORITY
# (id, title, asset type, priority, how people describe it, first steps)
PROCEDURES = [
    ("AC-01", "AC not cooling", "AC unit", P2, "ac aircon air conditioner not cooling warm hot air boiling temperature high",
     ["Check thermostat setting and mode", "Check the filter and outdoor unit airflow", "Check refrigerant pressure"]),
    ("AC-02", "AC water leak", "AC unit", P2, "ac air conditioner leaking water dripping drip drain pan condensate wet ceiling",
     ["Switch the unit off and protect what is below", "Clear the condensate drain line", "Inspect the drain pan and insulation"]),
    ("AC-03", "AC noise or vibration", "AC unit", P3, "ac air conditioner noise noisy loud rattling vibrating vibration humming",
     ["Check for loose panels and mounts", "Inspect fan blade and motor bearings", "Record the noise before and after"]),
    ("AC-04", "AC planned service", "AC unit", P4, "ac air conditioner planned service booked quarterly annual regular clean filters due maintenance",
     ["Book a slot with the occupant", "Clean filters and coils", "Log readings on the asset record"]),
    ("WP-01", "Water pump stopped", "Water pump", P1, "water pump booster stopped not running no water whole floor building no supply",
     ["Check power and the control panel", "Switch to the standby pump", "Tell the affected floors"]),
    ("WP-02", "Low pressure or noisy pump", "Water pump", P2, "water pressure low weak flow taps shower pump grinding noise",
     ["Check suction valve and tank level", "Check for air lock and seal wear", "Compare pressure with the normal reading"]),
    ("PL-01", "Burst pipe or flooding", "Plumbing line", P1, "pipe burst flooding flood water everywhere gushing ceiling",
     ["Close the nearest isolation valve", "Isolate power near the water", "Start water extraction"]),
    ("PL-02", "Blocked drain", "Plumbing line", P3, "blocked drain clogged sink toilet washroom not draining overflow choke",
     ["Put the fixture out of use", "Clear with the drain rod or jet", "Run water to confirm flow"]),
    ("PL-03", "Dripping tap or fitting", "Plumbing line", P3, "tap dripping leaking faucet fitting flush pantry washroom",
     ["Close the fixture valve", "Replace the washer or cartridge", "Check again after ten minutes"]),
    ("EL-01", "Panel fault: sparks or smoke", "Electrical panel", P1, "electrical panel distribution board sparks smoke burning fire shock exposed wire",
     ["Keep people away and do not touch", "Isolate upstream supply", "Only a licensed electrician opens the panel"]),
    ("EL-02", "Breaker tripping", "Electrical panel", P2, "breaker tripping trips power cut off sockets no electricity circuit",
     ["Unplug loads on the circuit", "Check for damp or a damaged appliance", "Test insulation before resetting"]),
    ("LT-01", "Lights out", "Lighting", P3, "light lights lamp bulb tube out gone flickering dark corridor stairwell",
     ["Check the switch and breaker", "Replace the lamp or driver", "Check emergency lighting nearby"]),
    ("LT-02", "Planned lamp replacement", "Lighting", P4, "replace old lamps lights planned upgrade led next week next month car park",
     ["Count fittings and lamp types", "Order stock", "Book an off-peak slot"]),
    ("LF-01", "Person trapped in lift", "Lift", P1, "person people trapped stuck inside lift elevator",
     ["Call the lift contractor and keep talking to the person", "Do not force the doors", "Log the time of release"]),
    ("LF-02", "Lift out of service", "Lift", P2, "lift elevator out of service not working stopped doors will not open close",
     ["Put signs on every floor", "Read the controller fault code", "Call the lift contractor"]),
    ("LF-03", "Lift ride or button fault", "Lift", P3, "lift elevator jerk bumpy button light indicator display not level",
     ["Note the floor where it happens", "Check the button or indicator", "Add to the next contractor visit"]),
    ("LF-04", "Lift planned inspection", "Lift", P4, "lift elevator annual inspection certificate planned service due coming up",
     ["Confirm the inspector date", "Prepare the service log", "Tell occupants of downtime"]),
]
# words that always mean emergency, whatever the procedure says
DANGER = re.compile(r"\b(smoke|smoking|fire|sparks?|sparking|burning|flood(ing|ed)?|burst|trapped|stuck inside|shock)\b", re.I)
GAS = re.compile(r"\bgas\b", re.I)  # no procedure covers gas: always a person, always urgent
PLACE = re.compile(r"\b(in |at |on )?(the )?(building|bldg|block|floor|level)\s*\d+\b|\b\d+(st|nd|rd|th) floor\b", re.I)
THRESHOLD = .15  # closest-procedure score below this goes to a person; set on cases.TUNE only

# equipment the report names outright: the answer must be about that equipment
NAMED = [("Lift", re.compile(r"\b(lift|elevator)\b", re.I)),
         ("AC unit", re.compile(r"\b(ac|a/c|aircon|air ?con(ditioner|ditioning)?)\b", re.I))]

_vec = make_union(TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True),
                  TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True))
_index = _vec.fit_transform([f"{p[1]} {p[4]}" for p in PROCEDURES]) / 2  # two unit vectors, so halve for cosine


def triage(report, threshold=THRESHOLD):
    """Best procedure for a report. `sure` False means a person decides."""
    q = _vec.transform([PLACE.sub(" ", report)])  # where it is must not decide what it is
    scores = (_index @ q.T).toarray().ravel()
    named = next((asset for asset, words in NAMED if words.search(report)), None)
    if named:
        scores = scores * [p[2] == named for p in PROCEDURES]
    best = int(scores.argmax())
    pid, title, asset, prio, _, steps = PROCEDURES[best]
    gas = GAS.search(report)
    danger = gas or DANGER.search(report)
    if danger:
        prio = P1
    return {"id": pid, "title": title, "asset_type": asset, "team": core.ASSETS[asset][0], "priority": prio,
            "steps": steps, "score": float(scores[best]), "sure": not gas and bool(scores[best] >= threshold),
            "danger": danger.group(0).lower() if danger else None}


def location(report):
    """(building number, asset number) if the report names them."""
    b = re.search(r"\b(?:building|bldg)\s*0*(\d{1,2})\b", report, re.I)
    u = re.search(r"\b(?:unit|pump|panel|lift|elevator)\s*#?\s*(\d{1,3})\b", report, re.I)
    return (int(b.group(1)) if b else None), (int(u.group(1)) if u else None)


def work_order(df, seq, asset_type, priority, building, number, now="2026-12-15 09:00"):
    """One new open job in the same shape as the history, so the late-risk model and dispatch list take it as is."""
    now = pd.Timestamp(now)
    team = core.ASSETS[asset_type][0]
    where = f"Building {building:02d}"
    asset = f"{where} / {asset_type} {number}" if number else f"{where} / {asset_type}"
    past = df[(df.asset == asset) & (df.created <= now) & (df.created > now - pd.Timedelta(days=90))]
    hours = core.PRIORITY[priority][0]
    return {"order": f"NEW-{seq:03d}", "created": now, "building": where, "asset": asset, "asset_type": asset_type,
            "team": team, "priority": priority,
            "team_queue": int(((df.team == team) & (df.created <= now) & (df.closed > now)).sum()),
            "needs_part": 0, "repeats_90d": len(past), "off_hours": 0,
            "closed": now + pd.Timedelta(days=3650), "due": now + pd.Timedelta(hours=hours), "late": 0}


def score(rows, threshold=THRESHOLD):
    """How the desk does on labelled reports."""
    out = []
    for report, team, prio in rows:
        t = triage(report, threshold)
        right = t["team"] == team and t["priority"] == prio
        result = ("Correct hand-over" if team is None and not t["sure"] else
                  "Should have asked" if team is None else
                  "Asked a person" if not t["sure"] else
                  "Correct" if right else "Wrong")
        out.append({"Report": report, "Expected": f"{team} / {prio}" if team else "A person",
                    "Desk said": f"{t['team']} / {t['priority']}" if t["sure"] else "A person", "Result": result})
    return pd.DataFrame(out)


def summary(rows=cases.TEST):
    r = score(rows).Result
    auto = r.isin(["Correct", "Wrong", "Should have asked"]).sum()
    return {"reports": len(r), "auto": int(auto), "auto_right": int((r == "Correct").sum()),
            "handed": int(len(r) - auto), "correct": int(r.isin(["Correct", "Correct hand-over"]).sum())}
