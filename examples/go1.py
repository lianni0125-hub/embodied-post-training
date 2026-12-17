"""Replay the measured Go1 example in Figure 2."""

from replay import verify
from reproduce import DATA
import json

if __name__ == "__main__":
    for line in (DATA / "traces.jsonl").read_text().splitlines():
        row = json.loads(line)
        if (row["body"], row["block"], row["method"], row["band"]) == (
            "dog",
            0,
            4,
            "R",
        ):
            print(verify(row, verbose=True))
            break
    else:
        raise RuntimeError("Example absent")
