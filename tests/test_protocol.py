import unittest
import json
from reproduce import load, DATA
from ept.policy import run, recall


def verdict(b, v):
    if b == "dog":
        return v["safe"] and v["dx"] >= 0.05 and abs(v["dy"]) <= 0.1
    if b == "human":
        dx, z, roll, pitch = v["world"]
        return dx >= 0.3 and z > 0.82 and max(roll, pitch) < 0.5 and v["err"] <= 0.25
    if b != "panda":
        raise ValueError(b)
    return (
        v["two_finger_contact"]
        and v["peak_lift_m"] > 0.07
        and v["carried_xy_m"] > 0.07
        and v["carry_steps_with_two_fingers"] >= 40
        and v["released_on_table"]
        and v["goal_xy_error_m"] < 0.021
        and not v["arm_table_contact"]
        and v["camera_lower_box_to_robot_upper_bound_m"] > 0
    )


class Evidence(unittest.TestCase):
    def test_final_judge(self):
        rows = load("main")
        final = {
            tuple(key): v for key, v in json.loads((DATA / "final.json").read_text())
        }
        self.assertEqual(len(final), 438)
        for x in rows:
            k = tuple(x[n] for n in ["block", "body", "band", "method"])
            if int(x["invalid"]):
                self.assertNotIn(k, final)
                self.assertEqual(int(x["win"]), 0)
            else:
                self.assertEqual(int(verdict(k[1], final[k])), int(x["win"]))

    def test_ledger(self):
        rows = load("main")
        seen = set()
        for line, r in zip(
            (DATA / "traces.jsonl").read_text().splitlines(), rows, strict=True
        ):
            x = json.loads(line)
            key = tuple(str(x[k]) for k in ("block", "body", "band", "method"))
            self.assertEqual(
                key, tuple(r[k] for k in ("block", "body", "band", "method"))
            )
            seen.add(key)
            events = x["events"]
            self.assertEqual(sum("store" not in e for e in events), int(r["calls"]))
            self.assertLessEqual(int(r["calls"]), 25)
            self.assertEqual(sum("store" in e for e in events), int(r["stored"]))
            for j, e in enumerate(events):
                if "store" in e:
                    self.assertEqual(
                        [t["phase"] for t in events[j - 2 : j]], ["verify", "verify"]
                    )
                    self.assertTrue(
                        all(t["action"] == e["store"] for t in events[j - 2 : j])
                    )
                if "obs" in e:
                    self.assertEqual(
                        set(e["obs"]),
                        set(
                            dict(
                                panda="gap travel error",
                                human="arm tilt",
                                dog="estimate side tilt",
                            )[x["body"]].split()
                        ),
                    )
        self.assertEqual(len(seen), 450)

    def test_ambiguous_memory(self):
        e = {"scope": "human", "action": 2, "bin": [0]}
        a, msg = recall("human", [e, e], 0, lambda *_: dict(arm=0.5, tilt=0))
        self.assertEqual((a, msg), (0, "conflict"))

    def test_protected_input(self):
        with self.assertRaises(ValueError):
            run("human", 4, 1, lambda *_: dict(arm=0.1, tilt=0.1, world=1))

    def test_failed_confirmation(self):
        def observe(phase, a):
            return dict(arm=0.1 if phase == "search" and a == 2 else 0.6, tilt=0.1)

        result, _ = run("human", 4, 1, observe)
        self.assertEqual(result["stop"], "confirmation_failed")
        self.assertIsNone(result["entry"])
