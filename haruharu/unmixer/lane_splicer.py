# -*- coding: utf-8 -*-
"""레인 스플라이서 v2 — '필요한 RVC 레인 수'를 실측으로 판정.

두 단계
  A) 분리 전(보컬 버스): 동시에 울리는 독립 음정 수(polyphony degree)를 재서
     목표 레인 수(1/2/4/6)와 split_tree max_sources(1/2/4/8)를 정한다.
  B) 분리 후(스템): 쌍별 음정/화자 관계로 병합 그룹을 만들고,
     같은 목소리(유니슨·옥타브·시간 비중첩)는 1레인으로 접는다.

원리(상대 판정, 절대 dB 아님)
  - 같은 음(유니슨)·옥타브 유령(배음)·시간상 안 겹치는 파트 = 합쳐도 되는 1보이스
  - 동시에 다른 음정으로 겹쳐 울리는 독립 파트 = 반드시 별도 레인
  - 배음 상쇄(harmonic cancellation)로 한 목소리의 배음을 지워 '독립 음정'만 센다.
  - 잡음 피크는 배음 지지(salience) 조건으로 제외한다.

사용:
  python lane_splicer.py --work <곡폴더>            # _sep/vocal_bus.wav 자동
  python lane_splicer.py --bus vocal_bus.wav
  python lane_splicer.py --stems a.wav b.wav ...    # 분리 후 그룹 검증만
  python lane_splicer.py --work <곡폴더> --json out.json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import numpy as np

SR = 22050
NFFT = 4096
HOP = 1024
FMIN, FMAX = 80.0, 800.0

# ── 보정값(2026-12-12, 보컬 버스 88곡 + 확정 6곡) ───────────────────────
# sus_ge_k = 0.5초 이상 유지되는 독립 음정이 k개 이상인 유성 프레임 비율
# k번째 성부가 '실재'하려면 가장 밀도 높은 45초 구간의 유성 시간 중
# 일정 비율 이상 유지돼야 한다. 레인 수는 1/2/4/6으로 양자화하지 않는다.
T_SUSTAIN = 0.35
# 분리 후 병합
UNI_CENT = 45.0
OCT_CENT = 55.0
SAME_VOICE_UNISON = 0.60
SAME_VOICE_OCTAVE = 0.60
TIME_SEP = 0.10     # 각 스템 자기 발성 대비 동시발성 10% 미만이면 시간 분리


# ------------------------------------------------------------------ load
def _load(p, sr=SR):
    import librosa
    import soundfile as sf
    y, s = sf.read(p, dtype="float32", always_2d=True)
    y = y.mean(1)
    if s != sr:
        y = librosa.resample(y, orig_sr=s, target_sr=sr)
    return np.asarray(y, dtype=np.float32)


def _find_bus(work):
    for rel in (os.path.join("_sep", "vocal_bus.wav"), "vocal_bus.wav"):
        p = os.path.join(work, rel)
        if os.path.exists(p):
            return p
    return None


def _densest(y, sec=45.0):
    n = int(sec * SR)
    if len(y) <= n:
        return y
    hop = int(5.0 * SR)
    best, ba = -1.0, 0
    for a in range(0, len(y) - n + 1, hop):
        r = float(np.sqrt(np.mean(y[a:a + n] ** 2)))
        if r > best:
            best, ba = r, a
    return y[ba:ba + n]


# --------------------------------------------------------- A. polyphony
def _near(freqs, mag, f):
    j = int(np.argmin(np.abs(freqs - f)))
    lo, hi = max(0, j - 2), min(len(mag), j + 3)
    return float(mag[lo:hi].max())


def _is_harm(f, v, tol=0.035, kmax=8):
    r = f / v
    k = round(r)
    return 1 <= k <= kmax and abs(r - k) / k < tol


def _salience(mag, freqs, f):
    base = _near(freqs, mag, f)
    if base <= 1e-9:
        return 0.0
    ok = 0
    for k in (2, 3, 4, 5):
        if k * f > freqs[-1]:
            break
        if _near(freqs, mag, k * f) >= base * 0.06:
            ok += 1
    return ok / 4.0


def _frame_voices(mag, freqs, max_voices=8, rel=0.12):
    from scipy.signal import find_peaks
    if mag.max() < 1e-9:
        return []
    floor = float(np.percentile(mag, 75))
    delta = max(floor * 1.5, float(mag.max()) * rel)
    idx, _ = find_peaks(mag, height=delta, distance=2)
    cands = [(float(mag[i]), float(freqs[i])) for i in idx if FMIN <= freqs[i] <= FMAX]
    if not cands:
        return []
    cands.sort(reverse=True)
    voices = []
    for m, f in cands:
        for div in (3, 2):                  # 옥타브/5도 유령 보정
            f2 = f / div
            if f2 < FMIN:
                continue
            if _near(freqs, mag, f2) >= m * 0.25:
                f = f2
                break
        if f < FMIN:
            continue
        if any(_is_harm(f, v) for v in voices):
            continue
        if _salience(mag, freqs, f) < 0.25:
            continue
        voices.append(f)
        if len(voices) >= max_voices:
            break
    return voices


def polyphony(y):
    """독립 동시 음정 수 궤적과 요약 통계."""
    import librosa
    import scipy.ndimage as ndi
    S = np.abs(librosa.stft(y, n_fft=NFFT, hop_length=HOP))
    freqs = librosa.fft_frequencies(sr=SR, n_fft=NFFT)
    rms = np.sqrt((S ** 2).mean(axis=0))
    gate = max(float(np.percentile(rms, 50)) * 0.3, 1e-6)
    deg = np.zeros(S.shape[1], dtype=np.int16)
    for t in range(S.shape[1]):
        if rms[t] < gate:
            continue
        deg[t] = len(_frame_voices(S[:, t], freqs))
    v = deg[deg > 0]
    out = {"voiced_frames": int(v.size), "total_frames": int(deg.size)}
    if not v.size:
        out.update({"deg_med": 0, **{"sus_ge_%d" % k: 0.0 for k in range(2, 9)}})
        return out
    med = ndi.median_filter(deg.astype(float), size=9)   # ~0.5초 유지
    mv = med[med > 0]
    out["deg_med"] = float(np.median(v))
    out["deg_p90"] = float(np.percentile(v, 90))
    out["sus_med"] = float(np.median(mv))
    out["sus_p90"] = float(np.percentile(mv, 90))
    for k in range(2, 9):
        out["sus_ge_%d" % k] = round(float((mv >= k).mean()), 3)
    return out


def decide(poly):
    """polyphony 통계 → (성부 수, split_tree max_sources, 근거).

    레인 수를 1/2/4/6으로 고정하지 않는다. 가장 밀도 높은 구간에서
    k번째 독립 음정이 T_SUSTAIN 이상 유지되면 k성부로 인정하고,
    k+1에서 처음 끊기는 지점을 실제 성부 수로 쓴다. (3·5성부도 그대로)
    """
    lanes = 1
    for k in range(2, 9):
        if float(poly.get("sus_ge_%d" % k, 0.0)) >= T_SUSTAIN:
            lanes = k
        else:
            break
    sources = 1 if lanes <= 1 else (1 << (lanes - 1).bit_length())
    if lanes <= 1:
        why = "sus_ge_2 %.2f < %.2f → 단일 보이스" % (
            poly.get("sus_ge_2", 0.0), T_SUSTAIN)
    else:
        why = "유지비율 " + ", ".join(
            "≥%d:%.2f" % (k, poly.get("sus_ge_%d" % k, 0.0))
            for k in range(2, min(lanes + 2, 8))
        ) + " (임계 %.2f)" % T_SUSTAIN
    return lanes, sources, why


# --------------------------------------------------- B. stem grouping
def _f0_track(y):
    import librosa
    f0, _, prob = librosa.pyin(y, fmin=80, fmax=1100, sr=SR,
                               frame_length=2048, hop_length=HOP)
    f0 = np.asarray(f0, dtype=np.float64)
    f0[prob < 0.55] = np.nan
    return f0


def analyse_stems(stems, a_sec=None, z_sec=None):
    ys = {k: _load(p) for k, p in stems}
    n = min(len(y) for y in ys.values())
    a = 0 if a_sec is None else int(a_sec * SR)
    z = n if z_sec is None else min(int(z_sec * SR), n)
    if z - a < SR:
        a, z = 0, n
    f0 = {k: _f0_track(y[a:z]) for k, y in ys.items()}
    rms = {k: float(np.sqrt(np.mean(y[a:z] ** 2))) for k, y in ys.items()}
    tot = sum(rms.values()) + 1e-12
    share = {k: rms[k] / tot for k in rms}

    # 실제 에너지 엔벨로프(50ms) 겹침 — pyin 유성 검출 누락에 속지 않는다.
    eh = max(1, int(0.05 * SR))
    env = {}
    for k, y in ys.items():
        seg = y[a:z]
        ne = max(1, len(seg) // eh)
        e = np.sqrt((seg[:ne * eh].reshape(ne, eh) ** 2).mean(axis=1))
        env[k] = e > (0.1 * float(e.max()) if e.size and e.max() > 0 else 0)
    L = min(len(v) for v in f0.values())
    for k in f0:
        f0[k] = f0[k][:L]
    keys = list(f0)
    voiced = {k: (~np.isnan(f0[k])) for k in keys}
    cov = {k: float(voiced[k].mean()) for k in keys}

    pairs = {}
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            ki, kj = keys[i], keys[j]
            m = voiced[ki] & voiced[kj]
            both = int(m.sum())
            co_i = both / max(1, int(voiced[ki].sum()))
            co_j = both / max(1, int(voiced[kj].sum()))
            if both >= 20:
                cents = 1200 * np.log2(f0[kj][m] / f0[ki][m])
                med = float(np.median(cents))
                iqr = float(np.subtract(*np.percentile(cents, [75, 25])))
                uni = float(np.mean(np.abs(cents) < UNI_CENT))
                octv = float(np.mean(np.abs(np.abs(cents) - 1200) < OCT_CENT))
            else:
                med = iqr = float("nan")
                uni = octv = 0.0
            ea, eb = env[ki], env[kj]
            L2 = min(len(ea), len(eb))
            inter = int((ea[:L2] & eb[:L2]).sum())
            union = int((ea[:L2] | eb[:L2]).sum())
            act_ov = inter / max(1, union)
            pairs[(ki, kj)] = {"co_i": round(co_i, 3), "co_j": round(co_j, 3),
                               "act_overlap": round(act_ov, 3),
                               "interval_cent": None if med != med else round(med, 1),
                               "interval_iqr": None if iqr != iqr else round(iqr, 1),
                               "unison_frac": round(uni, 3),
                               "octave_frac": round(octv, 3)}

    parent = {k: k for k in keys}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        parent[find(x)] = find(y)

    for (ki, kj), d in pairs.items():
        if d["act_overlap"] < TIME_SEP:
            union(ki, kj)                       # 실제로 시간상 거의 안 겹침
        elif d["unison_frac"] >= SAME_VOICE_UNISON:
            union(ki, kj)                       # 같은 음(유니슨) = 같은 목소리
        elif d["octave_frac"] >= SAME_VOICE_OCTAVE:
            union(ki, kj)                       # 옥타브 유령
    groups = {}
    for k in keys:
        groups.setdefault(find(k), []).append(k)
    return {
        "stems": keys,
        "share": {k: round(share[k], 3) for k in keys},
        "coverage": {k: round(cov[k], 3) for k in keys},
        "pairs": {"%s|%s" % k: v for k, v in pairs.items()},
        "groups": {" + ".join(v): round(sum(share[k] for k in v), 3)
                   for _, v in groups.items()},
        "stem_lane_count": len(groups),
    }


def sublane_gate(stems):
    """같은 부모에서 NMF로 쪼갠 하위레인(_s0/_s1...)이 실제 독립 음정인지 검사.

    하위레인이 모두 유니슨(중앙 음정차 ~0cent)이면 같은 목소리의 복사본이므로
    RVC에 각각 넣으면 화음 f0가 붕괴한다(다섯째 손가락 2026-12-11).
    독립이려면 중앙 음정차가 충분히 벌어져 있어야 한다.
    """
    import re
    fam = {}
    for k, p in stems:
        base = re.sub(r"_s\d+$", "", k)
        if base != k:
            fam.setdefault(base, []).append((k, p))
    out = {}
    for base, ch in fam.items():
        if len(ch) < 2:
            continue
        g = analyse_stems(ch)
        mxs = max(float(v["unison_frac"]) for v in g["pairs"].values())
        ivs = [abs(float(v["interval_cent"])) for v in g["pairs"].values()
               if v["interval_cent"] is not None]
        min_iv = min(ivs) if ivs else 0.0
        ok = (mxs < 0.5) and (min_iv >= 100.0)
        out[base] = {"sublanes": [k for k, _ in ch],
                     "unison_max": round(mxs, 3),
                     "min_abs_interval_cent": round(min_iv, 1),
                     "independent": bool(ok)}
    return out


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work")
    ap.add_argument("--bus")
    ap.add_argument("--stems", nargs="*")
    ap.add_argument("--a", type=float, default=None)
    ap.add_argument("--z", type=float, default=None)
    ap.add_argument("--full", action="store_true", help="45초 샘플 대신 전체")
    ap.add_argument("--parents", action="store_true",
                    help="NMF 하위레인 대신 부모 voice_<n>.wav 로 그룹 검사")
    ap.add_argument("--json")
    a = ap.parse_args()

    report = {"sr": SR, "thresholds": {"sustain": T_SUSTAIN}}
    bus = a.bus or (_find_bus(a.work) if a.work else None)
    if bus:
        y = _load(bus)
        if not a.full and a.a is None and a.z is None:
            y = _densest(y)
        elif a.a is not None or a.z is not None:
            s0 = 0 if a.a is None else int(a.a * SR)
            s1 = len(y) if a.z is None else int(a.z * SR)
            y = y[s0:s1]
        poly = polyphony(y)
        lanes, sources, why = decide(poly)
        report.update({"bus": os.path.abspath(bus), "polyphony": poly,
                       "recommended_lanes": lanes, "max_sources": sources,
                       "reason": why})
        print("== 레인 스플라이서 v2 ==")
        print("버스:", os.path.abspath(bus))
        print("동시 독립음정: med=%.2f p90=%.2f  유지비율 ≥2:%.2f ≥3:%.2f ≥4:%.2f ≥5:%.2f ≥6:%.2f" % (
            poly.get("deg_med", 0), poly.get("deg_p90", 0),
            poly.get("sus_ge_2", 0), poly.get("sus_ge_3", 0),
            poly.get("sus_ge_4", 0), poly.get("sus_ge_5", 0),
            poly.get("sus_ge_6", 0)))
        print("→ 권장 레인 수: %d  (split_tree max_sources=%d)" % (lanes, sources))
        print("   근거:", why)

    stems = []
    if a.stems:
        stems = [(os.path.splitext(os.path.basename(p))[0], p) for p in a.stems]
    elif a.work:
        if a.parents:
            for p in sorted(glob.glob(os.path.join(a.work, "voice_*.wav"))):
                b = os.path.basename(p)
                if "_s0" in b or "_s1" in b or "_s2" in b or "rvc_ready" in b:
                    continue
                stems.append((os.path.splitext(b)[0], p))
        else:
            mf = os.path.join(a.work, "BUS_manifest.json")
            if os.path.exists(mf):
                m = json.load(open(mf, encoding="utf-8"))
                for l in m.get("lanes", []):
                    if l.get("convert"):
                        p = os.path.join(a.work, l["wav"])
                        if os.path.exists(p):
                            stems.append((l["key"], p))
    if stems:
        g = analyse_stems(stems, a.a, a.z)
        report["stems"] = g
        print("== 분리 후 그룹 ==")
        for k in g["stems"]:
            print("  %-12s share=%.3f voiced=%.3f" % (k, g["share"][k], g["coverage"][k]))
        for name, s in g["groups"].items():
            print("  [%s] share=%.3f" % (name, s))
        print("→ 스템 기준 레인 수:", g["stem_lane_count"])

        if bus and report.get("recommended_lanes"):
            target = int(report["recommended_lanes"])
            got = int(g["stem_lane_count"])
            if got < target:
                verdict = "separation_incomplete"
            elif got > target:
                verdict = "over_split"
            else:
                verdict = "match"
            report["verdict"] = verdict
            print("→ 판정: %s (버스 %d성부 / 스템 %d그룹)" % (verdict, target, got))
            if verdict == "separation_incomplete":
                print("   ⚠ 버스에는 %d성부가 있는데 분리 결과가 %d그룹(복사본)뿐."
                      " 하위레인을 각각 RVC에 넣지 말 것." % (target, got))
            elif verdict == "over_split":
                print("   ⚠ 버스보다 스템 그룹이 많음 → 과분해. 같은 목소리 병합 필요.")

        gate = sublane_gate(stems)
        if gate:
            report["sublane_gate"] = gate
            print("== 하위레인 독립성 (NMF _s0/_s1) ==")
            for base, v in gate.items():
                print("  %-12s 독립=%-5s unison_max=%.2f min|interval|=%.0fcent" % (
                    base, v["independent"], v["unison_max"],
                    v["min_abs_interval_cent"]))
            bad = [b for b, v in gate.items() if not v["independent"]]
            if bad:
                print("  ⚠ 복사본 하위레인:", ", ".join(bad),
                      "→ 부모 통짜 1레인으로 변환 권장")

    if a.json:
        json.dump(report, open(a.json, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        print("saved", a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
