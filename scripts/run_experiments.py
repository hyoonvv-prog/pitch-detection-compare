"""세 방식을 같은 조건에서 돌려 결과를 CSV로 저장한다.

실행: python scripts/run_experiments.py   (몇 분 걸림)

입력 소리는 src/synth.py 로 그때그때 만든다. 시드가 고정이라 누가 돌려도 같은 소리가 나온다.
(들어 볼 수 있는 예시 WAV 는 scripts/make_examples.py 로 만든다.)

결과
  results/main.csv       음색 x 잡음 x 음 높이 x 반복 별 추정값과 오차 (창 2048 = 128ms)
  results/window.csv     창(소리 조각) 길이를 바꿨을 때
  results/threshold.csv  YIN 기준값(threshold)을 바꿨을 때
  results/unbiased.csv   자기상관을 (n - tau) 로 나눈 변형
  results/timing.csv     창 길이별 1회 실행 시간
  results/env.txt        실험 환경
"""
import csv
import os
import platform
import sys
import time

import numpy as np

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from src.pitch import METHODS, autocorr, yin  # noqa: E402
from src.synth import SR, TIMBRES, make_tone, note_freq  # noqa: E402

NOTES = list(range(40, 89, 3))   # E2(82Hz) ~ E6(1319Hz), 3반음 간격, 17개
SNRS = [None, 20, 10, 0]         # 잡음 없음, 20dB, 10dB, 0dB
TRIALS = 6                       # 조건마다 반복 (매번 음을 ±50센트 무작위로 어긋나게 + 위상 무작위)
WINDOW = 2048


def cents(est, true):
    return 1200 * np.log2(est / true)


def verdict(err):
    if abs(err) < 50:
        return "correct"
    if 1100 < err < 1300:
        return "octave_up"
    if -1300 < err < -1100:
        return "octave_down"
    return "other"


def trials(timbre, snr, notes, window, seed_tag):
    """(정답 주파수, 소리) 를 차례로 만든다."""
    rng = np.random.default_rng([list(TIMBRES).index(timbre), 999 if snr is None else snr,
                                 window, seed_tag])
    for midi in notes:
        for _ in range(TRIALS):
            f = note_freq(midi) * 2 ** (rng.uniform(-50, 50) / 1200)
            yield midi, f, make_tone(f, timbre, window, snr, rng)


def row(timbre, snr, midi, f, name, est, t, **extra):
    err = cents(est, f)
    r = {"timbre": timbre, "snr": "inf" if snr is None else snr, "midi": midi,
         "f_true": round(f, 3), "method": name, "f_est": round(est, 3),
         "cents_err": round(err, 2), "verdict": verdict(err), "time_us": round(t * 1e6, 1)}
    r.update(extra)
    return r


def run(fn, x):
    t0 = time.perf_counter()
    est = fn(x, SR)
    return est, time.perf_counter() - t0


def main_experiment():
    rows = []
    for timbre in TIMBRES:
        for snr in SNRS:
            for midi, f, x in trials(timbre, snr, NOTES, WINDOW, 1):
                for name, fn in METHODS.items():
                    est, t = run(fn, x)
                    rows.append(row(timbre, snr, midi, f, name, est, t))
            ok = {m: np.mean([r["verdict"] == "correct" for r in rows
                              if r["timbre"] == timbre and r["snr"] == ("inf" if snr is None else snr)
                              and r["method"] == m]) for m in METHODS}
            print(f"main {timbre:9} SNR {str(snr):4} 정답률 " +
                  "  ".join(f"{m} {v*100:5.1f}%" for m, v in ok.items()))
    return rows


def window_experiment():
    rows = []
    for window in [256, 512, 1024, 2048, 4096]:
        for midi, f, x in trials("string", 20, NOTES, window, 2):
            for name, fn in METHODS.items():
                est, t = run(fn, x)
                rows.append(row("string", 20, midi, f, name, est, t, window=window))
        print(f"window {window} 완료")
    return rows


def threshold_experiment():
    rows = []
    for th in [0.05, 0.1, 0.15, 0.2, 0.3, 0.5]:
        for snr in [None, 10, 0]:
            for timbre in TIMBRES:
                for midi, f, x in trials(timbre, snr, NOTES, WINDOW, 3):
                    est, t = run(lambda s, sr: yin(s, sr, threshold=th), x)
                    rows.append(row(timbre, snr, midi, f, "YIN", est, t, threshold=th))
        print(f"threshold {th} 완료")
    return rows


def unbiased_experiment():
    rows = []
    for snr in SNRS:
        for midi, f, x in trials("string", snr, NOTES, WINDOW, 4):
            for variant, fn in [("biased", autocorr),
                                ("unbiased", lambda s, sr: autocorr(s, sr, unbiased=True))]:
                est, t = run(fn, x)
                rows.append(row("string", snr, midi, f, "Autocorr", est, t, variant=variant))
    print("unbiased 완료")
    return rows


def timing_experiment():
    rows = []
    rng = np.random.default_rng(7)
    for window in [256, 512, 1024, 2048, 4096, 8192]:
        x = make_tone(220.0, "string", window, 20, rng)
        for name, fn in METHODS.items():
            ts = []
            for _ in range(30):
                t0 = time.perf_counter()
                fn(x, SR)
                ts.append(time.perf_counter() - t0)
            rows.append({"window": window, "method": name,
                         "median_us": round(float(np.median(ts)) * 1e6, 1)})
        print(f"timing {window} 완료")
    return rows


def write_csv(name, rows):
    with open(os.path.join(ROOT, "results", name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    write_csv("main.csv", main_experiment())
    write_csv("window.csv", window_experiment())
    write_csv("threshold.csv", threshold_experiment())
    write_csv("unbiased.csv", unbiased_experiment())
    write_csv("timing.csv", timing_experiment())
    with open(os.path.join(ROOT, "results", "env.txt"), "w", encoding="utf-8") as f:
        f.write(f"Python {platform.python_version()}, numpy {np.__version__}\n{platform.platform()}\n"
                f"CPU: {platform.processor() or platform.machine()}, 코어 {os.cpu_count()}개\n"
                f"샘플링 주파수 {SR}Hz, 기본 창 {WINDOW}샘플, 조건마다 {TRIALS}회 반복\n")
    print("완료 -> results/")
