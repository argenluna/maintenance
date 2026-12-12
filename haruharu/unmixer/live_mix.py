# -*- coding: utf-8 -*-
"""라이브 보컬 변환본 + 원곡 반주 믹스.

  D:\\ApplioV3.2.9\\env\\python.exe live_mix.py <conv.wav> <workdir> [--wet -15]

체인: 톤매칭(원곡 보컬버스) → 합성 리버브 → 레벨 정합(원곡 보컬/반주 비) → 리미터.
산출물: <workdir>/live_mix.wav, live_mix.json (진단 수치)
"""
import sys, os, json, argparse

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"I:\code\haruharu")
import numpy as np
from mixing_toolkit import audio as A, diagnose as D

BASE = r"I:\code\haruharu\bam\fifth_finger"
SR = 44100


def active_rms(y, p=95, frac=0.05):
    e = np.sqrt(A.uniform_filter1d(np.asarray(y, np.float64) ** 2, size=441, mode="nearest"))
    thr = max(0.0025, np.percentile(e, p) * frac)
    m = e > thr
    return float(np.sqrt((np.asarray(y, np.float64)[m] ** 2).mean())), m


def debreath(voc, cache_path, depth_db, min_run_s=0.12, ramp_ms=40):
    """긴 무성음 run(숨소리)만 감쇠. 유성/자음 경계는 ramp로 보존한다."""
    z = np.load(cache_path)
    voc = np.asarray(voc, dtype=np.float32)
    shape = voc.shape
    voc = voc.reshape(-1)
    fl, alive = z["fl"], z["alive"]
    n = min(len(fl), len(voc) // 441)
    unv = (fl[:n] == 0) & alive[:n]
    g = np.ones(n, np.float32)
    tgt = 10 ** (depth_db / 20.0)
    min_len = int(min_run_s / 0.01)
    ramp = int(ramp_ms / 10)
    idx = np.where(unv)[0]
    runs = []
    if len(idx):
        s = p = idx[0]
        for i in idx[1:]:
            if i - p > 1:
                runs.append((s, p)); s = i
            p = i
        runs.append((s, p))
    k = 0
    for a, b in runs:
        L = b - a + 1
        if L < min_len:
            continue
        r = min(ramp, L // 3)
        if r > 0:
            g[a:a + r] = np.linspace(1.0, tgt, r, endpoint=False)
            g[b - r + 1:b + 1] = np.linspace(tgt, 1.0, r, endpoint=False)
        g[a + r:b - r + 1] = tgt
        k += 1
    gs = np.interp(np.arange(len(voc)) / float(SR), np.arange(n) * 0.01, g).astype(np.float32)
    return (voc * gs).reshape(shape), {"runs": k, "depth_db": depth_db,
                                          "min_run_s": min_run_s, "ramp_ms": ramp_ms}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("conv")
    ap.add_argument("work")
    ap.add_argument("--wet", type=float, default=-15.0)
    ap.add_argument("--t60", type=float, default=1.5)
    ap.add_argument("--tone", type=float, default=0.5)
    ap.add_argument("--debreath", type=float, default=0.0,
                    help="긴 무성음(숨소리) 감쇠 dB, 0=끔")
    a = ap.parse_args()

    conv = A.load(a.conv, mono=True)
    vbus = A.load(os.path.join(BASE, "_sep", "vocal_bus.wav"), mono=True)
    inst = A.load(os.path.join(BASE, "_sep", "instrumental.wav"), mono=False)
    n = min(len(conv), len(vbus), len(inst))
    conv, vbus, inst = conv[:n], vbus[:n], (inst[:n] if inst.ndim > 1 else inst[:n])

    # 0) 숨소리(긴 무성음) 감쇠
    br = None
    if a.debreath != 0.0:
        cache = os.path.join(a.work, "live_f0_cache.npz")
        conv, br = debreath(conv, cache, a.debreath)
        print("debreath:", br)

    # 1) 톤 매칭 (HF 과증폭 방지 cap)
    voc, gains = A.match_tone(conv, vbus, strength=a.tone, hfcap=(5, 3.0))
    voc = voc[:n]

    # 2) 공간감: 원곡 버스의 잔향 양 추정 없이 보수적 합성 리버브
    wet = A.synthesize_reverb(voc, t60=a.t60, wet_db=a.wet)
    voc_st = A.stereo(voc) if voc.ndim == 1 else voc
    voc_st = voc_st + wet[:n]

    # 3) 레벨: 원곡 보컬버스(활성) / 반주 RMS 비
    rv, mvb = active_rms(vbus)
    ri, _ = active_rms(inst)
    ratio = rv / max(ri, 1e-9)
    rlive, ml = active_rms(voc_st)
    g = ratio * ri / max(rlive, 1e-9)
    g = min(8.0, max(0.1, g))
    voc_st = voc_st * g

    # 4) 반주 + 보컬, 원곡 재구성 RMS에 맞춤
    inst2 = inst if inst.ndim > 1 else A.stereo(inst)
    orig = (A.stereo(vbus) if vbus.ndim == 1 else vbus) + inst2
    orig = orig[:n]
    mix = inst2 + voc_st
    peak0 = float(np.abs(mix).max())
    tgt = A.rms(orig)
    mix = mix * (tgt / max(A.rms(mix), 1e-9))
    if float(np.abs(mix).max()) > 0.99:
        mix = A.soft_limit(mix, knee=0.95)
    else:
        mix = A.soft_limit(mix, knee=0.98)

    # 5) 진단: 원곡 재구성(vocal_bus+inst) 대비
    dg = D.diagnose_mix(orig, mix[:n])
    q = {
        "tone_gains_db": [round(x, 2) for x in gains],
        "debreath": br,
        "reverb": {"t60": a.t60, "wet_db": a.wet},
        "level": {"vbus_rms": rv, "inst_rms": ri, "ratio": ratio,
                  "live_rms": rlive, "gain": g,
                  "live_over_inst": float(rlive * g / max(ri, 1e-9))},
        "peak_before_limit": peak0,
        "peak": float(np.abs(mix).max()),
        "rms": float(np.sqrt((mix ** 2).mean())),
        "diag": dg,
    }
    os.makedirs(a.work, exist_ok=True)
    A.save(os.path.join(a.work, "live_mix.wav"), mix, SR, subtype="PCM_24")
    json.dump(q, open(os.path.join(a.work, "live_mix.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2, default=float)
    print(json.dumps(q, ensure_ascii=False, indent=2, default=float))


if __name__ == "__main__":
    main()
