"""WAV 파일 하나의 음 높이를 세 방식으로 찾아 보여 준다. (직접 녹음한 소리로 해 보기용)

실행: python scripts/detect_wav.py examples/A3_220Hz_string.wav
      python scripts/detect_wav.py 내녹음.wav --start 0.5     (0.5초 지점부터 분석)

16비트 PCM WAV 만 읽는다. 스테레오면 두 채널을 평균한다.
"""
import argparse
import os
import sys
import wave

import numpy as np

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from src.pitch import METHODS  # noqa: E402

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def note_name(f):
    midi = 69 + 12 * np.log2(f / 440.0)
    n = int(round(midi))
    return f"{NAMES[n % 12]}{n // 12 - 1} ({(midi - n) * 100:+.0f}센트)"


def read_wav(path):
    with wave.open(path, "rb") as f:
        if f.getsampwidth() != 2:
            raise SystemExit("16비트 PCM WAV 만 읽을 수 있습니다.")
        sr = f.getframerate()
        ch = f.getnchannels()
        x = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype(float)
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x / 32768.0, sr


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("wav")
    ap.add_argument("--start", type=float, default=None, help="분석 시작 시각(초). 기본: 가운데")
    args = ap.parse_args()
    x, sr = read_wav(args.wav)
    n = int(0.128 * sr)  # 실험과 같은 128ms
    if len(x) < n:
        raise SystemExit("파일이 너무 짧습니다 (0.13초 이상 필요).")
    s = int(args.start * sr) if args.start is not None else (len(x) - n) // 2
    seg = x[s:s + n]
    print(f"{os.path.basename(args.wav)}  ({sr}Hz, {s / sr:.2f}초부터 {n / sr * 1000:.0f}ms 분석)")
    for name, fn in METHODS.items():
        f = fn(seg, sr)
        print(f"  {name:9} {f:8.1f} Hz   {note_name(f)}")
