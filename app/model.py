from math import sumprod, tanh
LEVELS = (3.8, 3.6, 3.4, 3.2)


def crossing_times(time_s, voltage_v):
    result = []
    for level in LEVELS:
        i = next(j for j, v in enumerate(voltage_v) if v <= level)
        fraction = (voltage_v[i - 1] - level) / (voltage_v[i - 1] - voltage_v[i])
        result.append(time_s[i - 1] + fraction * (time_s[i] - time_s[i - 1]))
    return result


def predict(times, weights):
    x = [(t - m) / s for t, m, s in zip(times, weights["mean"], weights["scale"], strict=True)]
    hidden = [tanh(sumprod(x, w) + b) for w, b in zip(weights["w1"], weights["b1"], strict=True)]
    return sumprod(hidden, weights["w2"]) + weights["b2"]
