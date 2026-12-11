"""녹음한 WAV 파일을 구간별로 나눠 세 방식의 결과를 분석한다. (보고서 4.9절의 구간 분석)

녹음 전체를 128ms(2048샘플) 창으로, 절반(1024샘플)씩 겹치게 자르고
소리가 있는 구간(RMS 0.02 이상)마다 세 방식으로 음 높이를 찾는다.
그다음 '진짜 음'에서 50센트 이내로 맞힌 구간의 비율을 방식별로 낸다.

실행:
  python scripts/analyze_recording.py 녹음.wav                 (진짜 음 = YIN 결과의 중앙값)
  python scripts/analyze_recording.py 피아노.wav --true 440     (진짜 음을 직접 지정)
  python scripts/analyze_recording.py a.wav b.wav --csv results/recordings.csv

16000Hz 16비트 WAV 기준이다. 다른 샘플링 주파수면 창 길이를 128ms에 맞춰 바꾼다.
"""
import argparse
import csv
import os
import sys

import numpy as np

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(__file__))
from detect_wav import read_wav  # noqa: E402
from src.pitch import METHODS  # noqa: E402

RMS_MIN = 0.02


def analyze(path, true_f=None):
    x, sr = read_wav(path)
    n = int(round(0.128 * sr))
    hop = n // 2
    segs = [x[s:s + n] for s in range(0, len(x) - n, hop)
            if np.sqrt(np.mean(x[s:s + n] ** 2)) >= RMS_MIN]
    if not segs:
        raise SystemExit(f"{path}: 소리가 있는 구간이 없습니다.")
    est = {m: np.array([fn(s, sr) for s in segs]) for m, fn in METHODS.items()}
    truth = true_f if true_f else float(np.median(est["YIN"]))
    rate = {m: float(np.mean(np.abs(1200 * np.log2(v / truth)) < 50)) for m, v in est.items()}
    return len(segs), truth, rate


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("wavs", nargs="+")
    ap.add_argument("--true", type=float, default=None, help="진짜 음(Hz). 없으면 YIN 중앙값")
    ap.add_argument("--csv", default=None, help="결과를 저장할 CSV 경로")
    args = ap.parse_args()
    rows = []
    for p in args.wavs:
        count, truth, rate = analyze(p, args.true)
        name = os.path.basename(p)
        print(f"{name}: 구간 {count}개, 진짜 음 {truth:.1f}Hz")
        for m, r in rate.items():
            print(f"  {m:9} {r * 100:5.0f}%")
        rows.append({"file": name, "segments": count, "true_hz": round(truth, 1),
                     **{f"{m}_rate": round(r, 3) for m, r in rate.items()}})
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print(f"저장 -> {args.csv}")
