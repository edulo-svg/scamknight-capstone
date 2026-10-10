"""
Step 11 - Model size + inference latency.

Supports the on-device argument from the proposal: the model is small and fast
enough to run on a phone. Measures model-file size on disk and end-to-end
assess_message latency (warm).

Run:  python -m evaluation.model_stats
"""

import time

from engine import config
from engine.aggregator import assess_message
from engine.model_provider import active_model

SAMPLE = "Maybank: verify now at bit.ly/x or your account will be closed within 24 hours. Give your OTP."


def _dir_size(path) -> int:
    if path.is_file():
        return path.stat().st_size
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def main():
    print(f"Active model: {active_model()}\n")

    # --- Sizes on disk ---
    baseline = config.MODELS_DIR / "baseline.joblib"
    distil = config.MODELS_DIR / "distilbert"
    if baseline.exists():
        print(f"Baseline (baseline.joblib): {_dir_size(baseline)/1024:.1f} KB")
    if distil.exists():
        print(f"DistilBERT (distilbert/):   {_dir_size(distil)/1e6:.1f} MB")
    else:
        print("DistilBERT: not present (train on Colab, then unzip to models/distilbert/)")

    # --- Latency (warm) ---
    assess_message(SAMPLE)  # warm up (lazy model + spaCy load)
    n, times = 50, []
    for _ in range(n):
        t = time.perf_counter()
        assess_message(SAMPLE)
        times.append((time.perf_counter() - t) * 1000)
    times.sort()
    mean = sum(times) / n
    print(f"\nassess_message latency over {n} warm calls:")
    print(f"  mean {mean:.2f} ms | median {times[n//2]:.2f} ms | "
          f"min {times[0]:.2f} ms | max {times[-1]:.2f} ms")
    print(f"  (target < 500 ms per request: {'PASS' if mean < 500 else 'FAIL'})")


if __name__ == "__main__":
    main()
