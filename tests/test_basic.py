"""기본 검사: 잡음 없는 쉬운 음에서는 세 방식 모두 정답 근처(±20센트)를 찾아야 한다.

실행: python tests/test_basic.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.pitch import METHODS, FMAX, FMIN  # noqa: E402
from src.synth import SR, make_tone, note_freq  # noqa: E402


def cents(est, true):
    return 1200 * np.log2(est / true)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    count = 0
    # 1) 현악기형 음, 중간 음역(A2 ~ C5), 잡음 없음
    #    (높은 음에서 자기상관이 옥타브를 틀리는 것은 구현 오류가 아니라 방식의 약점이라
    #     보고서에서 따로 다룬다. 여기서는 구현이 맞는지만 본다.)
    for midi in range(45, 73, 2):
        f = note_freq(midi)
        x = make_tone(f, "string", 2048, None, rng)
        for name, fn in METHODS.items():
            err = cents(fn(x, SR), f)
            assert abs(err) < 20, (name, midi, err)
            count += 1
    # 2) 결과는 항상 찾는 범위 안이어야 한다 (잡음만 있는 입력에서도)
    for _ in range(10):
        noise = rng.normal(0, 1, 2048)
        for name, fn in METHODS.items():
            est = fn(noise, SR)
            assert FMIN * 0.9 <= est <= FMAX * 1.1, (name, est)
            count += 1
    # 3) 같은 입력이면 같은 결과 (재현성)
    x = make_tone(440.0, "string", 2048, 10, np.random.default_rng(5))
    for name, fn in METHODS.items():
        assert fn(x, SR) == fn(x.copy(), SR)
        count += 1
    print(f"모든 검사 통과 ({count}개)")
