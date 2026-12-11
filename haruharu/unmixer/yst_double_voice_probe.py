# -*- coding: utf-8 -*-
"""이중 목소리(원음+배음 분리) 판별 — 두 파일을 같은 프레임에서 비교한다.

가설: 같은 목소리를 여러 레인으로 나눠 각각 RVC 변환·합성하면
 (a) 같은 f0의 복사본이 서로 다른 EQ/위상으로 겹쳐 **콤 필터**(주기적 딥)가 생기고,
 (b) 배음 진폭이 매끄러운 포먼트 포락을 벗어나 번갈아 튄다.

측정(유성 0.5초 프레임, 최대 12배음)
  zigzag : 인접 배음 진폭의 3점 평활 대비 거칠기(dB)          낮을수록 단일 음성
  split  : 배음 피크가 ±4% 안에서 3dB 이내로 갈라진 비율      낮을수록 단일 음성
  ripple : 로그스펙트럼 켑스트럼에서 2~40ms 대역 피크 대비    높으면 콤 필터(복사본 겹침)
  hf     : 4kHz 이상 에너지 비율(%)                           비정상적으로 높으면 '얇은' 이중음

사용: python yst_double_voice_probe.py <a> <b>
"""
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import audio as A  # noqa: E402

SR = 44100


def frame_metrics(y, sr):
    win = int(0.5 * sr)
    hop = int(2.5 * sr)
    zz, sp, rip, hf, used = [], [], [], [], 0
    for i0 in range(int(5 * sr), max(int(5 * sr) + 1, len(y) - win), hop):
        seg = y[i0:i0 + win]
        if float(np.sqrt(np.mean(seg ** 2))) < 0.01:  # -40dB 미만 제외
            continue
        s = seg - seg.mean()
        # 자기상관 lag0.. 을 FFT로 계산 (np.correlate full은 프레임당 O(n^2)라
        # 전곡 감사에서 수십 배 느리다). 결과는 np.correlate(s,s)[win-1:]와 동일.
        _N = len(s)
        _S = np.fft.rfft(s, 2 * _N)
        ac = np.fft.irfft(_S * np.conj(_S))[:_N]
        lo, hi = int(sr / 900), int(sr / 80)
        f0 = sr / (np.argmax(ac[lo:hi]) + lo)
        if not (80 <= f0 <= 900):
            continue
        spec = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
        f = np.fft.rfftfreq(len(s), 1 / sr)
        amps, split_flags = [], []
        for k in range(1, 13):
            m = (f >= k * f0 * 0.985) & (f <= k * f0 * 1.015)
            if not m.any() or spec[m].max() <= 0:
                break
            amps.append(10 * np.log10(spec[m].max() + 1e-18))
            wide = (f >= k * f0 * 0.96) & (f <= k * f0 * 1.04)
            pk = spec[wide].max() + 1e-18
            split_flags.append(int(np.sum(spec[wide] >= pk * 0.5) > 3))
        if len(amps) < 8:
            continue
        a = np.array(amps)
        env = np.convolve(a, np.ones(3) / 3.0, mode="same")
        zz.append(float(np.sqrt(np.mean((a - env) ** 2))))
        sp.append(float(np.mean(split_flags)))
        # 콤 필터: 로그스펙트럼 켑스트럼의 2~40ms 피크
        logm = np.log(spec + 1e-18)
        ceps = np.abs(np.fft.rfft(logm - logm.mean()))
        q = np.arange(len(ceps)) / float(sr)  # 퀘프런시(초) = index / sr
        band = (q >= 0.002) & (q <= 0.040)
        rip.append(float(ceps[band].max() / (np.median(ceps[band]) + 1e-18)))
        tot = spec.sum() + 1e-18
        hf.append(float(spec[f >= 4000].sum() / tot * 100))
        used += 1
    if not used:
        return None
    return {"frames": used, "zigzag": float(np.mean(zz)), "split": float(np.mean(sp)),
            "ripple": float(np.mean(rip)), "hf": float(np.mean(hf))}


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    rows = []
    for p in sys.argv[1:]:
        y = A.to_mono(np.asarray(A.load(p, SR), dtype=np.float32)).astype(np.float64)
        rows.append((p, frame_metrics(y, SR)))
    print("%-44s %6s %8s %7s %8s %6s" % ("file", "frames", "zigzag", "split", "ripple", "hf%"))
    for p, m in rows:
        if not m:
            print("%-44s  (유성 구간 없음)" % p[-44:])
            continue
        print("%-44s %6d %8.2f %7.2f %8.2f %6.2f"
              % (p[-44:], m["frames"], m["zigzag"], m["split"], m["ripple"], m["hf"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
