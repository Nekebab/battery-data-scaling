import csv
import json
from pathlib import Path
import numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from app.model import predict


def train():
    with open("data/cycles.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    x = np.array([[r[k] for k in ("t38", "t36", "t34", "t32")] for r in rows], float)
    y = np.array([float(r["capacity_ah"]) / 2.0 for r in rows])
    test = np.array([r["battery_id"] == "B0018" for r in rows])

    scaler = StandardScaler().fit(x[~test])
    net = MLPRegressor(
        hidden_layer_sizes=(8,),
        activation="tanh",
        solver="lbfgs",
        alpha=0.01,
        tol=1e-6,
        max_iter=1000,
        random_state=42,
    )
    net.fit(scaler.transform(x[~test]), y[~test])
    weights = {
        "mean": scaler.mean_.tolist(),
        "scale": scaler.scale_.tolist(),
        "w1": net.coefs_[0].T.tolist(),
        "b1": net.intercepts_[0].tolist(),
        "w2": net.coefs_[1].ravel().tolist(),
        "b2": net.intercepts_[1].item(),
    }
    predictions = np.array([predict(row, weights) for row in x])
    np.testing.assert_allclose(predictions, net.predict(scaler.transform(x)), atol=1e-12)
    mae = np.mean(np.abs(predictions[test] - y[test])) * 100
    Path("app/weights.json").write_text(json.dumps(weights, indent=2) + "\n")
    print(f"Train: {(~test).sum()}, test B0018: {test.sum()}, MAE: {mae:.3f} pp")


if __name__ == "__main__":
    train()
