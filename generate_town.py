"""Generate a staged town story and run the existing render pipeline."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Each shot uses an existing set and animation supported by plan_story.
BEATS = [
    ("At school, {hero} discovered a {object} that could rewind any sound.", "school_front", "shock"),
    ("He tested it beside the busy entrance.", "school_front", "look"),
    ("A bell rang twice, even though nobody touched it.", "school_hall", "shock"),
    ("His friend {friend} pointed toward the empty classroom.", "school_hall", "point"),
    ("They hurried inside to find the source.", "school_hall", "walk"),
    ("The little device started replaying every whisper in the room.", "school_hall", "shock"),
    ("They covered it with a jacket, but the noise grew louder.", "school_hall", "look"),
    ("Then {hero} remembered the button on its side.", "school_hall", "point"),
    ("He pressed it, and the hallway finally went quiet.", "school_hall", "nod"),
    ("Outside, they laughed when the morning bell rang normally.", "school_front", "wave"),
]


def make_plan(hero="Leo", friend="Mia", obj="pocket recorder"):
    for value in (hero, friend, obj):
        if not value.strip() or len(value) > 60:
            raise ValueError("Names and object must contain 1–60 characters")
    beats = []
    for i, (line, location, action) in enumerate(BEATS):
        place = {"hero": [-2.5, 0.5, 50], "friend": [2.5, 0.5, -50]}
        acts = [{"who": "hero", "do": "look", "at": 0}]
        if action == "walk":
            acts += [{"who": "hero", "do": "walk", "to": [0, 0.5], "at": 0.4}]
        elif action == "point":
            acts += [{"who": "friend", "do": "point", "xy": [-2, 0.5], "at": 0.5}]
        else:
            acts += [{"who": "hero", "do": action, "at": 0.5}]
        beats.append({"text": line.format(hero=hero, friend=friend, object=obj),
                      "set": location, "place": place, "do": acts, "life": [2, 1]})
    return {"cast": {"hero": "red", "friend": "mia"}, "beats": beats}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--hero", default="Leo")
    ap.add_argument("--friend", default="Mia")
    ap.add_argument("--object", default="pocket recorder")
    ap.add_argument("--render", choices=["preview", "final"])
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--target", type=float, default=50)
    a = ap.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", a.name):
        ap.error("Name must contain only letters, numbers, underscores or hyphens")
    if a.jobs < 1 or a.target <= 0:
        ap.error("Jobs and target must be positive")
    os.environ["TOWN_GEOMETRY"] = "1"
    plan = make_plan(a.hero, a.friend, a.object)
    dest = ROOT / "bounce" / "clips" / a.name
    if dest.exists():
        ap.error("Clip already exists; choose a new name")
    subprocess.run([sys.executable, str(ROOT / "make_video.py"), "new", a.name], check=True, cwd=ROOT)
    (dest / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf8")
    (dest / "script.txt").write_text(" ".join(b["text"] for b in plan["beats"]), encoding="utf8")
    print("Staged", dest, flush=True)
    if a.render:
        if not shutil.which("ffmpeg"):
            ap.error("ffmpeg is required for rendering")
        for command in (["voice", a.name, "--target", str(a.target)],
                        ["check", a.name], [a.render, a.name, "--jobs", str(a.jobs)]):
            subprocess.run([sys.executable, str(ROOT / "make_video.py"), *command], check=True, cwd=ROOT)


if __name__ == "__main__":
    main()
