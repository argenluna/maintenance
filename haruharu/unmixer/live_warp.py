# -*- coding: utf-8 -*-
"""라이브 녹음의 선형 템포 드리프트를 측정하고 원곡 타임라인으로 워프한다.

사용자는 녹음할 때마다 시작 오프셋뿐 아니라 템포가 조금씩 어긋날 수 있다.
20초 창별 RMS 엔벨로프 최적 lag를 측정해 lag(t) = a*t + b 선형 피팅한 뒤,
warped[ref_t] = live[(1+a)*ref_t + b] 로 3차 보간 워프한다 (속도비 ~0.3%면
피치 변화 ~5센트로 무시 가능하며, 이후 live_prep의 f0 보정이 흡수한다).

사용 (Applio env):
  D:\\ApplioV3.2.9\\env\\python.exe live_warp.py <live.wav> <ref_lane.wav> <out.wav>
  D:\\ApplioV3.2.9\\env\\python.exe live_warp.py <live.wav> <정렬본.wav> <out.wav> --piecewise

--piecewise: 선형 피팅 대신 20초 창(10초 간격) lag를 보간한다. 녹음마다
템포가 구간별로 달라질 수 있어(다섯째 4차: 간주 후 +0.22초 이동) 선형 잔차가
클 때 쓴다. 참조는 원곡 레인보다 이전 정렬 prep이 창 상관이 높아 더 정확하다.

산출물: 워프된 wav + <out>.warp.json (피팅 계수/잔차/창별 측정)

2026-12-12 다섯째 손가락 새 녹음 실측: a=0.003146, b=-1.0312s, 잔차 RMS 0.027s.
상수 오프셋만으로 정렬하면 꼬리에서 최대 ~0.9초 밀린다.
"""
import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import soundfile as sf
import librosa
from scipy.ndimage import map_coordinates, median_filter, uniform_filter1d

SR = 44100
HOP = 220  # 5ms


def read(p):
    y, s = sf.read(p, dtype="float32", always_2d=True)
    if s != SR:
        y = librosa.resample(y, orig_sr=s, target_sr=SR, axis=0)
    return np.ascontiguousarray(y, np.float32)


def env(y):
    m = y.mean(1) if y.ndim > 1 else y
    e = librosa.feature.rms(y=m, frame_length=2048, hop_length=HOP)[0]
    return e / (np.percentile(e, 99) + 1e-9)


def global_offset(en, er):
    """전역 오프셋 (±25s) — 국소 탐색 중심을 잡아 헛피크 방지."""
    n = min(len(en), len(er))
    m = int(25 * SR / HOP)
    best = (-9.0, 0.0)
    for o in range(-m, m + 1):
        if o >= 0:
            x, z = en[o:n], er[:n - o]
        else:
            x, z = en[:n + o], er[-o:n]
        act = (x > 0.03) | (z > 0.03)
        if act.sum() < 500:
            continue
        cc = float(np.corrcoef(x[act], z[act])[0, 1])
        if cc > best[0]:
            best = (cc, o * HOP / SR)
    return best[1], best[0]


def measure(en, er, center, step_s=20.0):
    """창별 최적 lag. center(전역 오프셋) ±1.2s만 탐색한다."""
    win = int(20 * SR / HOP)
    step = int(step_s * SR / HOP)
    pts = []
    for s0 in range(0, min(len(er), len(en)) - win, step):
        z = er[s0:s0 + win]
        best = (-9.0, 0.0)
        for dsec in np.arange(center - 1.2, center + 1.201, 0.005):
            d = int(round(dsec * SR / HOP))
            a0 = s0 + d
            if a0 < 0 or a0 + win > len(en):
                continue
            x = en[a0:a0 + win]
            act = (x > 0.03) | (z > 0.03)
            if act.sum() < 200:
                continue
            cc = float(np.corrcoef(x[act], z[act])[0, 1])
            if cc > best[0]:
                best = (cc, float(dsec))
        pts.append({"t_mid": round((s0 + win / 2) * HOP / SR, 1),
                    "lag": round(best[1], 3), "corr": round(best[0], 3)})
    return pts


def fit_warp(live_p, ref_p):
    en, er = env(read(live_p)), env(read(ref_p))
    g_off, g_corr = global_offset(en, er)
    pts = measure(en, er, g_off, step_s=20.0)
    good = [p for p in pts if p["corr"] > 0.35]
    if len(good) < 3:
        raise SystemExit("정렬 가능한 창이 부족합니다: %r" % pts)
    # 가중 선형 피팅 + 잔차 큰 점 1회 제거 후 재피팅
    for _ in range(2):
        t = np.array([p["t_mid"] for p in good])
        d = np.array([p["lag"] for p in good])
        w = np.array([p["corr"] for p in good])
        A = np.vstack([t, np.ones_like(t)]).T
        coef, *_ = np.linalg.lstsq(A * w[:, None], d * w, rcond=None)
        resid = d - (coef[0] * t + coef[1])
        keep = np.abs(resid) <= 0.15
        if keep.all() or len(good) <= 3:
            break
        good = [p for p, k in zip(good, keep) if k]
    resid = d - (coef[0] * t + coef[1])
    return float(coef[0]), float(coef[1]), pts, good, resid, g_off, g_corr


def piecewise_lag(live_p, ref_p):
    """창별 lag를 강인 스무딩 후 보간용 (t, lag) 배열 반환."""
    en, er = env(read(live_p)), env(read(ref_p))
    g_off, g_corr = global_offset(en, er)
    pts = measure(en, er, g_off, step_s=10.0)
    good = [p for p in pts if p["corr"] > 0.35]
    if len(good) < 3:
        raise SystemExit("정렬 가능한 창이 부족합니다: %r" % pts)
    lags = np.array([p["lag"] for p in good])
    keep = np.abs(lags - median_filter(lags, size=3, mode="nearest")) <= 0.3
    good = [p for p, k in zip(good, keep) if k]
    t_g = np.array([p["t_mid"] for p in good])
    lag_g = uniform_filter1d(
        median_filter(np.array([p["lag"] for p in good]), size=3, mode="nearest"),
        size=3, mode="nearest")
    return t_g, lag_g, pts, g_off, g_corr


def apply_lag(live, n_ref, lag):
    """warped[ref_t] = live[ref_t + lag(t)] 3차 보간."""
    t_axis = np.arange(n_ref) / SR
    pos = (t_axis + lag) * SR
    valid = (pos >= 0) & (pos <= len(live) - 1)
    warped = np.zeros((n_ref, live.shape[1]), np.float32)
    for ch in range(live.shape[1]):
        warped[valid, ch] = map_coordinates(live[:, ch], [pos[valid]],
                                            order=3, mode="nearest")
    return warped, valid, pos


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        print("사용: live_warp.py <live.wav> <ref_lane.wav> <out.wav> [--piecewise]")
        return
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 3:
        print("사용: live_warp.py <live.wav> <ref_lane.wav> <out.wav> [--piecewise]")
        sys.exit(2)
    piecewise = "--piecewise" in sys.argv
    live_p, ref_p, out_p = args[:3]
    live = read(live_p)
    n_ref = len(read(ref_p))
    if piecewise:
        t_g, lag_g, pts, g_off, g_corr = piecewise_lag(live_p, ref_p)
        lag = np.interp(np.arange(n_ref) / SR, t_g, lag_g)
        warped, valid, pos = apply_lag(live, n_ref, lag)
        print("piecewise lag 범위 %+.3f..%+.3fs 사용 창 %d개 (전역 %+.3fs corr %.3f)" %
              (lag.min(), lag.max(), len(t_g), g_off, g_corr))
        for p in pts:
            print("  t %5.1fs lag %+6.3fs corr %.3f" % (p["t_mid"], p["lag"], p["corr"]))
        meta = {"mode": "piecewise", "global_offset": g_off, "global_corr": g_corr,
                "points": [[float(t), float(l)] for t, l in zip(t_g, lag_g)],
                "windows": pts,
                "valid_ref_range": [float(pos[valid][0] / SR), float(pos[valid][-1] / SR)]}
    else:
        a, b, pts, good, resid, g_off, g_corr = fit_warp(live_p, ref_p)
        alpha = 1.0 + a
        print("lag(t) = %.6f*t %+.4fs  (속도비 %.5f) 사용 창 %d개 잔차 RMS %.3fs max %.3fs" %
              (a, b, alpha, len(good), float(np.sqrt((resid ** 2).mean())),
               float(np.abs(resid).max()) if len(resid) else 0.0))
        for p in pts:
            print("  t %5.0fs lag %+6.3fs corr %.3f" % (p["t_mid"], p["lag"], p["corr"]))
        lag = a * (np.arange(n_ref) / SR) + b
        warped, valid, pos = apply_lag(live, n_ref, lag)
        meta = {"mode": "linear", "global_offset": g_off, "global_corr": g_corr,
                "alpha": alpha, "a": a, "b_sec": b,
                "windows": pts, "used_windows": len(good),
                "resid_rms": float(np.sqrt((resid ** 2).mean())) if len(resid) else None,
                "valid_ref_range": [float(pos[valid][0] / SR), float(pos[valid][-1] / SR)]}
    sf.write(out_p, warped, SR, subtype="PCM_24")
    with open(out_p + ".warp.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("saved %s (%.1fs, 유효 %.1f%%) + .warp.json" %
          (out_p, n_ref / SR, 100 * valid.mean()))


if __name__ == "__main__":
    main()
