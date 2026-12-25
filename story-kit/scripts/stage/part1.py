"""Example staging for the example story. Copy the idea for part2.py, part3.py ... of a real story."""
from stage.common import C, DLG, NIGHT, ST, cut  # noqa: F401

# stagings: background plate + characters (x, facing) + props
S = {
    "s1a": {"plate": "bg_village", "unit": DLG, "chars": [C("boy", 600, "r"), C("grandma", 1350, "l")]},
    "s1b": {"plate": "bg_village", "unit": DLG, "tint": "evening",
            "chars": [C("boy", 600, "r"), C("grandma", 1350, "l")]},
}
# what happens on each line: <scene>_<line number>
A = {
    "s1a_0": {"cam": {"z0": 1.0, "z1": 1.08}},
    "s1a_1": {"gesture": "explain"},
    "s1b_0": {"gesture": "explain2"},
}
# extra sounds: (line, sound name from script/sounds.json, seconds after the voice starts, volume)
SFX = [("s1a_0", "whoosh", 0.2, 0.2)]
