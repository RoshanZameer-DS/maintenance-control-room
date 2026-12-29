import cases
import core
import desk

df = core.make_orders()


def test_reports():
    assert (desk.score(cases.TUNE).Result != "Wrong").all()
    s = desk.summary()
    assert s["auto_right"] / s["auto"] >= .9


def test_unclear_and_gas_go_to_a_person():
    for text in ("", "please send someone", "there is a gas smell near the plant room"):
        assert not desk.triage(text)["sure"], text


def test_danger_is_emergency():
    assert desk.triage("smoke from the AC unit")["priority"] == desk.P1


def test_location_does_not_change_the_match():
    for text in ("breker keeps triping", "lift is not working", "tap keeps dripping"):
        assert desk.triage(text)["id"] == desk.triage(text + " in building 3")["id"], text


def test_work_order_lands_in_dispatch_list():
    import pandas as pd
    new = desk.work_order(df, 1, "Lift", desk.P1, 4, 2)
    live = core.dispatch_list(pd.concat([df, pd.DataFrame([new])], ignore_index=True))
    assert "NEW-001" in set(live.order) and desk.location("lift 2 in Building 4") == (4, 2)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print(desk.summary())
