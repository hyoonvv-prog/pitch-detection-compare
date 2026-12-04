"""실험용 음 만들기.

음 = 기본음(f0) + 배음(2*f0, 3*f0, ...) 의 합. 배음의 세기를 바꾸면 '음색'이 달라진다.
정답 주파수를 알고 만들기 때문에 각 방식이 얼마나 틀렸는지 정확히 잴 수 있다.
"""
import numpy as np

SR = 16000  # 샘플링 주파수 (1초에 16000개 값)

# 음색: k번째 배음(k=1이 기본음)의 세기
TIMBRES = {
    "pure": lambda k: 1.0 if k == 1 else 0.0,          # 순음 (배음 없음)
    "string": lambda k: 1.0 / k,                        # 현악기형 (배음이 점점 약해짐)
    "weak_fund": lambda k: 0.15 if k == 1 else 1.0 / k,  # 기본음이 2배음보다 약한 소리
}
N_HARMONICS = 8


def note_freq(midi):
    """MIDI 음 번호 -> 주파수. 69번 = 라(A4) = 440Hz."""
    return 440.0 * 2 ** ((midi - 69) / 12)


def make_tone(f0, timbre, n_samples, snr_db=None, rng=None):
    """주파수 f0, 음색 timbre 인 소리 n_samples 개를 만든다.
    snr_db: 신호 대 잡음비(dB). None이면 잡음 없음. 0dB면 잡음과 신호의 세기가 같다.
    배음마다 위상(시작 위치)은 무작위로 준다.
    """
    rng = rng or np.random.default_rng(0)
    t = np.arange(n_samples) / SR
    x = np.zeros(n_samples)
    amp = TIMBRES[timbre]
    for k in range(1, N_HARMONICS + 1):
        a = amp(k)
        if a == 0 or k * f0 >= SR / 2:  # 나이퀴스트 주파수를 넘는 배음은 뺀다
            continue
        x += a * np.sin(2 * np.pi * k * f0 * t + rng.uniform(0, 2 * np.pi))
    x /= np.sqrt(np.mean(x ** 2))  # 세기(RMS)를 1로 맞춘다
    if snr_db is not None:
        x += rng.normal(0, 10 ** (-snr_db / 20), n_samples)
    return x
