"""results/*.csv 를 읽어 figures/ 에 그래프(PNG)를 그리고 요약표(results/summary.txt)를 만든다.

실행: python scripts/plot.py
"""
import csv
import os
import statistics
import sys
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from src.synth import SR, make_tone  # noqa: E402

FIG = os.path.join(ROOT, "figures")
os.makedirs(FIG, exist_ok=True)

for name in ["Noto Sans CJK KR", "NanumGothic", "Malgun Gothic", "AppleGothic"]:
    if any(f.name == name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

METHODS = ["FFT", "Autocorr", "YIN"]
M_KO = {"FFT": "FFT 피크", "Autocorr": "자기상관", "YIN": "YIN"}
COLOR = {"FFT": "#257de0", "Autocorr": "#f47230", "YIN": "#00b894"}
MARKER = {"FFT": "o", "Autocorr": "s", "YIN": "^"}
TIMBRES = ["pure", "string", "weak_fund"]
T_KO = {"pure": "순음", "string": "현악기형", "weak_fund": "약한 기본음"}
SNRS = ["inf", "20", "10", "0"]
S_KO = {"inf": "잡음 없음", "20": "20dB", "10": "10dB", "0": "0dB"}


def load(name):
    with open(os.path.join(ROOT, "results", name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def acc(rows):
    return 100 * sum(r["verdict"] == "correct" for r in rows) / len(rows) if rows else float("nan")


def style(ax):
    ax.grid(True, axis="y", color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)


main = load("main.csv")
out = []

# 0) 원리 설명 그림: 기본음이 약한 110Hz 음 하나를 세 방식이 어떻게 보는지
f0 = 110.0
x = make_tone(f0, "weak_fund", 2048, None, np.random.default_rng(3))
fig, axes = plt.subplots(1, 3, figsize=(13, 3.4))
t_ms = np.arange(2048) / SR * 1000
axes[0].plot(t_ms[:600], x[:600], color="#333333", linewidth=1)
axes[0].set_title("(가) 파형: 110Hz, 기본음이 약한 소리")
axes[0].set_xlabel("시간 (ms)")
period = 1000 / f0
for k in range(1, 4):
    axes[0].axvline(k * period, color="#00b894", linestyle="--", linewidth=1)
axes[0].text(period * 1.05, axes[0].get_ylim()[1] * 0.85, "주기 9.1ms", color="#00866c", fontsize=8)
spec = np.abs(np.fft.rfft(x * np.hanning(2048)))
freqs = np.fft.rfftfreq(2048, 1 / SR)
sel = freqs <= 1000
axes[1].plot(freqs[sel], spec[sel], color="#257de0", linewidth=1.2)
axes[1].annotate("기본음 110Hz\n(약함)", (110, spec[14]), (10, spec.max() * 0.62), fontsize=8,
                 arrowprops=dict(arrowstyle="->", color="#555555"))
axes[1].annotate("가장 큰 봉우리 220Hz\n→ FFT 피크가 고르는 값", (220, spec[28]), (330, spec.max() * 0.85),
                 fontsize=8, arrowprops=dict(arrowstyle="->", color="#555555"))
axes[1].set_title("(나) 스펙트럼")
axes[1].set_xlabel("주파수 (Hz)")
axes[1].set_yticks([])
# YIN 정규화 차이 함수
xx = x - x.mean()
tmax = int(SR / 60)
w = 2048 - tmax
d = np.array([0.0] + [np.sum((xx[:w] - xx[tau:tau + w]) ** 2) for tau in range(1, tmax + 1)])
cm = np.ones_like(d)
cm[1:] = d[1:] * np.arange(1, tmax + 1) / np.cumsum(d[1:])
lags_ms = np.arange(tmax + 1) / SR * 1000
axes[2].plot(lags_ms, cm, color="#00b894", linewidth=1.2)
axes[2].axhline(0.1, color="#888888", linestyle="--", linewidth=1)
axes[2].text(15, 0.15, "기준값 0.1", color="#666666", fontsize=8)
axes[2].annotate("처음으로 기준 아래 = 9.1ms\n→ 110Hz (정답)", (period, cm[int(SR / f0)]),
                 (2.2, 0.3), fontsize=8, arrowprops=dict(arrowstyle="->", color="#555555"))
axes[2].set_title("(다) YIN 정규화 차이 함수")
axes[2].set_xlabel("밀어 본 거리 τ (ms)")
for ax in axes:
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "0_how_it_works.png"))
plt.close(fig)

# 1) 음색 x 잡음별 정답률
fig, axes = plt.subplots(1, 3, figsize=(13, 3.6), sharey=True)
bw = 0.26
for ax, tb in zip(axes, TIMBRES):
    for i, m in enumerate(METHODS):
        vals = [acc([r for r in main if r["timbre"] == tb and r["snr"] == s and r["method"] == m])
                for s in SNRS]
        xs = [j + (i - 1) * bw for j in range(len(SNRS))]
        ax.bar(xs, vals, bw - 0.03, color=COLOR[m], label=M_KO[m])
        for xv, v in zip(xs, vals):
            ax.text(xv, v + 1.5, f"{v:.0f}", ha="center", fontsize=7)
    ax.set_xticks(range(len(SNRS)), [S_KO[s] for s in SNRS])
    ax.set_title(T_KO[tb])
    ax.set_ylim(0, 110)
    style(ax)
axes[0].set_ylabel("정답률 (%) — 오차 50센트 이내")
axes[0].legend(frameon=False, fontsize=8, loc="lower left")
fig.suptitle("음색과 잡음에 따른 정답률 (창 2048샘플 = 128ms)")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "1_accuracy.png"))
plt.close(fig)

# 2) 음 높이별 정답률 (잡음 20dB)
notes = sorted({int(r["midi"]) for r in main})
nfreq = [440 * 2 ** ((n - 69) / 12) for n in notes]
fig, axes = plt.subplots(1, 3, figsize=(13, 3.4), sharey=True)
for ax, tb in zip(axes, TIMBRES):
    for m in METHODS:
        vals = [acc([r for r in main if r["timbre"] == tb and r["snr"] == "20"
                     and r["method"] == m and int(r["midi"]) == n]) for n in notes]
        ax.plot(nfreq, vals, marker=MARKER[m], color=COLOR[m], linewidth=2, markersize=5, label=M_KO[m])
    ax.set_xscale("log")
    ax.set_xticks([82, 165, 330, 660, 1320], ["82\n(E2)", "165\n(E3)", "330\n(E4)", "660\n(E5)", "1320\n(E6)"])
    ax.minorticks_off()
    ax.set_title(T_KO[tb])
    ax.set_xlabel("정답 주파수 (Hz)")
    ax.set_ylim(-5, 105)
    style(ax)
axes[0].set_ylabel("정답률 (%)")
axes[0].legend(frameon=False, fontsize=8, loc="lower left")
fig.suptitle("음 높이별 정답률 (잡음 20dB)")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "2_accuracy_by_note.png"))
plt.close(fig)

# 3) 틀린 종류
kinds = ["correct", "octave_up", "octave_down", "other"]
k_ko = {"correct": "정답", "octave_up": "한 옥타브 위", "octave_down": "한 옥타브 아래", "other": "그 밖의 오류"}
k_col = {"correct": "#c9c9c9", "octave_up": "#257de0", "octave_down": "#f47230", "other": "#7a5fd1"}
fig, ax = plt.subplots(figsize=(7.5, 3.2))
left = np.zeros(3)
for k in kinds:
    vals = np.array([100 * sum(r["verdict"] == k for r in main if r["method"] == m)
                     / sum(r["method"] == m for r in main) for m in METHODS])
    ax.barh([M_KO[m] for m in METHODS], vals, left=left, color=k_col[k], label=k_ko[k],
            edgecolor="white", linewidth=1.5)
    for i, v in enumerate(vals):
        if v >= 4:
            ax.text(left[i] + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=8,
                    color="#222222" if k == "correct" else "white")
    left += vals
ax.invert_yaxis()
ax.set_xlim(0, 100)
ax.set_xlabel("비율 (%) — 음색 3 x 잡음 4 x 음 17 x 6회, 방식마다 1224번")
ax.legend(frameon=False, ncol=4, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.22))
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "3_error_types.png"))
plt.close(fig)

# 4) 창 길이
win = load("window.csv")
windows = sorted({int(r["window"]) for r in win})
fig, axes = plt.subplots(1, 2, figsize=(11, 3.5))
for m in METHODS:
    low = [acc([r for r in win if int(r["window"]) == w and r["method"] == m and int(r["midi"]) <= 52])
           for w in windows]
    axes[0].plot(windows, low, marker=MARKER[m], color=COLOR[m], linewidth=2, label=M_KO[m])
    prec = [statistics.median(abs(float(r["cents_err"])) for r in win if int(r["window"]) == w
                              and r["method"] == m and r["verdict"] == "correct") for w in windows]
    axes[1].plot(windows, prec, marker=MARKER[m], color=COLOR[m], linewidth=2, label=M_KO[m])
for ax in axes:
    ax.set_xscale("log", base=2)
    ax.set_xticks(windows, [f"{w}\n({w / SR * 1000:.0f}ms)" for w in windows])
    ax.minorticks_off()
    ax.set_xlabel("창 길이 (샘플)")
    style(ax)
axes[0].set_ylabel("정답률 (%)")
axes[0].set_title("낮은 음(82~165Hz)의 정답률")
axes[1].set_ylabel("오차 중앙값 (센트, 맞힌 것만)")
axes[1].set_title("맞혔을 때의 정밀도")
axes[0].legend(frameon=False, fontsize=8)
fig.suptitle("창(소리 조각) 길이의 영향 (현악기형, 잡음 20dB)")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "4_window.png"))
plt.close(fig)

# 5) YIN 기준값
th = load("threshold.csv")
ths = sorted({float(r["threshold"]) for r in th})
scol = {"inf": "#257de0", "10": "#f47230", "0": "#00b894"}
fig, ax = plt.subplots(figsize=(6.5, 3.4))
for s in ["inf", "10", "0"]:
    vals = [acc([r for r in th if float(r["threshold"]) == t and r["snr"] == s]) for t in ths]
    ax.plot(ths, vals, marker="o", color=scol[s], linewidth=2, label=S_KO[s])
ax.set_xticks(ths)
ax.set_xlabel("YIN 기준값 (threshold)")
ax.set_ylabel("정답률 (%)")
ax.set_title("YIN 기준값과 정답률 (음색 3종류 합계)")
ax.axvline(0.1, color="#aaaaaa", linestyle=":", linewidth=1)
ax.text(0.11, 5, "논문 기본값 0.1", fontsize=8, color="#666666")
ax.set_ylim(0, 105)
ax.legend(frameon=False, fontsize=8, title="잡음", title_fontsize=8)
style(ax)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "5_yin_threshold.png"))
plt.close(fig)

# 6) 실행 시간
tm = load("timing.csv")
tw = sorted({int(r["window"]) for r in tm})
fig, ax = plt.subplots(figsize=(6.5, 3.6))
for m in METHODS:
    vals = [float(r["median_us"]) for w in tw for r in tm if int(r["window"]) == w and r["method"] == m]
    ax.plot(tw, vals, marker=MARKER[m], color=COLOR[m], linewidth=2, label=M_KO[m])
ax.set_xscale("log", base=2)
ax.set_yscale("log")
ax.set_xticks(tw, [str(w) for w in tw])
ax.minorticks_off()
ax.set_xlabel("창 길이 (샘플)")
ax.set_ylabel("1회 실행 시간 (μs, 로그)")
ax.set_title("창 길이에 따른 실행 시간 (30회 중앙값)")
ax.legend(frameon=False, fontsize=8)
style(ax)
ax.grid(True, axis="x", color="#e5e5e5", linewidth=0.8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "6_timing.png"))
plt.close(fig)

# 요약표
out.append("[정답률 %] 음색 / 잡음 / FFT / 자기상관 / YIN")
for tb in TIMBRES:
    for s in SNRS:
        out.append(f"{tb} {s} " + " ".join(
            f"{acc([r for r in main if r['timbre'] == tb and r['snr'] == s and r['method'] == m]):.1f}"
            for m in METHODS))
out.append("[틀린 종류 개수]")
for m in METHODS:
    out.append(f"{m} {dict(Counter(r['verdict'] for r in main if r['method'] == m))}")
out.append("[맞힌 것의 오차 중앙값(센트), 잡음 없음]")
for tb in TIMBRES:
    out.append(f"{tb} " + " ".join(f"{m} {statistics.median(abs(float(r['cents_err'])) for r in main if r['timbre'] == tb and r['snr'] == 'inf' and r['method'] == m and r['verdict'] == 'correct'):.2f}" for m in METHODS))
out.append("[YIN 기준값별 정답률] 기준값 / 잡음없음 / 10dB / 0dB")
for t in ths:
    out.append(f"{t} " + " ".join(f"{acc([r for r in th if float(r['threshold']) == t and r['snr'] == s]):.1f}" for s in ["inf", "10", "0"]))
out.append("[시간 기울기 log-log, 1024~8192]")
for m in METHODS:
    pts = [(np.log(int(r["window"])), np.log(float(r["median_us"]))) for r in tm
           if r["method"] == m and int(r["window"]) >= 1024]
    xs, ys = zip(*pts)
    out.append(f"{m} {np.polyfit(xs, ys, 1)[0]:.2f}")
with open(os.path.join(ROOT, "results", "summary.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
print("\n".join(out))
print("그래프 저장 -> figures/")
