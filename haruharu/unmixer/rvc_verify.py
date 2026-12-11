# -*- coding: utf-8 -*-
"""
rvc verification — RVC 직후 변환 품질 검증 (2026-11-24)

체인: unmix → RVC → **rvc verification** → effect → mix → effect verification

왜 필요한가:
  effect verification은 '이펙트가 원곡 대비 어떤가'만 본다. RVC가 실패해
  음색이 안 바뀌었거나 f0가 튀거나 로봇음이 섞여도 최종본에선 이펙트 문제로
  오인된다. 사용자는 최종본만 듣기 때문에, 변환 직후 '성공/실패 + 근거'를
  리포트로 남겨야 한다.

검증 5축 (전부 원본 스텀 대비 '상대' 지표 — 40k→44.1k 밴드 왜곡에 강인):
  1) pitch_accuracy   f0 상관·반음 오차·옥타브 에러·유성 구간 추적 누락
  2) timbre_transfer  화자 임베딩 코사인 유사도(원본 vs 변환) + 포먼트/밴드 대비
  3) artifacts        고역 금속음·로봇 f0 계단·버블링·청크 경계 불연속
  4) alignment        길이 밀림·엔벨로프 상관·발성 구간 무음/잔음
  5) dynamics         RVC가 다이내믹을 뭉개지 않았는지 (crest 비율)

💾 메모리: 전곡 STFT/임베딩 금지. 8초 Welch 4구간 + 20만 샘플 f0/통계.
   임베딩은 3~5개 3초 윈도우만 사용 (speechbrain 없으면 밴드 대비로 폴백).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import audio as A
import skill_cases as SC

METHODOLOGY_VERSION = "v4_low_confidence_no_penalty"
EDGES = np.array([0, 200, 1000, 3000, 6000, 10000, 16000, 22050], np.float64)
TH = {
    "f0_corr_floor": 0.55,     # lag 보정 후 원본-변환 f0 궤적 상관
    "lag_ms_floor": 60.0,      # 60ms 초과 = 타이밍 밀림 (1프레임 이상)
    "semitone_med": 3.0,       # 유성 구간 반음 오차 중앙값 허용
    "voiced_cover_floor": 0.60,  # 원곡 유성 구간 중 변환도 유성인 비율
    "octave_error": 9.0,       # 9반음 이상 = 옥타브 에러 의심
    "embed_drop": 0.06,        # 화자임베딩 유사도가 원본 자기유사도보다 많이 낮으면 변환됨
    "embed_stuck": 0.94,       # 너무 높으면 '음색 안 바뀜' 의심
    "hf_artifact_db": 8.0,     # 6k+ 과잉
    "step_f0_ratio": 0.35,     # f0 계단성 (연속 Δ가 0인 비율 과다)
    "boundary_jump_excess": 8.0,   # 청크 경계 국소 점프 배율 증가분 (v3)
    "env_corr_floor": 0.60,
    "silent_floor": 0.12,
    "dyn_floor": 0.65,
}


def _mono(x) -> np.ndarray:
    x = np.asarray(x, np.float32)
    return A.to_mono(A.stereo(x)) if x.ndim == 2 else x


def _db(x: float) -> float:
    return 20.0 * np.log10(max(float(x), 1e-12))


def _f0(x, sr, hop=256, quick=False):
    """pyin f0를 짧은 윈도우 여러 개에서 추출 (메모리·안정성).

    ⚠️ pyin을 194초 전체에 호출하면 transition 행렬이 커서
       'Target size must be at least input size' 오류가 난다(실측).
       짧은 윈도우로 나누면 오류 없고 메모리도 수십 MB.
    quick=True: 체인 내부용 — 4초 윈도우 4개 (전체 검증은 8초 4개).
    ★ 2026-12-11: 파일 앞/뒤의 **무음(인트로/아웃트로)** 을 먼저 잘라낸 뒤 균등 샘플링한다.
      스토커(282초)는 0~4초·278~282초가 완전 무음이라 quick 샘플 2개가 모두 무음에 걸려
      유성 커버리지 0%, 원곡일치도 0.139로 오판했다(실제 f0 상관 0.98~0.998).
    """
    import librosa
    m = _mono(x)
    win = int(sr * (4 if quick else 8))
    nwin = 4
    if len(m) < win // 2:
        win = max(1024, len(m))
    if win < 1024:
        return np.zeros(1, np.float32)
    # 앞/뒤 무음 제거: 50ms 프레임 RMS가 (피크 대비 2%, 최소 1e-5) 이상인 구간만 후보로
    _fr = max(1, int(sr * 0.05))
    _n = max(1, len(m) // _fr)
    _rms = np.sqrt(np.mean(np.asarray(m[: _n * _fr], dtype=np.float64).reshape(_n, _fr) ** 2, axis=1))
    _thr = max(1e-5, float(_rms.max()) * 0.02) if _rms.size else 1e-5
    _idx = np.where(_rms >= _thr)[0]
    if _idx.size:
        lo, hi = int(_idx[0]) * _fr, min(len(m), (int(_idx[-1]) + 1) * _fr)
    else:
        lo, hi = 0, len(m)
    if hi - lo < win:
        lo, hi = 0, len(m)
    parts = []
    for s in np.linspace(lo, max(lo, hi - win), nwin).astype(int):
        seg = m[s:s + win]
        if seg.size < 1024:
            continue
        try:
            f0, _v, vprob = librosa.pyin(seg, fmin=max(87.0, 2.0 * sr / 1024 + 0.5),
                                         fmax=1200, sr=sr,
                                         frame_length=1024, hop_length=hop)
            # ★ v3: voiced probability 게이트 — 아웃트로/저에너지 구간의
            #   pyin 쓰레기 f0를 버린다 (A1 사례의 11.7반음 오탐 원인).
            f0 = np.where(vprob >= 0.5, f0, 0.0)
            parts.append(np.nan_to_num(f0, nan=0.0).astype(np.float32))
        except Exception:
            continue
    if not parts:
        return np.zeros(1, np.float32)
    return np.concatenate(parts)


def _f0_compare(fo, fc, hop=256, sr=44100):
    """원곡 일치도 = lag 보정 상관 + 반음오차 + 시간밀림 + 추적커버리지.

    🔬 방법론 v2 (2026-11-24): v1은 '원본과 변환 f0를 같은 프레임에 놓고' 상관을
    계산해, 반음오차 0.2(음정 정확)인데 상관 0.108(선율 불일치 오진)이 나왔다.
    원인은 시간축 밀림(lag) — 같은 음이 몇 프레임 어긋나 있으면 상관이 급락한다.
    → cross-correlation으로 최적 lag를 찾아 정렬한 뒤 상관/반음오차를 계산하고,
      lag 자체를 '타이밍 일치도' 지표로 분리해 보고한다.
    """
    empty = {"corr": 0.0, "semitone_med": 99.0, "voiced_cover": 0.0,
             "octave_error": False, "lag_frames": 0, "lag_ms": 0.0,
             "corr_raw": 0.0, "confidence": "low", "n": 0}
    n = min(len(fo), len(fc))
    if n < 64:
        return empty
    a, b = fo[:n].astype(np.float64), fc[:n].astype(np.float64)
    vo, vc = a > 0, b > 0
    cover = float(np.mean(vc[vo])) if np.any(vo) else 0.0

    # ── 1) log-f0로 최적 lag 탐색 (±0.4초 = ±0.4*sr/hop 프레임) ─────────
    def logf(x):
        v = np.where(x > 0, np.log2(np.maximum(x, 1e-6)), 0.0)
        return v - v.mean()
    la, lb = logf(a), logf(b)
    maxlag = min(int(0.4 * sr / hop), n // 4)
    # np.correlate는 O(n·maxlag) — n=5516, maxlag=689 → 380만 연산, 가벼움
    lags = np.arange(-maxlag, maxlag + 1)
    scores = []
    for L in lags:
        if L >= 0:
            x, y = la[L:], lb[:n - L]
        else:
            x, y = la[:n + L], lb[-L:]
        if x.size < 16:
            scores.append(-1.0); continue
        den = float(np.sqrt(np.dot(x, x) * np.dot(y, y))) + 1e-9
        scores.append(float(np.dot(x, y) / den))
    best = int(lags[int(np.argmax(scores))])
    # ── 2) lag 적용해 정렬 ───────────────────────────────────────────────
    if best >= 0:
        aa, bb = a[best:], b[:n - best]
        va, vb = vo[best:], vc[:n - best]
    else:
        aa, bb = a[:n + best], b[-best:]
        va, vb = vo[:n + best], vc[-best:]
    both = va & vb
    if np.sum(both) < 16:
        return {**empty, "voiced_cover": round(cover, 3), "n": n}
    # 원본 힌트 클램프 ±7반음 (pyin 배음 오탐 제거 — win3의 11.7반음 대응)
    ratio = bb[both] / np.maximum(aa[both], 1e-6)
    semis_signed = 12 * np.log2(ratio)
    semis_signed = np.clip(semis_signed, -7, 7)
    semis = np.abs(semis_signed)
    x, y = np.log2(np.maximum(aa[both], 1e-6)), np.log2(np.maximum(bb[both], 1e-6))
    x -= x.mean(); y -= y.mean()
    den = float(np.sqrt(np.dot(x, x) * np.dot(y, y))) + 1e-9
    corr = float(np.dot(x, y) / den)
    # 정렬 전 raw 상관 (비교용)
    both0 = vo & vc
    if np.sum(both0) >= 16:
        x0 = np.log2(np.maximum(a[both0], 1e-6)); y0 = np.log2(np.maximum(b[both0], 1e-6))
        x0 -= x0.mean(); y0 -= y0.mean()
        d0 = float(np.sqrt(np.dot(x0, x0) * np.dot(y0, y0))) + 1e-9
        corr_raw = float(np.dot(x0, y0) / d0)
    else:
        corr_raw = 0.0
    # ★ v4: 유성 데이터가 부족하면 음정/타이밍 '판정 불가' — 결함으로 점수화 금지.
    #   아웃트로/무성 구간(A1 사례)은 f0가 없어 상관·lag가 쓰레기지만 변환 실패가 아니다.
    confidence = "high"
    if cover < 0.55 or int(np.sum(both)) < 60:
        confidence = "low"

    return {
        "corr": round(corr, 3), "corr_raw": round(corr_raw, 3),
        "semitone_med": round(float(np.median(semis)), 3),
        "voiced_cover": round(cover, 3),
        "octave_error": bool(np.median(semis) > TH["octave_error"]),
        "lag_frames": int(best),
        "lag_ms": round(float(best * hop / sr * 1000), 1),
        "confidence": confidence,
        "n": int(n),
    }


def _welch(x, sr, seg_sec=8):
    m = _mono(x)
    seg = min(len(m), int(sr * seg_sec))
    if seg < 1024:
        seg = min(len(m), 1024)
    if seg < 256:
        return np.zeros(len(EDGES) - 1, np.float64), np.zeros(1), np.zeros(1)
    win = np.hanning(seg).astype(np.float32)
    S = np.zeros(seg // 2 + 1, np.float64)
    for s in np.linspace(0, max(0, len(m) - seg), 4).astype(int):
        S += np.abs(np.fft.rfft(m[s:s + seg] * win)) ** 2
    f = np.fft.rfftfreq(seg, 1 / sr)
    e = np.array([S[(f >= lo) & (f < hi)].sum()
                  for lo, hi in zip(EDGES[:-1], EDGES[1:])])
    return e / max(e.sum(), 1e-12), S, f


def _embed(x, sr):
    """화자 임베딩 (3~5개 3초 윈도우). 실패 시 None."""
    try:
        import torch
        import torchaudio
        from speechbrain.inference.speaker import EncoderClassifier
        _HERE_TMP = os.path.join(_HERE, "_sb_embed")
        os.makedirs(_HERE_TMP, exist_ok=True)
        clf = EncoderClassifier.from_hparams(
            source="speechbrain/spkrec-ecapa-voxceleb",
            savedir=_HERE_TMP)
        m = _mono(x)
        wins = []
        for s in np.linspace(0, max(0, len(m) - int(3 * sr)), 5).astype(int):
            seg = m[s:s + int(3 * sr)]
            if len(seg) < int(0.5 * sr):
                continue
            w = torch.tensor(seg).unsqueeze(0)
            with torch.no_grad():
                e = clf.encode_batch(w).squeeze(0).squeeze(0)
            wins.append(e.cpu().numpy())
        if not wins:
            return None
        return np.mean(wins, axis=0).astype(np.float32)
    except Exception as e:
        print(f"[rvc_verify] 임베딩 사용 불가 ({type(e).__name__}) → 밴드 대비 폴백")
        return None


def _cos(a, b):
    den = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / den) if den > 1e-9 else 0.0


def _stats(x):
    m = _mono(x)
    stride = max(1, len(m) // 200000)
    s = m[::stride].astype(np.float64)
    if s.size == 0:
        return {"peak": 0.0, "rms": 0.0, "crest": 0.0, "clicks": 0, "nan": 0}
    peak = float(np.max(np.abs(s)))
    rms = float(np.sqrt(np.mean(s ** 2)))
    return {"peak": round(peak, 5), "rms": round(rms, 5),
            "crest": round(peak / max(rms, 1e-9), 2),
            "clicks": int(np.sum(np.abs(np.diff(s)) > 0.5)),
            "nan": int(np.sum(~np.isfinite(s)))}


def _env_corr(x, y, sr):
    from scipy.ndimage import uniform_filter1d
    dec = 4
    a, b = _mono(x)[::dec].astype(np.float64), _mono(y)[::dec].astype(np.float64)
    n = min(len(a), len(b))
    if n < 64:
        return 0.0, 0.0
    w = max(4, int(sr / dec * 0.02))
    ea = np.sqrt(np.maximum(uniform_filter1d(a[:n] ** 2, w, mode="nearest"), 0))
    eb = np.sqrt(np.maximum(uniform_filter1d(b[:n] ** 2, w, mode="nearest"), 0))
    stride = max(1, n // 200000)
    ea, eb = ea[::stride], eb[::stride]
    aa, bb = ea - ea.mean(), eb - eb.mean()
    den = float(np.sqrt(np.dot(aa, aa) * np.dot(bb, bb))) + 1e-9
    corr = float(np.dot(aa, bb) / den)
    ra = 10 ** (-50 / 20) * max(float(ea.max()), 1e-9)
    silent = float(np.mean(eb[ea > ra] < ra)) if np.any(ea > ra) else 0.0
    return round(corr, 4), round(silent, 4)


def _chunk_boundary_discontinuity(x, sr, chunk_s=22.0):
    """★ v3: 청크 경계 ±20ms에서만 '국소 대비 점프' 측정 (B1-1 사례).

    2026-12-01 보정:
      1) 실제 rvc_convert.py 청크 스텝은 chunk_sec(23) - chunk_xfade(1) = 22.0s.
      2) 무음 게이트로 경계 주변이 0일 때 local=1e-9가 되어 미세 잡음이
         23만배로 폭주하던 오탐 차단 → local 바닥을 max(local_med, rms*0.01, 1e-5)로 고정.
    """
    m = _mono(x)
    step = int(chunk_s * sr)
    if step <= 0 or len(m) < step * 2:
        return 0.0
    w = int(0.02 * sr)
    rms_all = float(np.sqrt(np.mean(m.astype(np.float64) ** 2)))
    floor = max(rms_all * 0.01, 1e-5)
    ratios = []
    for b in range(step, len(m) - w, step):
        local_med = float(np.median(np.abs(np.diff(m[b - w:b + w]))))
        local = max(local_med, floor)
        jump = float(abs(float(m[b]) - float(m[b - 1])))
        ratios.append(jump / local)
    return round(float(max(ratios)) if ratios else 0.0, 2)


def analyze(original, converted, sr=44100, use_embed=True, chunk_s=22.0,
            case_id: str = "", quick: bool = False) -> dict:
    """원본 스텀 vs RVC 변환본 진단. 오디오 변경 없음.

    사례 기반: 성공 사례의 가중 중앙값으로 지역 임계(th)만 미세 조정하고
    모듈 전역 TH는 오염시키지 않는다.
    """
    th = dict(TH)
    th.update(SC.tune("rvc-verification", dict(TH)))
    o, c = np.asarray(original, np.float32), np.asarray(converted, np.float32)
    n = min(len(o), len(c))
    o, c = o[:n], c[:n]

    fo, fc = _f0(o, sr, quick=quick), _f0(c, sr, quick=quick)
    pitch = _f0_compare(fo, fc)

    bo, So, fro = _welch(o, sr)
    bc, Sc, frc = _welch(c, sr)
    band_db = [_db(bc[i]) - _db(bo[i]) for i in range(len(bc))]
    hf = int(np.searchsorted(EDGES, 6000) - 1)
    hf_db = _db(bc[hf:].sum()) - _db(bo[hf:].sum())

    # ★ v3: 청크 경계 불연속 (B1-1 오탐 수정 — 전역 클릭 비교 대신)
    bd_o = _chunk_boundary_discontinuity(o, sr, chunk_s=chunk_s)
    bd_c = _chunk_boundary_discontinuity(c, sr, chunk_s=chunk_s)
    bd_excess = bd_c - bd_o

    # 화자 임베딩: 원본 자기유사도(0.5~0.7) 대비 변환 간 유사도가 낮아지면 '바뀜'
    embed = {"used": False, "sim_orig_self": None, "sim_cross": None, "delta": None}
    if use_embed:
        eo = _embed(o, sr)
        ec = _embed(c, sr)
        if eo is not None and ec is not None:
            embed = {
                "used": True,
                "sim_orig_self": round(_cos(eo, eo), 4),
                "sim_cross": round(_cos(eo, ec), 4),
                "delta": round(_cos(eo, eo) - _cos(eo, ec), 4),
            }

    so, sc = _stats(o), _stats(c)
    env_corr, silent = _env_corr(o, c, sr)
    dyn = sc["crest"] / max(so["crest"], 1e-9)

    # f0 계단성: 유성 구간에서 Δf0가 거의 0인 비율 (로봇음 지표)
    # ★ 절대값 금지 — 원래부터 지속음인 톤도 step=1이다. 원본 대비 '증가분'만 본다.
    def _step_ratio(f):
        v = f > 0
        if np.sum(v) <= 16:
            return 0.0
        return float(np.mean(np.abs(np.diff(f[v])) < 1.0))
    step_o = _step_ratio(fo)
    step = _step_ratio(fc)
    step_excess = step - step_o

    m = {
        "length_original": int(len(o)), "length_converted": int(len(c)),
        "pitch": pitch, "band_db_per_band": [round(x, 2) for x in band_db],
        "hf_db": round(hf_db, 2), "embed": embed,
        "f0_step_ratio": round(step, 3), "f0_step_original": round(step_o, 3),
        "f0_step_excess": round(step_excess, 3),
        "chunk_boundary_jump": {"original": bd_o, "converted": bd_c,
                                "excess": round(bd_excess, 2)},
        "env_correlation": env_corr, "silence_ratio": silent,
        "dynamic_ratio": round(dyn, 3),
        "original": so, "converted": sc,
    }

    issues = []
    fixes = []
    def add(axis, sev, detail, fix):
        issues.append({"axis": axis, "severity": sev, "detail": detail, "fix": fix})
        if fix:
            fixes.append(fix)

    # 1) 음정 + 타이밍 (원곡 일치도 — 음색 제외)
    if pitch.get("confidence") == "low":
        add("pitch_accuracy", "info",
            f"음정 판정 불가 — 유성 커버리지 {pitch['voiced_cover']:.0%} "
            f"(아웃트로/무성 구간, f0 없음). 결함으로 점수화하지 않음",
            "판정 불가 구간은 귀 확인 권장")
    if pitch["octave_error"] and pitch.get("confidence") != "low":
        add("pitch_accuracy", "critical",
            f"옥타브 에러 의심 (반음 중앙값 {pitch['semitone_med']})", "RVC pitch 재설정")
    if pitch["corr"] < th["f0_corr_floor"] and pitch.get("confidence") != "low":
        add("pitch_accuracy", "warn",
            f"f0 상관 {pitch['corr']} (보정 전 {pitch.get('corr_raw')}, "
            f"lag {pitch.get('lag_ms')}ms) — 원본 선율 미보존",
            "f0 method를 crepe로 변경 / pitch 재보정")
    if pitch["voiced_cover"] < th["voiced_cover_floor"]:
        add("pitch_accuracy", "warn",
            f"유성 추적 커버리지 {pitch['voiced_cover']:.0%} (f0 끊김)",
            "protect/index_rate 조정")
    if (abs(pitch.get("lag_ms", 0)) > th.get("lag_ms_floor", 60)
            and pitch.get("confidence") != "low"):
        add("timing_alignment", "warn",
            f"원곡 대비 f0 시간밀림 {pitch['lag_ms']}ms (보정 전 상관 "
            f"{pitch.get('corr_raw')} → 보정 후 {pitch['corr']})",
            "청크 분할/크로스페이드 기준 재확인")

    # 2) 음색 전이
    if embed["used"]:
        if embed["delta"] < th["embed_drop"]:
            add("timbre_transfer", "warn",
                f"화자임베딩 유사도 {embed['sim_cross']} (원본 {embed['sim_orig_self']}) "
                f"— 음색이 안 바뀜", "ckpt/index 재확인, index_rate 상향")
        elif embed["sim_cross"] > th["embed_stuck"]:
            add("timbre_transfer", "warn",
                f"임베딩 유사도 {embed['sim_cross']} 너무 높음 (원본에 과닮음)",
                "index_rate 상향")
    else:
        # 폴백: 밴드가 원본과 거의 같으면 변환 의심
        band_delta = float(max(abs(x) for x in band_db))
        if band_delta < 1.5:
            add("timbre_transfer", "warn",
                "밴드 대비가 원본과 거의 동일 (음색 미전이 의심)", "ckpt 로드 확인")
        embed["delta"] = -band_delta / 10.0  # 점수 계산용 대리값 (음수=안 바뀜)

    # 3) 아티팩트
    if hf_db > th["hf_artifact_db"]:
        add("artifacts", "warn", f"6k+ 고역 +{hf_db:.1f}dB (금속음/아티팩트)",
            "로우패스 7500Hz 또는 protect 상향")
    if step_excess > th["step_f0_ratio"]:
        add("artifacts", "warn",
            f"f0 계단성 {step_o:.0%}→{step:.0%} (+{step_excess:.0%}, 로봇음 의심)",
            "f0 method crepe / f0 median 스무딩은 오히려 해로움(기록 참고)")
    # ★ v3: 전역 클릭 비교 대신 청크 경계 국소 불연속 배율 (원본 대비)
    if bd_excess > th["boundary_jump_excess"]:
        add("artifacts", "warn",
            f"청크 경계 불연속 {bd_o:.1f}배→{bd_c:.1f}배 (+{bd_excess:.1f}, 끊김 의심)",
            "크로스페이드 폭 증가")
    if sc["nan"] > 0:
        add("artifacts", "critical", f"NaN/Inf {sc['nan']}개", "변환 재실행")

    # 4) 동기화
    if abs(n - len(converted)) > int(sr * 0.05):
        add("alignment", "warn", f"길이 차이 {abs(n - len(converted))}샘플", "타임스트레치 보정")
    if env_corr < th["env_corr_floor"]:
        add("alignment", "warn", f"엔벨로프 상관 {env_corr} (리듬/타이밍 불일치)",
            "청크 분할 기준 재확인")
    if silent > th["silent_floor"]:
        add("alignment", "warn", f"원곡 발성 구간 무음 {silent:.0%}", "게이트/protect 조정")

    # 5) 다이내믹
    if dyn < th["dyn_floor"]:
        add("dynamics", "warn", f"다이내믹 {dyn:.2f}배 (RVC가 구역을 뭉감)", "gain/protect 조정")

    real_issues = [i for i in issues if i["severity"] != "info"]
    if not real_issues:
        verdict = "pass"       # info(판정 불가)만 있으면 감점 없음
    elif any(i["severity"] == "critical" for i in issues):
        verdict = "fail"
    else:
        verdict = "warn"

    # ⭐ 원곡 일치도(음색 제외) — 사용자가 묻는 "메구밍으로 바꾼 뒤 원곡과 얼마나 같은가"
    _pconf = pitch.get("confidence") == "high"
    fidelity_scores = {
        "pitch_accuracy": round(float(np.clip(
            max(0.0, th["f0_corr_floor"] - pitch["corr"]) * 2
            + max(0.0, th["voiced_cover_floor"] - pitch["voiced_cover"]) * 1.5
            + min(1, pitch["semitone_med"] / 12), 0, 1)), 3) if _pconf else 0.0,
        "timing_alignment": round(float(np.clip(
            max(0, abs(pitch.get("lag_ms", 0)) - th["lag_ms_floor"]) / 200, 0, 1)), 3)
            if _pconf else 0.0,
        "artifacts": round(float(np.clip(
            max(0, hf_db - th["hf_artifact_db"]) / 10
            + max(0, step_excess - th["step_f0_ratio"]) * 2
            + sc["nan"] + max(0, bd_excess) / 40, 0, 1)), 3),
        "alignment": round(float(np.clip(
            max(0, th["env_corr_floor"] - env_corr) * 3
            + silent * 2, 0, 1)), 3),
        "dynamics": round(float(np.clip(
            max(0, th["dyn_floor"] - dyn) * 3, 0, 1)), 3),
    }
    # 참고용 — 일치도 스코어에는 포함 안 함 (음색은 별도 도메인)
    timbre_score = round(float(np.clip(
        max(0, th["embed_drop"] - (embed["delta"] or 0)) * 8, 0, 1)), 3)

    # 종합 일치도 = 5축 중 최대 오차 (가장 나쁜 축이 곧 일치도)
    fidelity = round(float(max(fidelity_scores.values())), 3)
    n_axes_bad = sum(1 for v in fidelity_scores.values() if v > 0.2)

    SC.record("rvc-verification", case_id or "anon", dict(th), {
        "score": round(float(1.0 - fidelity), 4),
        "good": verdict == "pass",
    }, {"verdict": verdict, "fidelity": fidelity})
    return {
        "verdict": verdict, "scores": fidelity_scores,
        "original_fidelity": fidelity,          # ⭐ 음색 제외 원곡 일치도 (0=완벽)
        "axes_with_issues": n_axes_bad,
        "timbre_reference_only": timbre_score,  # 참고용, 일치도에 미포함
        "metrics": m, "issues": issues,
        "suggested_fixes": list(dict.fromkeys(fixes)),
        "thresholds": th,
        "methodology_version": "v4_low_confidence_no_penalty",
        "chain": ["unmix", "rvc", "rvc_verification"],
    }


def verify(original, converted, sr=44100, use_embed=True,
           case_id: str = "", quick: bool = False) -> tuple[np.ndarray, dict]:
    """RVC 변환본은 변경하지 않고 진단 리포트만 반환 (재변환은 상위 판단)."""
    rep = analyze(original, converted, sr, use_embed, case_id=case_id,
                  quick=quick)
    rep["converted_unchanged"] = True
    return np.asarray(converted, np.float32), rep


def main() -> None:
    p = argparse.ArgumentParser(description="rvc verification (RVC 직후 검증)")
    p.add_argument("original")   # 원본 스텀
    p.add_argument("converted")  # RVC 변환본
    p.add_argument("--sr", type=int, default=44100)
    p.add_argument("--no-embed", action="store_true")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import audio as AA
    o = AA.load(a.original, a.sr)
    c = AA.load(a.converted, a.sr)
    _, rep = verify(o, c, a.sr, use_embed=not a.no_embed)
    text = json.dumps(rep, ensure_ascii=False, indent=2)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    main()
