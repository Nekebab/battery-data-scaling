import json
from pathlib import Path
from app.model import crossing_times, predict
from app.schemas import Discharge

WEIGHTS = json.loads(Path(__file__).with_name("weights.json").read_text())


def estimate(cycle: Discharge) -> float:
    times = crossing_times(cycle.time_s, cycle.voltage_v)
    if not 1500 <= times[-1] <= 3700:
        raise ValueError("Для этой модели напряжение должно достичь 3.2 В за 1500–3700 с")
    return round(min(100, max(0, 100 * predict(times, WEIGHTS))), 2)
