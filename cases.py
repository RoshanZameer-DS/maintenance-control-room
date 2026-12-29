"""Made-up fault reports with the right answer: (report, team, priority). Team None means: hand to a person.

TUNE is used to set the hand-over threshold. TEST is never used for tuning; it is what the screen reports.
"""
P1, P2, P3, P4 = "P1 Emergency", "P2 Urgent", "P3 Routine", "P4 Planned"

TUNE = [
    ("AC not cooling at all in the server room", "HVAC", P2),
    ("air conditioner is dripping water onto the desk", "HVAC", P2),
    ("strange rattling noise from the AC in meeting room", "HVAC", P3),
    ("AC filters are due for their regular clean", "HVAC", P4),
    ("burning smell coming out of the AC vent", "HVAC", P1),
    ("no water on the whole floor, pump seems to have stopped", "Plumbing", P1),
    ("water pressure is very low in the washrooms", "Plumbing", P2),
    ("pipe burst and the corridor is flooding", "Plumbing", P1),
    ("kitchen sink is blocked and not draining", "Plumbing", P3),
    ("tap keeps dripping in the pantry", "Plumbing", P3),
    ("sparks from the distribution board", "Electrical", P1),
    ("breaker keeps tripping on level 2", "Electrical", P2),
    ("two tube lights out in the corridor", "Electrical", P3),
    ("person stuck inside the lift", "Lifts", P1),
    ("lift is out of service and doors will not open", "Lifts", P2),
    ("lift makes a jerk when it stops", "Lifts", P3),
    ("the coffee machine is broken", None, None),
    ("please send someone", None, None),
    ("Something is not right in the back room, can somebody come and have a look?", None, None),
    ("chair in reception has a wobbly leg", None, None),
]

TEST = [
    ("Water leaking from the AC unit in Building 11, 3rd floor", "HVAC", P2),
    ("office is boiling, the aircon blows warm air", "HVAC", P2),
    ("AC is very loud and vibrating since this morning", "HVAC", P3),
    ("need the quarterly AC service booked", "HVAC", P4),
    ("smoke from the air conditioning unit", "HVAC", P1),
    ("booster pump not running, no water upstairs", "Plumbing", P1),
    ("weak water flow from all the taps on floor 5", "Plumbing", P2),
    ("water pump is making a grinding noise", "Plumbing", P2),
    ("ceiling is flooding from a broken pipe", "Plumbing", P1),
    ("toilet drain blocked in the ground floor washroom", "Plumbing", P3),
    ("leaking tap in the gents", "Plumbing", P3),
    ("electrical panel is smoking", "Electrical", P1),
    ("power keeps tripping in the pantry sockets", "Electrical", P2),
    ("light bulb gone in the stairwell", "Electrical", P3),
    ("replace the old lamps in the car park next month", "Electrical", P4),
    ("two people trapped in elevator 2", "Lifts", P1),
    ("elevator not working since 8am", "Lifts", P2),
    ("lift button light is not working", "Lifts", P3),
    ("annual lift inspection is coming up", "Lifts", P4),
    ("there is a gas smell near the plant room", None, None),
    ("the parking barrier arm is bent", None, None),
    ("something is wrong upstairs", None, None),
    ("glass door at the entrance is cracked", None, None),
]
