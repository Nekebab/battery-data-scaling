import csv
import json
from pathlib import Path
from urllib.request import urlretrieve
from scipy.io import loadmat
from app.model import LEVELS, crossing_times

SOURCE = "https://raw.githubusercontent.com/changyeon99/Battery-Data-Set/5301bd7e469dc8a1320b55719629571f2c02b6fc"
RAW = Path("data/raw")


def save_example(name, t, v, indices):
    example = {
        "battery_id": "B0018",
        "current_a": 2,
        "time_s": [round(float(t[i]), 3) for i in indices],
        "voltage_v": [round(float(v[i]), 6) for i in indices],
    }
    Path(f"examples/{name}.json").write_text(json.dumps(example) + "\n")


def prepare():
    RAW.mkdir(parents=True, exist_ok=True)
    rows = []
    for cell in ("B0005", "B0006", "B0007", "B0018"):
        path = RAW / f"{cell}.mat"
        if not path.exists():
            urlretrieve(f"{SOURCE}/{path.name}", path)
        cycles = loadmat(path, simplify_cells=True)[cell]["cycle"]
        discharges = [c["data"] for c in cycles if c["type"] == "discharge"]
        for n, data in enumerate(discharges, 1):
            t, v = data["Time"], data["Voltage_measured"]
            rows.append([cell, n, *crossing_times(t, v), data["Capacity"]])
            if cell == "B0018" and n in (1, len(discharges)):
                idx = {0, len(t) - 1}
                for level in LEVELS:
                    i = next(j for j, u in enumerate(v) if u <= level)
                    idx.update((i - 1, i))
                save_example("cycle" if n == 1 else "aged", t, v, sorted(idx))
                if n == 1:
                    save_example("full_cycle", t, v, range(len(t)))
    with open("data/cycles.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["battery_id", "cycle", "t38", "t36", "t34", "t32", "capacity_ah"])
        out.writerows(rows)


if __name__ == "__main__":
    prepare()
