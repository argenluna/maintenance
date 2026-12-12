# -*- coding: utf-8 -*-
"""라이브 보컬 전처리 + 목표 f0 생성.

체인: 클릭 제거 → 디노이즈 → 저역 럼블 제거 → 원곡 타임라인 정렬 → 목표 f0(원곡 리드 근사)

사용 (Applio env — torchcrepe/noisereduce 포함):
  D:\\ApplioV3.2.9\\env\\python.exe live_prep.py <live.wav> <workdir> <ref_lane.wav> <instrumental.wav>

산출물(<workdir>):
  live_prep.wav     정렬·정돈된 라이브 (원곡 반주와 같은 타임라인)
  live_align.json   오프셋/QC 수치
  live_f0.txt       RVC f0_file 주입용 (t,f0) 10ms 격자, 최종 목표 f0(Hz)
  live_f0_cache.npz 진단 재사용용 f0/에너지 캐시
"""
import sys
import os
import json

sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import soundfile as sf
import librosa
import torch
import torchcrepe
import noisereduce as nr
from scipy.signal import butter, sosfiltfilt, medfilt

SR = 44100
HOP10 = 160          # 10ms @ 16k
DEV = "cuda" if torch.cuda.is_available() else "cpu"


def read_mono(p, sr=None):
    y, s = sf.read(p, dtype="float32", always_2d=True)
    y = y.mean(1)
    if sr is not None and s != sr:
        y = librosa.resample(y, orig_sr=s, target_sr=sr)
    return np.ascontiguousarray(y, dtype=np.float32), s


def declick(y, sr):
    """단발 클릭/팝만 제거 (10ms 중앙값 대비 급등 + 폭 5ms 이하)."""
    a = np.abs(y)
    med = medfilt(a, kernel_size=int(0.010 * sr) | 1)
    bad = a > np.maximum(med * 6.0, 0.15)
    n = int(bad.sum())
    if n == 0:
        return y, [], 0.0
    idx = np.where(bad)[0]
    pad = int(0.003 * sr)
    maxw = int(0.005 * sr)
    out = y.copy()
    groups, cur = [], [idx[0], idx[0]]
    for i in idx[1:]:
        if i - cur[1] <= pad:
            cur[1] = i
        else:
            groups.append(cur)
            cur = [i, i]
    groups.append(cur)
    done = []
    for a0, a1 in groups:
        if a1 - a0 > maxw:
            continue
        a0 = max(0, a0 - pad)
        a1 = min(len(y) - 1, a1 + pad)
        if a0 == 0 or a1 >= len(y) - 2:
            out[a0:a1 + 1] = 0.0
        else:
            out[a0:a1 + 1] = np.linspace(out[a0 - 1], out[a1 + 1], a1 - a0 + 1)
        done.append((round(a0 / sr, 3), round(float(a[max(0, a0 - pad):a1 + pad].max()), 3)))
    return out, done, float(a[bad].max())


def rms_env(y, hop):
    e = librosa.feature.rms(y=y, frame_length=2048, hop_length=hop)[0]
    return e / (np.percentile(e, 99) + 1e-9)


def find_offset(yl, yr, hop, max_sec=1.2):
    a = rms_env(yl, hop)
    b = rms_env(yr, hop)
    n = min(len(a), len(b))
    m = int(max_sec * SR / hop)
    best = (-9.0, 0)
    for o in range(-m, m + 1):
        if o >= 0:
            x = a[o:n]; z = b[:n - o]
        else:
            x = a[:n + o]; z = b[-o:n]
        act = (x > 0.03) | (z > 0.03)
        if act.sum() < 500:
            continue
        cc = float(np.corrcoef(x[act], z[act])[0, 1])
        if cc > best[0]:
            best = (cc, o)
    return best[1] * hop / float(SR), best[0]


def crepe_f0(y):
    y16 = librosa.resample(y, orig_sr=SR, target_sr=16000)
    a = torch.from_numpy(y16).float().unsqueeze(0).to(DEV)
    a = a / (a.abs().max() + 1e-9)
    f0, per = torchcrepe.predict(a, 16000, hop_length=HOP10, fmin=50, fmax=1100,
                                 model="full", batch_size=1024, device=DEV,
                                 return_periodicity=True, pad=True)
    f0 = f0[0].cpu().numpy()
    per = per[0].cpu().numpy()
    f0[per < 0.3] = 0.0
    return f0, per


def cents(f):
    return 1200.0 * np.log2(np.where(f > 0, f, 1.0) / 440.0)


def fold_dev(d):
    return (d + 600.0) % 1200.0 - 600.0


def smooth_nan(x, valid, win=15):
    """valid 구간만 중앙값 스무딩, 나머지는 선형보간."""
    v = np.where(valid, x, np.nan)
    out = np.full_like(v, np.nan)
    h = win // 2
    for i in range(len(v)):
        seg = v[max(0, i - h):min(len(v), i + h + 1)]
        if np.isfinite(seg).any():
            out[i] = np.nanmedian(seg)
    idx = np.arange(len(out))
    ok = np.isfinite(out)
    if ok.sum() == 0:
        return np.zeros_like(out)
    return np.interp(idx, idx[ok], out[ok])


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        print("사용: live_prep.py <live.wav> <workdir> <ref_lane.wav> <instrumental.wav>")
        return
    if len(sys.argv) < 5:
        print("사용: live_prep.py <live.wav> <workdir> <ref_lane.wav> <instrumental.wav>")
        sys.exit(2)
    live_p, work, ref_p, inst_p = sys.argv[1:5]
    os.makedirs(work, exist_ok=True)
    qc = {}

    y, _ = read_mono(live_p, SR)
    inst, _ = read_mono(inst_p, SR)
    ref, _ = read_mono(ref_p, SR)

    y, clicks, clickpeak = declick(y, SR)
    qc["clicks"] = {"count": len(clicks), "peak": clickpeak,
                    "list": clicks[:20]}

    y = nr.reduce_noise(y=y, sr=SR, stationary=True, prop_decrease=0.7,
                        n_fft=2048, win_length=2048, hop_length=512)
    sos = butter(2, 55, btype="highpass", fs=SR, output="sos")
    y = sosfiltfilt(sos, y).astype(np.float32)
    qc["level"] = {"peak": float(np.abs(y).max()),
                   "rms": float(np.sqrt((y ** 2).mean()))}

    off, cc = find_offset(y, ref, int(0.005 * SR))
    qc["align"] = {"offset_sec": off, "env_corr": cc,
                   "note": "정렬 후 라이브 t = 원곡 t (라이브에서 offset만큼 잘라냄)"}
    cut = int(round(off * SR))
    ya = y[cut:] if cut > 0 else np.pad(y, (0, -cut))
    n_target = max(len(inst), len(ref))
    if len(ya) < n_target:
        ya = np.pad(ya, (0, n_target - len(ya)))
    else:
        ya = ya[:n_target]
    sf.write(os.path.join(work, "live_prep.wav"), ya, SR, subtype="PCM_24")
    off2, cc2 = find_offset(ya, ref, int(0.005 * SR), 0.3)
    qc["align_after"] = {"residual_sec": off2, "env_corr": cc2}

    # 에너지 게이트 (무음 구간 crepe 환각 차단) — f0와 같은 10ms 격자
    e = librosa.feature.rms(y=ya, frame_length=2048, hop_length=441)[0]
    p95 = float(np.percentile(e, 95))
    thr = max(0.0025, p95 * 0.02)
    alive = e > thr

    fl, pl = crepe_f0(ya)
    fr, pr = crepe_f0(ref)
    n = min(len(fl), len(fr), len(alive))
    fl, fr, pl, pr, alive = fl[:n], fr[:n], pl[:n], pr[:n], alive[:n]
    qc["voiced"] = {"live": float((fl > 0).mean()), "ref": float((fr > 0).mean()),
                    "both_act": float(((fl > 0) & (fr > 0) & alive).mean())}

    both = (fl > 0) & (fr > 0) & alive
    d_raw = fold_dev((cents(fl) + 1200.0) - cents(fr))
    dv = d_raw[both]
    qc["pitch_before"] = {
        "n": int(both.sum()),
        "abs50": float((np.abs(dv) < 50).mean()) if dv.size else 0,
        "abs100": float((np.abs(dv) < 100).mean()) if dv.size else 0,
        "median": float(np.median(dv)) if dv.size else 0,
        "iqr": float(np.subtract(*np.percentile(dv, [75, 25]))) if dv.size else 0,
    }

    shift = -smooth_nan(d_raw, both, 15)
    shift = np.clip(shift, -250.0, 250.0)
    tf0 = np.where((fl > 0) & alive, fl * 2.0 * (2.0 ** (shift / 1200.0)), 0.0)
    tf0 = np.clip(tf0, 50.0, 1100.0)
    tf0[fl <= 0] = 0.0
    tf0[~alive] = 0.0

    tb = (tf0 > 0) & (fr > 0)
    d_t = fold_dev(cents(tf0) - cents(fr))
    dt = d_t[tb]
    qc["pitch_after"] = {
        "n": int(tb.sum()),
        "abs50": float((np.abs(dt) < 50).mean()) if dt.size else 0,
        "abs100": float((np.abs(dt) < 100).mean()) if dt.size else 0,
        "median": float(np.median(dt)) if dt.size else 0,
        "iqr": float(np.subtract(*np.percentile(dt, [75, 25]))) if dt.size else 0,
    }

    t = np.arange(len(tf0)) * 0.01
    with open(os.path.join(work, "live_f0.txt"), "w", encoding="utf-8") as f:
        for tt, v in zip(t, tf0):
            f.write("%.3f,%.3f\n" % (tt, v))

    np.savez(os.path.join(work, "live_f0_cache.npz"),
             fl=fl, fr=fr, pl=pl, pr=pr, alive=alive, e=e[:n], tf0=tf0, shift=shift)

    qc["shift"] = {"clip_pct": float((np.abs(shift) >= 149.9).mean() * 100),
                   "median": float(np.median(shift)),
                   "max": float(np.abs(shift).max())}
    qc["target_f0"] = {"median": float(np.median(tf0[tf0 > 0])) if (tf0 > 0).any() else 0,
                       "voiced_pct": float((tf0 > 0).mean() * 100)}
    qc["energy_gate"] = {"thr": thr, "p95": p95, "active_pct": float(alive.mean() * 100)}
    qc["dur"] = {"live": len(ya) / SR, "inst": len(inst) / SR}
    json.dump(qc, open(os.path.join(work, "live_align.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(json.dumps(qc, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
