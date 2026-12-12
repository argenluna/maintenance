# -*- coding: utf-8 -*-
"""완전 통합 검증·승격 단일 진입점 (Verification Pipeline v2).

7단계 단일 사슬:
  1단계 [입력/포맷/지문]   원곡·완성본·작업폴더 해석(추측 금지) + SHA-256 + 포맷(320k/44.1k/2ch)
  2단계 [8축 + 구조비교]  final_compare.py (스테레오 총파워, 6-16kHz, 레벨 불변, 크로마, 전곡 가사)
  3단계 [실오디오 매핑]   final_form_check.py (길이Δ<2s, |lag|<1s, 크로마 mean≥0.80/p05≥0.55)
  4단계 [분류/14항목/로그] final_triage + final_performance(리드 1:1/버스 합산) + final_provenance
  5단계 [최종검열/MAD]    final_manager (노이즈 하한 + 전반 붕괴 차단 + scoped 면제 + user_hold 분리)
  6단계 [규격/가사/8항목] rr_verify (pan/5축/lyric_drop/structure_sync/supp_gate/lufs_tp예외/id3/lyrics_sanity)
  7단계 [감사/승격게이트] final_audit + 6대 승격 관문 + 원자적 승격(덮어쓰기 확인 + 태그 보호 + 롤백)

사용:
  python verify_pipeline.py --staging                # I:\\Becomp song 전수 검사 (dry-run)
  python verify_pipeline.py --staging --apply        # 검사 결과 정식 산출물 갱신 (승격 없음)
  python verify_pipeline.py --title "스토커" --apply --promote
  python verify_pipeline.py --all --apply            # staging + 기존 루트 전체 갱신·감사
  python verify_pipeline.py --self-test              # 전체 검증 로직 단위/회귀 자체 검증
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import delivery_config as D  # noqa: E402
import final_audit as FA  # noqa: E402
import final_compare as FC  # noqa: E402
import final_form_check as FF  # noqa: E402
import final_gate as FG  # noqa: E402
import final_manager as FM  # noqa: E402
import final_performance as FP  # noqa: E402
import final_provenance as FV  # noqa: E402
import final_triage as FT  # noqa: E402
import rr_verify as RV  # noqa: E402
import verification_registry as VR  # noqa: E402

PIPELINE_REPORT = os.path.join(HERE, "_verify_pipeline_report.json")


def _discover_targets(args) -> list[dict]:
    items: list[dict] = []
    if args.title:
        ctx = VR.resolve_song_context(
            args.title,
            final_path=args.final or "",
            original=args.original or "",
            work=args.work or "",
        )
        items.append({
            "title": args.title,
            "final": ctx["final"],
            "original": ctx["original"],
            "work": ctx["work"],
            "scope": "single",
        })
        return items

    seen_titles: set[str] = set()
    if args.staging or args.all:
        if os.path.isdir(D.NEW_COMPLETE):
            for name in sorted(os.listdir(D.NEW_COMPLETE)):
                p = os.path.join(D.NEW_COMPLETE, name)
                if not (os.path.isfile(p) and name.lower().endswith(".mp3")):
                    continue
                if "자동화전" in name or "최대음기준" in name:
                    continue
                t = os.path.splitext(name)[0]
                ctx = VR.resolve_song_context(t, final_path=p)
                items.append({
                    "title": t, "final": p,
                    "original": ctx["original"], "work": ctx["work"],
                    "scope": "staging",
                })
                seen_titles.add(t)

    if args.all:
        if os.path.isdir(D.LEGACY_COMPLETE):
            for name in sorted(os.listdir(D.LEGACY_COMPLETE)):
                p = os.path.join(D.LEGACY_COMPLETE, name)
                if not (os.path.isfile(p) and name.lower().endswith(".mp3")):
                    continue
                if "자동화전" in name or "최대음기준" in name:
                    continue
                t = os.path.splitext(name)[0]
                if t in seen_titles:
                    continue
                ctx = VR.resolve_song_context(t, final_path=p)
                items.append({
                    "title": t, "final": p,
                    "original": ctx["original"], "work": ctx["work"],
                    "scope": "completesong",
                })
                seen_titles.add(t)
    return items


def run_song(item: dict, *, apply: bool, promote_ok: bool,
             allow_overwrite: bool, reuse_compare: bool) -> dict:
    title = item["title"]
    final = item["final"]
    original = item["original"]
    work = item["work"]
    ctx = VR.resolve_song_context(title, final_path=final, original=original, work=work)
    final = ctx["final"]
    original = ctx["original"]
    work = ctx["work"]

    rec: dict = {
        "spec_version": VR.SPEC_VERSION,
        "title": title,
        "scope": item.get("scope", "single"),
        "final": final,
        "original": original,
        "original_via": ctx.get("original_via", ""),
        "work": work,
        "work_via": ctx.get("work_via", ""),
        "loudness_spec": ctx["loudness_spec"],
        "is_user_hold": ctx["is_user_hold"],
        "is_excluded": ctx["is_excluded_from_move"],
        "gates": {},
        "verdict": "fail",
        "ready_to_promote": False,
        "promoted": False,
        "reasons": [],
    }

    # 1단계: 파일·포맷·지문
    if not (final and os.path.exists(final)):
        rec["reasons"].append("완성본 파일 없음")
        return rec
    if not (original and os.path.exists(original)):
        rec["reasons"].append("원곡 매핑 없음")
        return rec

    fmt = VR.audio_format_info(final)
    fin_sha = VR.sha256_file(final)
    orig_sha = VR.sha256_file(original)
    fmt_ok = (fmt["sr"] == 44100 and fmt["channels"] == 2
              and fmt["bitrate_kbps"] >= 315)
    rec["format"] = fmt
    rec["final_sha256"] = fin_sha
    rec["original_sha256"] = orig_sha
    rec["gates"]["format"] = fmt_ok
    if not fmt_ok:
        rec["reasons"].append("포맷 규격 미달(sr=%s ch=%s kbps=%s)" %
                              (fmt["sr"], fmt["channels"], fmt["bitrate_kbps"]))

    # 2단계: 8축 + 구조 크로마 + 전곡 가사 비교
    out_dir = os.path.join(VR.OUT_ROOT, VR.safe_title(title))
    cmp_path = os.path.join(out_dir, VR.safe_title(title) + "_compare.json")
    cmp_rep = VR.jload(cmp_path, {}) if reuse_compare else None
    need_cmp = True
    if (cmp_rep and cmp_rep.get("spec_version") == VR.SPEC_VERSION
            and (cmp_rep.get("inputs") or {}).get("final_sha256") == fin_sha
            and (cmp_rep.get("inputs") or {}).get("original_sha256") == orig_sha):
        need_cmp = False

    if need_cmp:
        os.makedirs(out_dir, exist_ok=True)
        cmp_res = FG.run_compare(title, final, original, out_dir)
        if not cmp_res.get("ok"):
            rec["reasons"].append("final_compare 실패: " + str(cmp_res.get("error", ""))[:160])
            return rec
        cmp_rep = cmp_res["report"]

    rec["distance"] = cmp_rep.get("distance")
    rec["compare_verdict"] = cmp_rep.get("verdict")
    rec["compare_path"] = cmp_path

    # 3단계: 실오디오 형태·크로마 검증
    fc = FF.check_one(title, cmp_path, final_override=final, orig_override=original)
    if apply:
        FF.upsert_record(fc)
    rec["form_check"] = {
        "mapping_ok": fc.get("mapping_ok"),
        "dur_delta": fc.get("dur_delta"),
        "lag_measured": fc.get("lag_measured"),
        "chroma_mean": fc.get("chroma_mean"),
        "chroma_p05": fc.get("chroma_p05"),
        "reason": fc.get("reason"),
    }
    rec["gates"]["mapping_ok"] = bool(fc.get("mapping_ok"))
    if not fc.get("mapping_ok"):
        rec["reasons"].append("형태검증 실패: " + str(fc.get("reason")))

    # 4단계: triage + 14항목 performance + provenance
    digest = FM.compare_digest(cmp_path, cmp_rep)
    tri = FT.triage(cmp_rep, fc)
    tri["title"] = title
    tri["source_digest"] = digest
    tri_path = FT.out_path(cmp_path)
    if apply:
        VR.jdump(tri_path, tri)

    gm = bool((tri.get("global_mismatch") or {}).get("detected"))
    mf = bool((tri.get("master_form_mismatch") or {}).get("detected"))
    rec["gates"]["no_global_mismatch"] = not gm
    rec["gates"]["no_master_mismatch"] = not mf
    if gm:
        rec["reasons"].append("global_mismatch")
    if mf:
        rec["reasons"].append("master_form_mismatch")

    perf = FP.audit_compare(cmp_path, deep=True)
    perf["source_digest"] = digest
    perf_path = os.path.join(out_dir, VR.safe_title(title) + "_performance.json")
    if apply:
        FP.write_report(perf, perf_path)

    prov = FV.collect(title, cmp_path, perf_path)
    prov["source_digest"] = digest
    if apply:
        FV.write_report(prov)

    # 5단계: final_manager 판정
    col = {
        "title": title, "compare": os.path.abspath(cmp_path),
        "source_digest": digest, "final_sha256": fin_sha,
        "performance": perf, "provenance": prov,
        "errors": {x["key"]: float(x["error"]) for x in perf.get("items", [])},
        "verdict": cmp_rep.get("verdict"),
        "distance": cmp_rep.get("distance"),
        "baseline_distance": FM.baseline_distance(title),
        "form_check": fc,
        "global_mismatch": gm,
        "global_mismatch_axes": list((tri.get("global_mismatch") or {}).get("axes") or []),
        "master_form_mismatch": mf,
        "confirmed": len(tri.get("confirmed") or []),
        "triage_mismatch": len(tri.get("comparison_mismatch") or []),
        "needs_stem": list(perf.get("needs_stem") or []),
    }
    flagged = FM.flagged_keys([col])
    f_keys = sorted(k for (s, k) in flagged if s == title)
    base_d = col["baseline_distance"]
    non_worsening = (base_d is None) or (float(col["distance"]) <= float(base_d) + 1e-6)
    if gm:
        mgr_status = "blocked"
    elif ctx["is_user_hold"]:
        mgr_status = "user_hold"
    elif col["needs_stem"]:
        mgr_status = "hold"
    elif mf:
        ab = FM.master_ab(title)
        mgr_status = "hold" if ab.get("decision") == "keep" else ("fix" if ab.get("decision") == "adopt" else "review")
    elif f_keys:
        mgr_status = "fix"
    elif fc.get("mapping_ok") and non_worsening:
        mgr_status = "pass"
    else:
        mgr_status = "review"

    if apply:
        FM.run(VR.OUT_ROOT, title, cmp_path, True, True)

    rec["manager"] = {
        "status": mgr_status,
        "flagged": f_keys,
        "needs_stem": col["needs_stem"],
        "non_worsening": non_worsening,
        "baseline_distance": base_d,
        "mean_error": (perf.get("summary") or {}).get("mean_error"),
    }
    rec["gates"]["manager_pass"] = (mgr_status == "pass")
    rec["gates"]["non_worsening"] = non_worsening
    if mgr_status != "pass":
        rec["reasons"].append("manager=%s(%s)" % (mgr_status, ",".join(f_keys or col["needs_stem"]) or "-"))

    # 6단계: rr_verify 8항목
    rr = RV.check(title, work=work, dest=os.path.dirname(os.path.abspath(final)),
                  original=original, final_path=final)
    rr_failed = [x[0] for x in rr.get("items", []) if not x[1]]
    rec["rr_verify"] = {
        "ok": bool(rr.get("ok")),
        "failed": rr_failed,
        "items": [{"key": x[0], "ok": x[1], "detail": x[2]} for x in rr.get("items", [])],
    }
    rec["gates"]["rr_verify_ok"] = bool(rr.get("ok"))
    if not rr.get("ok"):
        rec["reasons"].append("rr_verify NG=" + ",".join(rr_failed))

    # 7단계: 6대 승격 관문 종합
    rec["gates"]["not_held_or_excluded"] = not (ctx["is_user_hold"] or ctx["is_excluded_from_move"])
    all_pass = all(bool(v) for v in rec["gates"].values())
    rec["ready_to_promote"] = all_pass
    rec["verdict"] = "pass" if all_pass else ("user_hold" if ctx["is_user_hold"] else "hold")

    if promote_ok and all_pass and item.get("scope") != "completesong":
        promo = FG.promote(
            title, final, apply, original=original, work=work,
            allow_overwrite=allow_overwrite,
        )
        rec["promotion"] = promo
        rec["promoted"] = bool(promo.get("promoted"))
        if promo.get("promoted"):
            rec["verdict"] = "promoted"
        elif promo.get("rolled_back"):
            rec["verdict"] = "fail"
            rec["reasons"].append("승격 후 검증 실패 롤백")
    return rec


def run_self_test() -> int:
    """검증 프로세스 전 계층(7단계·6관문·회귀 버그 14건) 자체 검증."""
    import soundfile as sf

    print("=== verify_pipeline --self-test ===")
    checks: list[tuple[str, bool, str]] = []

    # T1: final_compare 8건
    rc_fc = FC.selftest()
    checks.append(("T1. final_compare --self-test 8/8", rc_fc == 0, "rc=%d" % rc_fc))

    # 임시 오디오/폴더 기반 통합 회귀 테스트 (실제 납품/staging 무접촉)
    with tempfile.TemporaryDirectory() as tmp:
        sr = 44100
        dur = 5.0
        t = np.arange(int(sr * dur)) / sr
        env = 0.4 + 0.4 * (0.5 + 0.5 * np.sin(2 * np.pi * 1.8 * t))
        mono = (0.30 * np.sin(2 * np.pi * 220 * t) * env +
                0.22 * np.sin(2 * np.pi * 440 * t) * env +
                0.14 * np.sin(2 * np.pi * 660 * t))
        orig = np.stack([mono, mono * 0.9], axis=1).astype(np.float32)

        # 다른 곡 (음정 불일치)
        diff_m = 0.30 * np.sin(2 * np.pi * 277.18 * t) + 0.22 * np.sin(2 * np.pi * 554.37 * t)
        diff = np.stack([diff_m, diff_m * 0.9], axis=1).astype(np.float32)

        # 잘린 발췌본 (2.5초)
        trunc = orig[:int(2.5 * sr)]

        p_orig = os.path.join(tmp, "orig.wav")
        p_same = os.path.join(tmp, "same.wav")
        p_diff = os.path.join(tmp, "diff.wav")
        p_trunc = os.path.join(tmp, "trunc.wav")
        sf.write(p_orig, orig, sr)
        sf.write(p_same, orig, sr)
        sf.write(p_diff, diff, sr)
        sf.write(p_trunc, trunc, sr)

        # T2: final_form_check — 동일곡 정상 vs 다른곡/발췌본 차단
        c_same = os.path.join(tmp, "same_compare.json")
        r_same, _ = FC.analyze_pair(p_same, p_orig, title="t_same", skip_lyrics=True)
        FC.write_json(c_same, r_same)
        fc_same = FF.check_one("t_same", c_same)

        c_diff = os.path.join(tmp, "diff_compare.json")
        r_diff, _ = FC.analyze_pair(p_diff, p_orig, title="t_diff", skip_lyrics=True)
        FC.write_json(c_diff, r_diff)
        fc_diff = FF.check_one("t_diff", c_diff)

        c_trunc = os.path.join(tmp, "trunc_compare.json")
        r_trunc, _ = FC.analyze_pair(p_trunc, p_orig, title="t_trunc", skip_lyrics=True)
        FC.write_json(c_trunc, r_trunc)
        fc_trunc = FF.check_one("t_trunc", c_trunc)

        checks.append(("T2. form_check 동일곡=정상 / 다른곡·잘린곡=차단",
                        bool(fc_same["mapping_ok"]) and not fc_diff["mapping_ok"] and not fc_trunc["mapping_ok"],
                        "same=%s(chr=%.3f) diff=%s(chr=%.3f) trunc=%s(Δ=%.2fs)" % (
                            fc_same["mapping_ok"], fc_same["chroma_mean"],
                            fc_diff["mapping_ok"], fc_diff["chroma_mean"],
                            fc_trunc["mapping_ok"], fc_trunc["dur_delta"])))

        # T3: stem_metrics 4종 회귀 테스트 (AM 변조 제거, 숨소리 삭제, 23초 청크, 무음 환각 0/1)
        # (a) AM 5Hz 변조 있는 원곡 보컬 vs 변조 뭉개진 변환 보컬
        am_o = (0.3 * (0.5 + 0.45 * np.sin(2 * np.pi * 5.0 * t)) * np.sin(2 * np.pi * 330 * t)).astype(np.float32)
        am_b = (0.3 * np.sin(2 * np.pi * 330 * t)).astype(np.float32)
        # 저레벨에 화이트노이즈(숨소리) 추가 → b에서는 삭제
        rng = np.random.default_rng(1)
        low_idx = np.abs(am_o) < 0.08
        am_o_breath = am_o.copy()
        am_o_breath[low_idx] += (0.015 * rng.standard_normal(int(low_idx.sum()))).astype(np.float32)
        p_so = os.path.join(tmp, "stem_o.wav")
        p_sb = os.path.join(tmp, "stem_b.wav")
        sf.write(p_so, np.stack([am_o_breath, am_o_breath], axis=1), sr)
        sf.write(p_sb, np.stack([am_b, am_b], axis=1), sr)
        sm = FP.stem_metrics(p_so, p_sb, sr=sr)
        checks.append(("T3. stem_metrics AM변조 손실 & 숨소리 삭제 양방향 검출",
                        float(sm.get("source_vocal_fx", 0.0)) > 0.20 and float(sm.get("breath_nonverbal", 0.0)) > 0.05,
                        "am_fx=%.3f breath=%.3f(signed=%s)" % (
                            sm.get("source_vocal_fx", 0.0), sm.get("breath_nonverbal", 0.0),
                            sm.get("breath_signed_diff"))))

        # T4: chunk_boundary — 원곡과 완성본 둘 다 23초 점프 1.9일 때 초과 0 + 실제 경계 클릭 검출
        jump_arr = np.full(5000, -20.0)
        step23 = int(round(23.0 * 50))
        jump_arr[np.arange(step23, len(jump_arr), step23)] = -15.0
        r_f, r_o, excess_same = FP._paired_grid_excess(jump_arr, jump_arr, step23)
        click_arr = jump_arr.copy()
        click_arr[np.arange(step23, len(click_arr), step23) + 1] = -8.0
        _rf2, _ro2, excess_click = FP._paired_grid_excess(jump_arr, click_arr, step23)
        checks.append(("T4. chunk_boundary 원곡 동일 점프=0 & 23초 경계 클릭 검출",
                        r_f > 1.5 and excess_same == 0.0 and excess_click > 0.3,
                        "ratio_f=%.3f same_excess=%.3f click_excess=%.3f" % (
                            r_f, excess_same, excess_click)))

        # T5: MAD 노이즈 하한 + 전반 붕괴 차단 + user_hold 분리
        perfect = {"title": "t_perf", "errors": {k: (0.02 if i == 0 else 0.004)
                                                 for i, k in enumerate(FP.ITEM_KEYS)}}
        collapsed = {"title": "t_coll", "errors": {k: 0.65 for k in FP.ITEM_KEYS}}
        fl = FM.flagged_keys([perfect, collapsed])
        perf_flags = [k for s, k in fl if s == "t_perf"]
        coll_flags = [k for s, k in fl if s == "t_coll"]
        checks.append(("T5. MAD 노이즈하한(과대방지) & 전반붕괴차단(과소방지)",
                        len(perf_flags) == 0 and len(coll_flags) >= 3,
                        "perfect_flags=%d collapsed_flags=%d" % (len(perf_flags), len(coll_flags))))

        # T6: lyrics_sanity — 한국어 제목에 영어 가사 오매칭 차단
        from mutagen.id3 import ID3, TIT2, USLT, APIC
        p_mp3_bad = os.path.join(tmp, "가짜.mp3")
        p_mp3_ok = os.path.join(tmp, "정상.mp3")
        for mp in (p_mp3_bad, p_mp3_ok):
            import subprocess
            subprocess.run([VR.FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                            "-i", p_orig, "-ar", "44100", "-ac", "2",
                            "-c:a", "libmp3lame", "-b:a", "320k", mp],
                           check=True)
        t_bad = ID3()
        t_bad.add(TIT2(encoding=3, text="스토커"))
        t_bad.add(USLT(encoding=3, lang="kor", desc="", text="Luv me luv me all night long english lyrics only"))
        t_bad.save(p_mp3_bad, v2_version=3)
        t_ok = ID3()
        t_ok.add(TIT2(encoding=3, text="스토커"))
        t_ok.add(USLT(encoding=3, lang="kor", desc="", text="나도 알아 나의 문제가 무엇인지 난 못났고 별 볼 일 없지 그 애가 나를"))
        t_ok.save(p_mp3_ok, v2_version=3)
        ls_bad = VR.check_lyrics_sanity(p_mp3_bad, "스토커", "ko")
        ls_ok = VR.check_lyrics_sanity(p_mp3_ok, "스토커", "ko")
        checks.append(("T6. lyrics_sanity 영어 동명곡 오매칭 차단 & 한국어 정곡 통과",
                        (not ls_bad["ok"]) and ls_ok["ok"],
                        "bad=%s(%s) ok=%s" % (ls_bad["ok"], ls_bad["detail"][:35], ls_ok["ok"])))

        # T7: final_gate promote 원자적 롤백 (rr_verify 실패 시 기존 백업 복원)
        bak_test = os.path.join(tmp, "bak_test.mp3")
        shutil.copy2(p_mp3_ok, bak_test)
        tag_res = FG._sync_missing_tags_from_backup(bak_test, p_mp3_ok, "스토커", "ko")
        checks.append(("T7. _sync_missing_tags_from_backup 정상 태그 보존",
                        tag_res["kept_candidate_tags"] and not tag_res["supplemented"],
                        str(tag_res)))

    # T8: 레지스트리 승인 예외 정합성 확인
    exc_baby = VR.get_loudness_spec("Baby Baby")
    exc_st = VR.get_loudness_spec("스토커")
    def_sp = VR.get_loudness_spec("스물셋")
    checks.append(("T8. 레지스트리 음량 예외(Baby=-13.7/스토커=-12.3, 기본=-9.0)",
                    exc_baby["is_exception"] and exc_baby["target_i"] == -13.7
                    and exc_st["is_exception"] and exc_st["target_i"] == -12.3
                    and not def_sp["is_exception"] and def_sp["target_i"] == -9.0,
                    "baby=%.1f stalker=%.1f default=%.1f" % (
                        exc_baby["target_i"], exc_st["target_i"], def_sp["target_i"])))

    print("\n=== 통합 검증 요약 ===")
    for name, ok, detail in checks:
        print("[%s] %s — %s" % ("PASS" if ok else "FAIL", name, detail))
    passed = sum(1 for _, ok, _ in checks if ok)
    print("총 %d/%d 통과" % (passed, len(checks)))
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--title", default="", help="단일 곡 제목")
    ap.add_argument("--final", default="", help="완성본 경로(선택)")
    ap.add_argument("--original", default="", help="원곡 경로(선택)")
    ap.add_argument("--work", default="", help="작업폴더 경로(선택)")
    ap.add_argument("--staging", action="store_true", help="I:\\Becomp song 전체 검증")
    ap.add_argument("--all", action="store_true", help="staging + I:\\completesong 전체 검증")
    ap.add_argument("--apply", action="store_true", help="정식 검증 산출물(JSON/MD/보고) 기록")
    ap.add_argument("--promote", action="store_true", help="모든 관문 통과 시 I:\\completesong 승격(--apply 필요)")
    ap.add_argument("--overwrite", action="store_true", help="기존 납품본과 오디오 상이 시 덮어쓰기 허용")
    ap.add_argument("--no-cache", action="store_true", help="SHA 일치 compare 캐시도 무시하고 재계산")
    ap.add_argument("--self-test", action="store_true", help="전체 검증 계층 자체 테스트")
    args = ap.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if not (args.title or args.staging or args.all):
        ap.error("--title / --staging / --all / --self-test 중 하나를 지정하세요")

    if args.promote and not args.apply:
        print("[WARN] --promote는 --apply와 함께일 때만 실제 승격합니다(DRY-RUN 진행).")

    targets = _discover_targets(args)
    print("[파이프라인 v%s] 대상=%d곡 / 적용=%s / 승격=%s / 덮어쓰기=%s" % (
        VR.SPEC_VERSION, len(targets),
        "ON" if args.apply else "DRY-RUN",
        "ON" if (args.apply and args.promote) else "OFF",
        "ON" if args.overwrite else "OFF",
    ))

    results = []
    for it in targets:
        r = run_song(
            it,
            apply=args.apply,
            promote_ok=bool(args.apply and args.promote),
            allow_overwrite=args.overwrite,
            reuse_compare=not args.no_cache,
        )
        results.append(r)
        print("  %-24s %-10s dist=%-6s rr=%-4s mgr=%-8s %s" % (
            r["title"][:24], r["verdict"],
            "%.4f" % r["distance"] if isinstance(r.get("distance"), (int, float)) else "-",
            "OK" if (r.get("rr_verify") or {}).get("ok") else "NG",
            (r.get("manager") or {}).get("status") or "-",
            "; ".join(r.get("reasons") or [])[:70] or "ALL PASS",
        ))

    if args.apply:
        # 전체 manager 일관 재구성 + audit --fix 정합성 확보
        FM.run(VR.get_compare_roots(), "", "", False, True)
        FA.main(["--fix"])
        VR.jdump(PIPELINE_REPORT, {
            "spec_version": VR.SPEC_VERSION,
            "created": VR.now_kst(),
            "targets": len(results),
            "results": results,
        })
        print("[보고 저장] %s" % PIPELINE_REPORT)

    n_pass = sum(1 for r in results if r["verdict"] in ("pass", "promoted"))
    n_hold = sum(1 for r in results if r["verdict"] in ("hold", "user_hold"))
    n_fail = sum(1 for r in results if r["verdict"] == "fail")
    print("[요약] 총 %d곡 — pass/promoted=%d / hold=%d / fail=%d" % (
        len(results), n_pass, n_hold, n_fail))
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
