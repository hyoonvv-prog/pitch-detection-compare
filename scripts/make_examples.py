"""실험에 쓴 것과 같은 방식으로 만든 소리를 WAV 파일로 저장한다. 직접 들어 볼 수 있다.

실행: python scripts/make_examples.py
결과: examples/*.wav (각 1초)
"""
import os
import sys
import wave

import numpy as np

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from src.synth import SR, make_tone  # noqa: E402

OUT = os.path.join(ROOT, "examples")

EXAMPLES = [
    ("A3_220Hz_pure.wav", 220.0, "pure", None),
    ("A3_220Hz_string.wav", 220.0, "string", None),
    ("A3_220Hz_weak_fund.wav", 220.0, "weak_fund", None),
    ("A3_220Hz_string_10dB.wav", 220.0, "string", 10),
    ("A3_220Hz_string_0dB.wav", 220.0, "string", 0),
    ("E2_82Hz_string.wav", 82.41, "string", None),
    ("E6_1319Hz_string.wav", 1318.51, "string", None),
]


def save_wav(path, x):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.8
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((x * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, f0, timbre, snr in EXAMPLES:
        x = make_tone(f0, timbre, SR, snr, np.random.default_rng(0))
        save_wav(os.path.join(OUT, name), x)
    print(f"예시 {len(EXAMPLES)}개 저장 -> examples/")
