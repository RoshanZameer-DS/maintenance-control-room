# Maintenance Control Room

A planning screen for a building maintenance team: which open jobs are about to miss their deadline,
what to send a technician to first, and which equipment keeps failing.

- `core.py`: made-up work orders, a logistic regression for late jobs, the dispatch list, repeat failures
- `app.py`: the screen
- `test_core.py`: checks, including that the model never trains on the test window

Live: https://maintenance-control-room.streamlit.app/

Run: `pip install -r requirements.txt`, then `streamlit run app.py`.

All data is made up. Independent demo, not affiliated with any company.
