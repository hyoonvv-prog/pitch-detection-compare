"""피치(기본 주파수) 찾기 세 방식.

모두 같은 입력(소리 조각 x, 샘플링 주파수 sr)을 받고 추정 주파수(Hz)를 돌려준다.
찾는 범위는 FMIN ~ FMAX 로 셋이 같다.

배열 계산에는 numpy 를 쓴다. FFT 방식의 FFT 계산 자체는 numpy.fft(라이브러리)이고,
자기상관과 YIN 은 식을 그대로 직접 구현했다.
"""
import numpy as np

FMIN = 60.0
FMAX = 1600.0


def _parabolic(y, i):
    """y[i-1], y[i], y[i+1] 세 점을 지나는 포물선의 꼭짓점 위치.
    격자(빈, 샘플) 사이의 값을 소수점까지 추정할 때 쓴다."""
    if i <= 0 or i >= len(y) - 1:
        return float(i)
    a, b, c = y[i - 1], y[i], y[i + 1]
    denom = a - 2 * b + c
    if denom == 0:
        return float(i)
    shift = 0.5 * (a - c) / denom
    if abs(shift) > 1:  # 꼭짓점이 아니라 비탈에 있을 때 (범위 끝) 는 보정하지 않는다
        return float(i)
    return i + shift


# ---------------------------------------------------------------------------
# 1) FFT 최대 피크
# ---------------------------------------------------------------------------
def fft_peak(x, sr):
    """주파수 스펙트럼에서 가장 큰 봉우리의 주파수를 고른다.
    가장 센 성분이 기본음이라고 가정하므로, 배음이 더 세면 틀린다."""
    n = len(x)
    spec = np.abs(np.fft.rfft(x * np.hanning(n)))  # 한 창(Hann window)으로 가장자리를 줄인다
    lo = int(np.ceil(FMIN * n / sr))
    hi = int(np.floor(FMAX * n / sr))
    k = lo + int(np.argmax(spec[lo:hi + 1]))
    # 크기의 로그에 포물선을 맞추면 Hann 창에서 더 정확하다
    k_hat = _parabolic(np.log(spec + 1e-12), k)
    return k_hat * sr / n


# ---------------------------------------------------------------------------
# 2) 자기상관 (autocorrelation)
# ---------------------------------------------------------------------------
def autocorr(x, sr, unbiased=False):
    """소리를 tau 칸 밀어서 원래 소리와 곱해 더한 값 r(tau) 를 구한다.
    주기 T 만큼 밀면 파형이 다시 겹쳐서 r 이 커지므로, r 이 가장 큰 tau 를 주기로 본다.

    unbiased=False (기본, 교과서 방식): 그냥 더한다. tau 가 클수록 겹치는 개수가 줄어
        r 이 조금씩 작아지므로, 2T, 3T 보다 T 가 자연스럽게 유리해진다.
    unbiased=True: 겹치는 개수 (n - tau) 로 나눠 평균을 낸다. (보고서 5장의 추가 실험)"""
    x = x - np.mean(x)
    n = len(x)
    tmin = int(sr / FMAX)
    tmax = min(int(sr / FMIN), n - 1)
    r = np.zeros(tmax + 2)
    for tau in range(tmin - 1, tmax + 2):
        r[tau] = np.dot(x[:n - tau], x[tau:])
        if unbiased:
            r[tau] /= (n - tau)
    # tau=0 근처의 큰 봉우리(자기 자신과 겹침)는 주기가 아니므로,
    # r 이 처음 0 아래로 내려간 뒤부터 최댓값을 찾는다 (교과서 방식의 표준 처리)
    start = tmin
    while start < tmax and r[start] > 0:
        start += 1
    if start >= tmax:  # 끝까지 0 아래로 안 내려가면 그냥 전체에서 찾는다
        start = tmin
    t = start + int(np.argmax(r[start:tmax + 1]))
    return sr / _parabolic(r, t)


# ---------------------------------------------------------------------------
# 3) YIN (de Cheveigné & Kawahara, 2002)
# ---------------------------------------------------------------------------
def yin(x, sr, threshold=0.1):
    """1단계 차이 함수 d(tau) = sum (x[j] - x[j+tau])^2  (주기만큼 밀면 0에 가까움)
    2단계 누적 평균으로 정규화 d'(tau) = d(tau) / (그때까지의 d 평균)  -> tau=0 근처의 함정 제거
    3단계 d' 가 threshold 아래로 처음 내려간 골짜기를 고름 -> 더 긴 주기(옥타브 아래)를 고르는 오류를 줄임
    4단계 포물선 보간으로 소수점 주기 추정"""
    x = x - np.mean(x)
    n = len(x)
    tmax = min(int(sr / FMIN), n // 2)
    tmin = int(sr / FMAX)
    w = n - tmax  # 비교하는 구간 길이를 모든 tau 에서 같게 한다
    d = np.zeros(tmax + 1)
    for tau in range(1, tmax + 1):
        diff = x[:w] - x[tau:tau + w]
        d[tau] = np.dot(diff, diff)
    cmnd = np.ones(tmax + 1)
    running = np.cumsum(d[1:])
    cmnd[1:] = d[1:] * np.arange(1, tmax + 1) / np.where(running == 0, 1, running)

    t = None
    tau = tmin
    while tau < tmax:
        if cmnd[tau] < threshold:
            while tau + 1 < tmax and cmnd[tau + 1] < cmnd[tau]:  # 골짜기 바닥까지 이동
                tau += 1
            t = tau
            break
        tau += 1
    if t is None:  # 기준 아래로 내려간 곳이 없으면 전체 최솟값
        t = tmin + int(np.argmin(cmnd[tmin:tmax + 1]))
    return sr / _parabolic(cmnd, t)


METHODS = {"FFT": fft_peak, "Autocorr": autocorr, "YIN": yin}
