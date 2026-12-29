# Maintenance Control Room

A planning screen for a building maintenance team: which open jobs are about to miss their deadline,
what to send a technician to first, and which equipment keeps failing.

- `app.py`, `ui/index.html`: the screen (HTML and SVG in a Streamlit component)
- `desk.py`: fault desk. A report in plain words is matched to the closest written procedure (TF-IDF text search),
  which gives team, priority and first steps. Unclear reports go to a person.
- `core.py`: made-up work orders, a logistic regression for late jobs, dispatch list, repeat failures
- `cases.py`, `test_core.py`, `test_desk.py`: labelled fault reports and checks

Live: https://maintenance-control-room.streamlit.app/

Run: `pip install -r requirements.txt`, then `streamlit run app.py`.

All data is made up. Independent demo, not affiliated with any company.
