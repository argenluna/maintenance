# -*- coding: utf-8 -*-
"""납품/대기 완성본 8항목 통합 규격·품질 검증기 (v2).

검증 항목(전부 통과해야 PASS, 하나라도 NG면 exit code 1):
  1. pan_wobble    : 납품 mp3 직접 측정 (원곡 대비 ≤ 1.10)
  2. final_check   : fx_verify 5축 직접 측정 (verdict=pass AND 전 축 ≤ 0.05, 사례DB 오염 금지)
  3. lyric_drop    : 0.1s RMS 드롭 스캔 (전역 레벨 정렬 후 연속 < 0.3s AND < 1%)
  4. structure_sync: 길이 차 < 2.0s AND 크로마 코사인 유사도(mean ≥ 0.80, p05 ≥ 0.55)
                     — 발췌/잘림(스토커 55.6s 누락) 및 다른 곡 오매칭 100% 차단
  5. supp_gate     : 작업폴더 supp_safety_gate.json (accept 개선 또는 유해본 rollback)
  6. lufs_tp       : −9±1 LUFS / TP ≤ −0.5 dBFS (단, _verification_registry.json의 승인된
                     곡별 음량 예외는 해당 target_i±tol / max_tp로 정식 판정)
  7. id3           : TIT2 == 곡명 AND APIC(커버) AND USLT::kor 태그 존재
  8. lyrics_sanity : USLT::kor 본문 ≥ 20자, 한국어 곡이면 한글 ≥ 15자, _lyrics 캐시 언어 정합
                     — 동명 다른 곡 영어 가사 오매칭 100% 차단

사용:
  python rr_verify.py [검증할 곡명 ...] [--work 작업폴더] [--dest 완성본폴더] [--original 원곡]
  생략하면 summary 전체 검증. `--work` 없이도 verification_registry가 원곡·작업폴더를 자동 탐색.
"""
from __future__ import annotations

import json
import math
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import delivery_config as D  # noqa: E402
import verification_registry as VR  # noqa: E402

SUMMARY = os.path.join(HERE, "_today_rr_summary.json")
COMPLETE = D.NEW_COMPLETE
AXES = ("over_application", "corruption", "tone_death",
        "vocal_buried", "under_application")


def find_mp3(name: str, dest: str | None = None) -> str:
    """신규 저장소 → 기존 저장소 순으로 완성본을 찾는다."""
    return D.find(name, dest)


def _j(path: str) -> dict:
    return VR.jload(path, {}) or {}


def _resolve_paths(name: str, work: str = "", dest: str | None = None,
                   original: str = "", final_path: str = "") -> tuple[str, str, str]:
    mp3 = final_path if (final_path and os.path.exists(final_path)) else find_mp3(name, dest)
    ctx = VR.resolve_song_context(name, final_path=mp3, original=original, work=work)
    src = original if (original and os.path.exists(original)) else ctx.get("original", "")
    w = work
    if w and not os.path.isabs(w):
        w = os.path.join(HERE, w)
    if not (w and os.path.isdir(w)):
        w = ctx.get("work", "")
    # 명시적 work의 BUS_manifest.input이 유효하고 generic이 아니면 우선
    if work and w and os.path.isdir(w) and not original:
        bi = str(_j(os.path.join(w, "BUS_manifest.json")).get("input") or "")
        if bi and os.path.exists(bi) and os.path.basename(bi).lower() not in VR.GENERIC_SOURCE_NAMES:
            src = bi
    return mp3, src, w


def live(name: str, work: str = "", dest: str | None = None,
         original: str = "", final_path: str = "") -> dict:
    """납품 mp3와 원곡을 직접 비교(임계 고정, 사례 DB 오염 금지)."""
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
    import fx_verify as V
    import skill_cases as SC

    mp3, src, w = _resolve_paths(name, work, dest, original, final_path)
    if not (src and os.path.exists(src) and mp3 and os.path.exists(mp3)):
        return {"mp3": mp3, "src": src, "work": w}

    a, sa = sf.read(src, dtype="float32", always_2d=True)
    b, sb = sf.read(mp3, dtype="float32", always_2d=True)
    if sa != sb:
        g = math.gcd(int(sa), int(sb))
        a = resample_poly(a, int(sb) // g, int(sa) // g, axis=0).astype(np.float32)

    dur_o = len(a) / float(sb)
    dur_f = len(b) / float(sb)
    n = min(len(a), len(b))
    a_c, b_c = a[:n], b[:n]

    # 감시 검증은 사례 기반 자기조정(tune/record)을 쓰지 않는다.
    base = dict(V.TH)
    old_record, old_tune = SC.record, SC.tune
    try:
        SC.record = lambda *x, **y: None
        V.SC.tune = lambda *x, **y: {}
        V.TH.clear()
        V.TH.update(base)
        rep = V.analyze(b_c, a_c, sb, case_id="monitor_" + name.replace(" ", "_"))
    finally:
        SC.record, V.SC.tune = old_record, old_tune
        V.TH.clear()
        V.TH.update(base)

    # 전역 레벨 정렬 후 lyric_drop 스캔 (원곡이 조용한 곡에서 거짓 드롭/누락 방지)
    import lyric_drop_scan as LS
    ra = float(np.sqrt(np.mean(a_c.astype(np.float64) ** 2))) + 1e-9
    rb = float(np.sqrt(np.mean(b_c.astype(np.float64) ** 2))) + 1e-9
    b_aligned = (b_c * (ra / rb)).astype(np.float32)
    ld = LS.scan_arrays(b_aligned, a_c, sb)
    ld_ok, ld_bad = LS.sustained_drop(ld)

    # 구조/발췌/동일곡 크로마 검증
    ch = VR.chroma_similarity_arrays(a_c.mean(axis=1), b_c.mean(axis=1), sr=sb, hop_sec=0.5)
    # key_shift 여부 확인
    ks = 0
    if w:
        rp = _j(os.path.join(w, "auto_chain_report.json"))
        try:
            ks = int(((rp.get("steps") or {}).get("key_shift") or {}).get("semis") or 0)
        except Exception:
            ks = 0

    pw_b = float(V._pan_wobble(b_c, sb))
    pw_a = float(V._pan_wobble(a_c, sb))
    return {
        "mp3": mp3, "src": src, "work": w,
        "verdict": rep.get("verdict"), "scores": rep.get("scores") or {},
        "pan_wobble_ratio": round(pw_b / max(pw_a, 1e-6), 3),
        "pan_wobble_cover": round(pw_b, 4), "pan_wobble_orig": round(pw_a, 4),
        "lyric_drop_ok": ld_ok, "lyric_drop_bad": ld_bad,
        "lyric_drop_detail": {k: {"drop": v["drop_frames"],
                                  "run": v["longest_run_sec"]}
                              for k, v in ld.items()},
        "dur_orig": round(dur_o, 2), "dur_final": round(dur_f, 2),
        "dur_delta": round(dur_o - dur_f, 2),
        "chroma": ch, "key_shift_semis": ks,
    }


def check(name: str, work: str = "", dest: str | None = None,
          original: str = "", final_path: str = "") -> dict:
    mp3, src, w = _resolve_paths(name, work, dest, original, final_path)
    out = {"spec_version": VR.SPEC_VERSION, "name": name, "work": w,
           "final": mp3, "original": src, "ok": True, "items": []}

    def rec(label: str, ok: bool, text: str) -> None:
        out["items"].append((label, bool(ok), text))
        if not ok:
            out["ok"] = False

    # 라이브 프로파일: 별도 테이크·단성부 녹음은 원곡 대비 성능 비교 항목
    # (final_check/lyric_drop/supp_gate)이 구조적으로 맞지 않으므로 제외한다.
    is_live = "라이브" in name

    lv = live(name, w, dest, original=src, final_path=mp3)

    # 1) 팬 요동 (납품 mp3 직접 측정)
    #    원곡이 모노면 분모≈0이라 비율이 폭발한다(커버 절대값 0.008dB인데 비율 59.66 사례).
    #    비율 기준(≤1.10)이나 커버 절대값 ≤1.0dB std 중 하나를 통과하면 PASS.
    pw = lv.get("pan_wobble_ratio")
    pw_abs = lv.get("pan_wobble_cover")
    pan_ok = (pw is not None and pw <= 1.10) or (pw_abs is not None and pw_abs <= 1.0)
    rec("pan_wobble", pan_ok,
        "ratio=%s cover_abs=%s dB orig_abs=%s dB (live)" % (pw, pw_abs, lv.get("pan_wobble_orig")))

    # 2) 최종 5축 (납품 mp3 직접 측정)
    sc = lv.get("scores") or {}
    bad = [a for a in AXES if a not in sc or float(sc[a]) > 0.05]
    fc_text = "verdict=%s axes=%s" % (lv.get("verdict"), {a: sc.get(a) for a in AXES})
    if is_live:
        rec("final_check", True, fc_text + " [라이브 프로파일 제외]")
    else:
        rec("final_check", lv.get("verdict") == "pass" and not bad, fc_text)

    # 3) 가사 누락 (전역 레벨 정렬 후 0.1s RMS)
    ld = lv.get("lyric_drop_detail") or {}
    ld_text = ("full %s / vocal %s (연속 0.3s 또는 1%% 이상이면 NG)" %
               (ld.get("full"), ld.get("vocal")))
    if is_live:
        rec("lyric_drop", True, ld_text + " [라이브 프로파일 제외]")
    else:
        rec("lyric_drop", bool(lv.get("lyric_drop_ok")), ld_text)

    # 4) 구조·발췌·동일곡 (길이 차 < 2s & 크로마 유사도)
    ch = lv.get("chroma") or {}
    pol = VR.get_policy()
    ch_th = pol.get("chroma_thresholds") or {"mean_min": 0.80, "p05_min": 0.55}
    if not ch.get("ok"):
        rec("structure_sync", False, "원곡/완성본 구조 비교 불가(src=%s)" % (src or "없음"))
    else:
        dd = abs(float(lv.get("dur_delta") or 0.0))
        cm = float(ch.get("mean") or 0.0)
        cp = float(ch.get("p05") or 0.0)
        ks = int(lv.get("key_shift_semis") or 0)
        cb = float(ch.get("best_shift_mean") or cm)
        # 라이브는 구절 타이밍 편차로 크로마 하위 5%가 낮게 나오므로 p05 기준을 완화한다(mean 유지).
        p05_thr = 0.30 if is_live else float(ch_th["p05_min"])
        chr_ok = ((cm >= float(ch_th["mean_min"]) and cp >= p05_thr)
                  or (ks != 0 and cb >= float(ch_th["mean_min"])))
        st_ok = dd < 2.0 and chr_ok
        rec("structure_sync", st_ok,
            "durΔ=%+.2fs chroma mean=%.3f p05=%.3f(min_thr=%.2f) min=%.3f shift=%d%s%s" % (
                float(lv.get("dur_delta") or 0.0), cm, cp, p05_thr, float(ch.get("min") or 0.0),
                int(ch.get("best_shift") or 0),
                (" (key_shift=%+d)" % ks) if ks else "",
                " [라이브 p05 완화]" if is_live else ""))

    # 5) 보충 게이트
    g = _j(os.path.join(w, "supp_safety_gate.json")) if w else {}
    db, da = g.get("distance_before"), g.get("distance_after")
    decision = g.get("decision")
    tol = float(g.get("tol", 0.0))
    if not g:
        # 작업 폴더에 보충 게이트 기록이 없으면 live 5축 통과 여부로 대체 확인
        ok_s = lv.get("verdict") == "pass" and not bad
        detail = "supp_safety_gate.json 없음(직접 검증 5축=%s)" % lv.get("verdict")
    elif decision == "rollback":
        ok_s = db is not None
        detail = "decision=rollback(유해 보충본 폐기, 보충 전 믹스 납품) distance %s→%s" % (db, da)
    else:
        ok_s = da is not None and db is not None and da <= db + tol
        detail = "decision=%s distance %s→%s" % (decision, db, da)
    if is_live:
        rec("supp_gate", True, detail + " [라이브 프로파일 제외]")
    else:
        rec("supp_gate", ok_s, detail)

    # 6) LUFS / TP (승인된 곡별 예외 정식 반영)
    if not (mp3 and os.path.exists(mp3)):
        rec("lufs_tp", False, "완성본 없음: " + str(mp3))
    else:
        try:
            import master_unify_v3 as MU
            lm = MU.measure(mp3)
            spec = VR.get_loudness_spec(name)
            lufs_ok = (abs(lm["I"] - spec["target_i"]) <= spec["tol_i"]
                       and lm["TP"] <= spec["max_tp"])
            exc_tag = (" [승인예외 target=%.1f±%.1f]" % (spec["target_i"], spec["tol_i"])
                       if spec["is_exception"] else "")
            rec("lufs_tp", lufs_ok,
                "I=%.1f LUFS TP=%.1f dBFS%s" % (lm["I"], lm["TP"], exc_tag))
        except Exception as e:
            rec("lufs_tp", False, "측정 실패 %s" % e)

    # 7) ID3 기본 태그
    if not (mp3 and os.path.exists(mp3)):
        rec("id3", False, "완성본 없음")
    else:
        try:
            from mutagen.id3 import ID3
            tags = ID3(mp3)
            tit = str(tags.get("TIT2", ""))
            has_apic = any(k.startswith("APIC") for k in tags.keys())
            rec("id3", tit == name and has_apic and "USLT::kor" in tags,
                "TIT2=%r APIC=%s USLT kor=%s" % (tit, has_apic, "USLT::kor" in tags))
        except Exception as e:
            rec("id3", False, "태그 읽기 실패 %s" % e)

    # 8) 가사 언어·내용 무결성 (19차 영어 동명곡 오매칭 차단)
    ctx = VR.resolve_song_context(name, final_path=mp3, original=src, work=w)
    ls = VR.check_lyrics_sanity(mp3, name, language_hint=ctx.get("language_hint", "auto"))
    rec("lyrics_sanity", bool(ls["ok"]), ls["detail"])

    # 곡 단위 scoped 면제(_scoped_item_flags.json waived)를 rr 항목에도 적용한다.
    # 종전에는 final_manager만 소비해 rr 롤백을 막지 못했다 (2026-12-12 배선).
    try:
        _open, _waived, _entries = VR.get_scoped_flags()
    except Exception:
        _waived = set()
    if _waived:
        new_items = []
        for label, ok, text in out["items"]:
            if not ok and (name, label) in _waived:
                new_items.append((label, True, text + " [scoped waived: 곡별 면제]"))
            else:
                new_items.append((label, ok, text))
        out["items"] = new_items
        out["ok"] = all(bool(x[1]) for x in new_items)

    return out


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    work_opt = dest_opt = orig_opt = None
    for flag, var in (("--work", "work"), ("--dest", "dest"), ("--original", "orig")):
        if flag in argv:
            i = argv.index(flag)
            val = argv[i + 1] if i + 1 < len(argv) else None
            del argv[i:i + 2]
            if var == "work":
                work_opt = val
            elif var == "dest":
                dest_opt = val
            else:
                orig_opt = val
    d = _j(SUMMARY)
    jobs = d.get("jobs", [])
    wanted = list(argv)
    results = []
    if wanted:
        job_work = {j.get("name"): j.get("work", "") for j in jobs}
        for name in wanted:
            r = check(name, work_opt or job_work.get(name, ""), dest_opt, original=orig_opt or "")
            results.append(r)
            print("\n== %s (%s) %s" % (r["name"], os.path.basename(r["work"]) or "-",
                                     "PASS" if r["ok"] else "FAIL"))
            for label, ok, text in r["items"]:
                print("  [%s] %-14s %s" % ("OK" if ok else "NG", label, text))
    else:
        for j in jobs:
            if j.get("status") != "ok":
                print("[FAIL] %s rc=%s (재시도 필요)" % (j["name"], j.get("rc")))
                results.append({"name": j["name"], "ok": False})
                continue
            r = check(j["name"], work_opt or j.get("work", ""), dest_opt, original=orig_opt or "")
            results.append(r)
            print("\n== %s (%s) %s" % (r["name"], os.path.basename(r["work"]) or "-",
                                     "PASS" if r["ok"] else "FAIL"))
            for label, ok, text in r["items"]:
                print("  [%s] %-14s %s" % ("OK" if ok else "NG", label, text))
    passed = sum(1 for r in results if r.get("ok"))
    failed = len(results) - passed
    print("\n[요약] 총 %d곡 — PASS %d / FAIL %d" % (len(results), passed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
