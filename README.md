# 음 높이(피치) 찾기 비교: FFT 피크 · 자기상관 · YIN

고급알고리즘 개인프로젝트. 기타 튜너 앱처럼 짧은 소리 조각에서 **몇 Hz 음인지** 찾는
세 가지 방식을 같은 조건에서 돌려 **정답률, 오차, 실행 시간**을 비교한다.

- 보고서: [`report/REPORT.md`](report/REPORT.md) (제출본은 PDF)
- 입력 소리는 녹음이 아니라 코드로 합성한다. 정답 주파수를 알고 만들기 때문에 오차를 정확히 잴 수 있다.

## 폴더 구성

```
src/
  synth.py            음 합성 (기본음 + 배음, 음색 3종류, 잡음)
  pitch.py            세 방식 구현 (fft_peak, autocorr, yin)
tests/test_basic.py   기본 검사
scripts/
  run_experiments.py  실험 -> results/*.csv
  plot.py             그래프 -> figures/*.png, 요약 -> results/summary.txt
  make_examples.py    들어 볼 수 있는 예시 소리 -> examples/*.wav
  detect_wav.py       WAV 파일 하나의 음 높이 찾기 (직접 녹음한 소리로 해 보기)
results/  figures/  examples/  report/
```

## 실행 방법

Python 3.10 이상.

```bash
# 1. 라이브러리 설치 (numpy, matplotlib)
pip install -r requirements.txt

# 2. 기본 검사 (몇 초)
python tests/test_basic.py

# 3. 실험 (1분 이내)
python scripts/run_experiments.py

# 4. 그래프와 요약표
python scripts/plot.py

# 5. (선택) 예시 소리 만들고 들어 보기, 음 높이 찾기
python scripts/make_examples.py
python scripts/detect_wav.py examples/A3_220Hz_weak_fund.wav
```

정답률과 오차는 시드가 고정이라 누가 돌려도 같다. 실행 시간만 컴퓨터마다 다르다.

그래프의 한글이 네모(□)로 보이면 한글 글꼴이 없는 것이다.
Ubuntu/Codespaces에서는 `sudo apt-get install -y fonts-noto-cjk` 후 다시 `python scripts/plot.py`.

직접 녹음한 소리를 넣어 보려면 16비트 WAV로 저장한 뒤
`python scripts/detect_wav.py 파일이름.wav` (특정 시점부터 보려면 `--start 0.5`).

## 실험 조건

| 항목 | 값 |
|---|---|
| 샘플링 주파수 | 16000Hz |
| 음 높이 | E2(82Hz) ~ E6(1319Hz), 3반음 간격 17개. 매번 ±50센트 무작위로 어긋나게 |
| 음색 | 순음 / 현악기형(배음 세기 1/k) / 약한 기본음(기본음이 2배음보다 약함) |
| 잡음 | 없음, 20dB, 10dB, 0dB (백색 잡음) |
| 창(소리 조각) 길이 | 기본 2048샘플 = 128ms. 창 실험은 256 ~ 4096 |
| 반복 | 조건마다 6회 |
| 정답 기준 | 오차 50센트(반음의 절반) 이내 |
| 찾는 범위 | 60 ~ 1600Hz (세 방식 동일) |

라이브러리: 배열 계산은 numpy, FFT 방식의 FFT 계산은 `numpy.fft`. 자기상관과 YIN은 식을 직접 구현했다.
