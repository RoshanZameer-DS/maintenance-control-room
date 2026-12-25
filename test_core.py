import pandas as pd
import core

df = core.make_orders()


def test_no_leak():
    train, test = core.split(df)
    assert train.closed.max() < test.created.min()


def test_model_beats_coordinator_rule():
    m = core.evaluate(df)
    assert m["auc_model"] > m["auc_rule"]
    assert m["caught_model"] >= m["caught_rule"]


def test_dispatch_list_only_open_jobs():
    now = pd.Timestamp("2026-12-15 09:00")
    live = core.dispatch_list(df)
    assert len(live) and (live.created <= now).all() and (live.closed > now).all()
    assert (live[live.hours_left < 0].action == "Overdue: escalate").all()


def test_repeat_assets_threshold():
    assert (core.repeat_assets(df).jobs >= 6).all()


def test_extra_technician_cuts_late_jobs():
    more = core.make_orders(crews={**core.CREWS, "HVAC": core.CREWS["HVAC"] + 1})
    assert len(more) == len(df) and (more.order == df.order).all()
    assert core.late_share(more)["HVAC"] <= core.late_share(df)["HVAC"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print(core.evaluate(df))
    live = core.dispatch_list(df)
    print(len(live), live.action.value_counts().to_dict(), len(core.repeat_assets(df)))
