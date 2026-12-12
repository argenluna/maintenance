# -*- coding: utf-8 -*-
"""신규 완성본 감시 → 비교 → 분류 → 처방 → 통과분 승격 게이트.

감시 경로
  - `D.resolve()` (=신규 완성본 저장소)의 새/변경 `*.mp3`
  - `--seed-completesong`: `D.LEGACY_COMPLETE` 의 mp3를 그 안 `_old\\`로 이동하고
    대기열 맨 앞에 넣는다(사용자 승인됨, `_old` 덮어쓰기 금지, 이동 목록 manifest 기록).

체인: 완성본 신규 발견 → `final_compare` → `final_triage` → `final_resolve`
      → 통과 시 `D.find()` 경로로 승격(승격/교체는 `--apply`일 때만).

안전
  - 기본 dry-run(폴링 기본 30초, `--once` 1회).
  - 곡 하나가 실패해도 배치를 계속하고 실패 목록을 결과 JSON에 남긴다.
  - `--dispatch`는 `_fix_dispatch.json` 갱신 + 상태 파일에 OpenCode 전달 프롬프트를
    기록할 뿐, 자동 외부 전송은 하지 않는다.

경로 배선 메모(기존 코드는 수정하지 않음)
  - `auto_chain.py` 467~468행(저장·태그 완료)과 482~483행(리포트 기록 + `[done]`)이
    완료 후킹 최우선 지점이다. 게이트는 그 뒤에 `D.resolve()` 폴링으로 붙어 같은
    분기를 커버한다. `--dry-run`인 auto_chain은 저장·태그·final_check를 건너뛴다.
  - `I:\code\haruharu\mixing_toolkit\pipeline.py` 43행·341행은 `D.LEGACY_COMPLETE`에
    직접 저장한다. 게이트의 `D.resolve()` 폴링으로 이 분기도 감시하고, 배선 변경은
    `_fix_dispatch.json`의 수동 처방 항목으로만 남긴다(자동 수정 금지).
  - `D.resolve()`가 비어 있는 건 정상(신규 저장소 파일 0개, 기존과 파일명 겹침 0건 확인).

  python final_gate.py --once --dry-run
  python final_gate.py --interval 30 --apply --dispatch
  python final_gate.py --seed-completesong --apply   # 사용자 승인된 이동
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import delivery_config as D  # noqa: E402
import build_delivery_manifest as B  # noqa: E402
import final_compare as FC  # noqa: E402
import final_form_check as FF  # noqa: E402
import final_manager as FM  # noqa: E402
import final_triage as FT  # noqa: E402
import rr_verify as RV  # noqa: E402
import verification_registry as VR  # noqa: E402

PY = sys.executable
MONITOR = VR.MONITOR_PATH
DISPATCH = VR.DISPATCH_PATH
RESULT = os.path.join(HERE, "_final_gate_result.json")
SEED_MANIFEST = os.path.join(HERE, "_seed_completesong_manifest.json")
OUT_ROOT = VR.OUT_ROOT
KST = timezone(timedelta(hours=9))

# 현재 진행 중/대기 중 작업 — 단일 소유자: verification_registry.
EXCLUDED_FROM_MOVE = VR.get_excluded_from_move()


def now() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


def jload(path: str, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def jdump(path: str, obj) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(path: str) -> dict:
    st = os.stat(path)
    return {"path": os.path.abspath(path), "size": st.st_size,
            "mtime": round(st.st_mtime, 3), "sha256": sha256(path)}


def state_load() -> dict:
    st = jload(MONITOR, {}) or {}
    g = st.get("final_gate")
    if not isinstance(g, dict):
        g = {}
    g.setdefault("seen", {})
    g.setdefault("fail_counts", {})
    g.setdefault("queue", [])
    g.setdefault("last_check", "")
    g.setdefault("prompt", "")
    st["final_gate"] = g
    return st


def title_of(path: str) -> str:
    return os.path.splitext(os.path.basename(path))[0]


def legacy_old() -> str:
    return os.path.join(D.LEGACY_COMPLETE, "_old")


def mp3s_in(folder: str) -> list[str]:
    if not os.path.isdir(folder):
        return []
    return sorted(os.path.join(folder, n) for n in os.listdir(folder)
                  if n.lower().endswith(".mp3") and os.path.isfile(os.path.join(folder, n)))


def excluded_state_entries() -> list[dict]:
    """상태 파일에 남길 이동 제외 목록 + 이유."""
    return [{"title": t, "reason": r, "action": "이동 제외 / _old에 있으면 원위치 복귀"}
            for t, r in sorted(EXCLUDED_FROM_MOVE.items())]


def held_titles() -> set[str]:
    """승격 보류 곡: 이동 제외 4곡 + 사용자 현상유지 확정곡."""
    out = set(EXCLUDED_FROM_MOVE)
    out.update(VR.get_user_holds().keys())
    return out


def discover_source(title: str, sources: dict[str, str]) -> str:
    """단일 레지스트리(override/매니페스트/모든 _* 작업폴더/형태검증)로 원곡을 찾는다."""
    orig, _via = VR.find_original(title, extra_sources=sources)
    return orig


def find_final_path(title: str, preferred: str = "") -> str:
    """검증 대상 완성본: 지정 경로 → D.resolve() → D.LEGACY_COMPLETE/_old 순.

    `rr_verify.py` / `auto_chain.final_check()` / `lyric_drop_scan.py`는
    `D.LEGACY_COMPLETE/<제목>.mp3`를 보므로, 완성본이 `_old`로 옮겨진 경우
    게이트가 실제 경로를 찾아 하위 도구에 명시적으로 넘긴다.
    """
    cands = [preferred, D.find(title), os.path.join(legacy_old(), title + ".mp3")]
    for p in cands:
        if p and os.path.exists(p):
            return os.path.abspath(p)
    return os.path.abspath(preferred or cands[1])


def seed_legacy(apply: bool) -> list[dict]:
    """기존 저장소 '루트' mp3만 `_old\\`로 이동하고 대기열 맨 앞에 넣는다.

    - `_bak`는 재귀하지 않으므로 절대 건드리지 않는다.
    - 진행 중/대기 중 4곡의 본편은 이동 제외하고, 이미 `_old`에 있으면 원위치로 복귀한다.
      "(자동화전)" 백업은 제외 대상이 아니라서 이동해도 무방하다.
    """
    old = legacy_old()
    records: list[dict] = []

    # 1) 이미 옮겨진 예외 4곡을 원래 위치로 되돌린다(실제 실행은 apply일 때만).
    for src in mp3s_in(old):
        stem = title_of(src)
        if stem not in EXCLUDED_FROM_MOVE:
            continue
        dst = os.path.join(D.LEGACY_COMPLETE, os.path.basename(src))
        rec = {"title": stem, "src": src, "dst": dst, "action": "restore",
               "phase": "restore", "moved": False, "reason": EXCLUDED_FROM_MOVE[stem]}
        if os.path.exists(dst):
            rec["action"] = "restore_skip(원래 위치에 파일 존재 — 덮어쓰기 금지)"
        elif apply:
            os.makedirs(D.LEGACY_COMPLETE, exist_ok=True)
            shutil.move(src, dst)
            rec["moved"] = True
        records.append(rec)

    # 2) 루트 mp3 이동. mp3s_in()은 비재귀이므로 `_bak`는 대상이 아니다.
    for src in mp3s_in(D.LEGACY_COMPLETE):
        stem = title_of(src)
        name = os.path.basename(src)
        dst = os.path.join(old, name)
        if stem in EXCLUDED_FROM_MOVE:
            records.append({"title": stem, "src": src, "dst": dst,
                            "action": "skip(진행 중 작업 — 이동 제외)", "phase": "root",
                            "moved": False, "reason": EXCLUDED_FROM_MOVE[stem]})
            continue
        rec = {"title": stem, "src": src, "dst": dst, "action": "move",
               "phase": "root", "moved": False}
        if os.path.exists(dst):
            rec["action"] = "skip(이동 목적지 존재 — 덮어쓰기 금지)"
        elif apply:
            os.makedirs(old, exist_ok=True)
            shutil.move(src, dst)
            rec["moved"] = True
        records.append(rec)

    if apply and records:
        manifest = {"created": now(),
                    "rule": "기존 저장소 루트 mp3 → _old 이동 / _bak 제외 / 예외 4곡 본편 제외·복귀 / 덮어쓰기 금지",
                    "excluded_from_move": [
                        {"title": t, "reason": r} for t, r in sorted(EXCLUDED_FROM_MOVE.items())],
                    "moved": sum(1 for r in records if r["moved"] and r["action"] == "move"),
                    "restored": sum(1 for r in records if r["moved"] and r["action"] == "restore"),
                    "items": records}
        jdump(SEED_MANIFEST, manifest)
    root_recs = [r for r in records if r.get("phase") == "root"]
    print("[시드] 루트 mp3=%d / 이동=%d / 복귀=%d / 제외·건너뜀=%d / _bak=미대상%s" %
          (len(root_recs),
           sum(1 for r in root_recs if r["action"] == "move" and r["moved"]),
           sum(1 for r in records if r["action"] == "restore" and r["moved"]),
           sum(1 for r in records if r["action"].startswith("skip") or
               r["action"].startswith("restore_skip")),
           "" if apply else " (DRY-RUN — 실제 이동/복귀 없음)"))
    return records


def source_map() -> dict[str, str]:
    """제목 → 원곡 경로. 매니페스트 파일 우선, 없으면 매핑기를 메모리에서 실행."""
    out: dict[str, str] = {}
    txt = os.path.join(HERE, "_delivery_manifest.txt")
    if os.path.exists(txt):
        for line in open(txt, encoding="utf-8-sig"):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = [x.strip() for x in s.split("|")]
            if len(parts) >= 2:
                out.setdefault(parts[0], parts[1])
    try:
        rep = B.build()
        for m in rep.get("matched", []):
            out.setdefault(str(m.get("title")), str(m.get("original")))
    except Exception as exc:
        print("[WARN] 원곡 매핑 재구성 실패(기존 manifest 사용): %s" % exc)
    # 실오디오 형태검증(mapping_ok)은 파일명 유사도보다 신뢰도가 높다.
    # 입춘처럼 작업 폴더 BUS_manifest의 input이 긴 파일명이라 점수 매칭에서
    # 빠진 곡을 여기서 보완한다(추측 아님 — 파형 대조로 확정된 매핑만).
    fc = os.path.join(HERE, "_final_form_check.json")
    if os.path.exists(fc):
        for rec in ((jload(fc, {}) or {}).get("items") or []):
            orig = str(rec.get("original") or "")
            if rec.get("mapping_ok") and orig and os.path.exists(orig):
                out.setdefault(str(rec.get("title")), orig)
    return out


def detect_new(state: dict, seeded: list[str], include_old: bool = False,
               force: bool = False) -> list[dict]:
    """신규/변경 mp3를 찾는다. 시드 항목은 대기열 맨 앞에 둔다."""
    seen = state["final_gate"].setdefault("seen", {})
    # 기본은 staging(D.resolve())만. _old까지 매 라운드 재검증하면 신규 곡이
    # 59건 뒤로 밀려 자동검증이 사실상 작동하지 않는다(2026-11-28 실측).
    roots = (D.resolve(), legacy_old()) if include_old else (D.resolve(),)
    found: dict[str, dict] = {}
    for root in roots:
        for p in mp3s_in(root):
            # '(자동화전)'/'(최대음기준+10)'는 백업 — 매핑 대상이 아니다.
            if re.search(r"\(자동화전\)|\(최대음기준\+10\)", os.path.basename(p)):
                continue
            key = os.path.normcase(os.path.abspath(p))
            fp = fingerprint(p)
            old = seen.get(key)
            if old and not force and old.get("size") == fp["size"] and old.get("mtime") == fp["mtime"] \
                    and old.get("sha256") == fp["sha256"]:
                continue
            found[key] = {**fp, "title": title_of(p),
                          "origin": "legacy_seed" if os.path.normcase(os.path.abspath(root)) ==
                          os.path.normcase(legacy_old()) else "new"}

    queue: list[dict] = []
    seed_keys = [os.path.normcase(os.path.abspath(p)) for p in seeded]
    for key in seed_keys:
        if key in found:
            queue.append(found.pop(key))
    queue.extend(sorted(found.values(), key=lambda x: x["title"]))
    print("[감시] 신규/변경=%d (시드=%d / 신규=%d)" %
          (len(queue), sum(1 for q in queue if q["origin"] == "legacy_seed"),
           sum(1 for q in queue if q["origin"] == "new")))
    return queue


def run_compare(title: str, final: str, original: str, out_dir: str) -> dict:
    stem = FC.safe_title(title)
    cmd = [PY, os.path.join(HERE, "final_compare.py"), final, original,
           "--title", title, "--out", out_dir, "--no-plot"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=3600)
        path = os.path.join(out_dir, stem + "_compare.json")
        if r.returncode or not os.path.exists(path):
            return {"ok": False, "error": (r.stderr or r.stdout)[-600:], "cmd": cmd}
        rep = FT._load(path)
        return {"ok": True, "path": path, "distance": float(rep.get("distance", 1.0)),
                "verdict": rep.get("verdict"), "report": rep}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "cmd": cmd}


def run_resolve(triage_path: str, title: str, original: str, work: str,
                final: str, apply: bool, dispatch: bool) -> dict:
    cmd = [PY, os.path.join(HERE, "final_resolve.py"), triage_path,
           "--title", title, "--original", original, "--work", work, "--final", final]
    if dispatch:
        cmd.append("--dispatch")
    if apply:
        cmd += ["--apply", "--approve"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=7200)
        return {"ok": r.returncode == 0, "rc": r.returncode, "cmd": cmd,
                "tail": (r.stderr or r.stdout)[-800:]}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "cmd": cmd}


def _sync_missing_tags_from_backup(backup: str, target: str, title: str,
                                   language_hint: str = "auto") -> dict:
    """후보(staging)의 정상 태그를 보호하고, 누락된 프레임만 백업에서 보충한다.

    예전 `restore_tags(backup, target)`는 수정된 신규 가사(19차 Baby Baby 등)까지
    오래된 백업 태그로 통째로 덮어쓰는 치명적 결함이 있었다.
    """
    info = {"kept_candidate_tags": True, "supplemented": [], "reason": ""}
    if not (backup and os.path.exists(backup)):
        return info
    try:
        from mutagen.id3 import ID3, ID3NoHeaderError
        try:
            cur = ID3(target)
        except ID3NoHeaderError:
            cur = ID3()
            info["kept_candidate_tags"] = False
        try:
            old = ID3(backup)
        except ID3NoHeaderError:
            return info

        need_uslt = not VR.check_lyrics_sanity(target, title, language_hint).get("ok")
        changed = False
        for key in ("TIT2", "TPE1", "TPE2"):
            if key not in cur and key in old:
                cur.add(old[key])
                info["supplemented"].append(key)
                changed = True
        if not any(k.startswith("APIC") for k in cur.keys()):
            for k in old.keys():
                if k.startswith("APIC"):
                    cur.add(old[k])
                    info["supplemented"].append(k)
                    changed = True
        if need_uslt and "USLT::kor" in old:
            cur.add(old["USLT::kor"])
            info["supplemented"].append("USLT::kor")
            changed = True
        if changed:
            cur.save(target, v2_version=3, v1=2)
        return info
    except Exception as exc:
        info["reason"] = str(exc)[:160]
        return info


def promote(title: str, candidate: str, apply: bool, *,
            original: str = "", work: str = "",
            allow_overwrite: bool = False, dest_dir: str = "") -> dict:
    """검증 통과분을 최종 납품 폴더(I:\\completesong)로 원자적 승격.

    - 기존 납품본이 있을 때 오디오 스트림 MD5가 동일하면(태그만 차이) 덮어쓰지 않고 유지.
    - 기존 납품본과 오디오가 다르면 allow_overwrite=True(사용자 확인)일 때만 백업 후 교체.
    - 승격 직후 staging 태그 보호 보충 → audio MD5 검증 → rr_verify 재검증.
    - 하나라도 실패하면 백업에서 즉시 롤백(또는 신규 파일 삭제)하고 promoted=False 반환.
    - staging 원본(candidate)은 삭제하지 않는다(전역 규칙).
    """
    dest_root = dest_dir or D.LEGACY_COMPLETE
    target = os.path.join(dest_root, FC.safe_title(title) + ".mp3")
    same_path = os.path.normcase(os.path.abspath(target)) == os.path.normcase(os.path.abspath(candidate))
    if same_path:
        return {"promoted": False, "reason": "이미 납품 경로", "target": target}

    existed = os.path.exists(target)
    if existed:
        cand_md5 = VR.audio_md5(candidate)
        tgt_md5 = VR.audio_md5(target)
        if cand_md5 and tgt_md5 and cand_md5 == tgt_md5 and not allow_overwrite:
            return {"promoted": False, "audio_identical": True,
                    "reason": "기존 납품본과 오디오 스트림 MD5 동일 — 덮어쓰기 생략",
                    "target": target, "audio_md5": tgt_md5}
        if not allow_overwrite:
            return {"promoted": False, "overwrite_blocked": True,
                    "reason": "기존 납품본과 오디오 상이 — 사용자 확인(--overwrite) 필요",
                    "target": target}

    if not apply:
        return {"promoted": False, "would_overwrite": existed,
                "reason": "DRY-RUN(승격은 --apply)", "target": target}

    backup = ""
    try:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if existed:
            backup = os.path.join(D.LEGACY_COMPLETE, "_bak",
                                  "%s_before_gate_%s.mp3" % (FC.safe_title(title), stamp))
            os.makedirs(os.path.dirname(backup), exist_ok=True)
            shutil.copy2(target, backup)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(candidate, target)

        ctx = VR.resolve_song_context(title, final_path=target, original=original, work=work)
        tag_info = _sync_missing_tags_from_backup(
            backup, target, title, ctx.get("language_hint", "auto")) if backup else {
                "kept_candidate_tags": True, "supplemented": []}

        cand_md5 = VR.audio_md5(candidate)
        tgt_md5 = VR.audio_md5(target)
        md5_ok = bool(cand_md5 and tgt_md5 and cand_md5 == tgt_md5)

        out = RV.check(title, work=ctx.get("work", ""), dest=dest_root,
                       original=ctx.get("original", ""), final_path=target)
        verify = {"ok": bool(out.get("ok")), "audio_md5_ok": md5_ok,
                  "items": [(x[0], x[1], x[2]) for x in (out.get("items") or [])]}
        if not (verify["ok"] and md5_ok):
            if backup and os.path.exists(backup):
                shutil.copy2(backup, target)
            elif not existed and os.path.exists(target):
                os.remove(target)
            return {"promoted": False, "rolled_back": True, "target": target,
                    "backup": backup, "verify": verify,
                    "reason": "승격 후 rr_verify 또는 MD5 검증 실패로 롤백"}

        return {"promoted": True, "target": target, "backup": backup,
                "tags": tag_info, "audio_md5": tgt_md5, "verify": verify,
                "candidate_kept": os.path.abspath(candidate)}
    except Exception as exc:
        if backup and os.path.exists(backup):
            try:
                shutil.copy2(backup, target)
            except Exception:
                pass
        elif not existed and os.path.exists(target):
            try:
                os.remove(target)
            except Exception:
                pass
        return {"promoted": False, "rolled_back": True, "error": str(exc), "target": target}


def process_item(item: dict, sources: dict, apply: bool, dispatch: bool,
                 promote_only: bool = False, allow_overwrite: bool = False) -> dict:
    title = item["title"]
    final = find_final_path(title, item["path"])
    ctx = VR.resolve_song_context(title, final_path=final, work="")
    original = ctx.get("original") or discover_source(title, sources)
    work = ctx.get("work") or ""
    result = {"title": title, "final": final, "original": original, "work": work,
              "origin": item.get("origin"), "status": "fail", "created": now()}
    try:
        if not original or not os.path.exists(original):
            result["reason"] = "원곡 매핑 없음(애매한 항목은 승격하지 않음)"
            return result
        out_dir = os.path.join(OUT_ROOT, FC.safe_title(title))
        os.makedirs(out_dir, exist_ok=True)

        def _evaluate_once() -> dict:
            cmp = run_compare(title, final, original, out_dir)
            if not cmp.get("ok"):
                return {"ok": False, "reason": "final_compare 실패", "compare": cmp}

            # Gate 1: 실오디오 형태/크로마/길이 검증을 compare 직후 반드시 선행 실행
            fc = FF.check_one(title, cmp["path"], final_override=final, orig_override=original)
            if apply:
                FF.upsert_record(fc)

            # Gate 2: triage는 반드시 실오디오 form_check 결과를 반영해 분류
            triage = FT.triage(cmp["report"], fc)
            triage["title"] = title
            triage["source_digest"] = FM.compare_digest(cmp["path"], cmp["report"])
            triage_path = os.path.join(out_dir, FC.safe_title(title) + "_triage.json")
            jdump(triage_path, triage)
            counts = {k: len(triage.get(k, [])) for k in
                      ("confirmed", "intentional", "comparison_mismatch")}
            mf = bool((triage.get("master_form_mismatch") or {}).get("detected"))
            gm = bool((triage.get("global_mismatch") or {}).get("detected"))

            # Gate 3: final_manager 단일 곡 재실행 (stale 보고 의존 제거)
            FM.run(OUT_ROOT, title, cmp["path"], True, apply)
            if apply:
                mgr = jload(VR.MANAGER_REPORT_PATH, {}) or {}
                decision = next((d for d in (mgr.get("decisions") or [])
                                 if d.get("title") == title), None)
            else:
                col = FM.collect_one(cmp["path"], deep=True, write=False)
                if col and not col.get("error"):
                    fl = FM.flagged_keys([col])
                    f_keys = sorted(k for (s, k) in fl if s == title)
                    if gm:
                        st_m, why_m = "blocked", "global_mismatch"
                    elif title in FM.USER_HOLD:
                        st_m, why_m = "user_hold", "사용자 청취 확정(현상 유지)"
                    elif col.get("needs_stem"):
                        st_m, why_m = "hold", "needs_stem: " + ",".join(col["needs_stem"])
                    elif mf:
                        ab = FM.master_ab(title)
                        st_m = "hold" if ab.get("decision") == "keep" else ("fix" if ab.get("decision") == "adopt" else "review")
                        why_m = "master_form_mismatch"
                    elif f_keys:
                        st_m, why_m = "fix", "상대 이상: " + ",".join(f_keys)
                    elif fc.get("mapping_ok") and (col.get("baseline_distance") is None or float(col["distance"]) <= float(col["baseline_distance"]) + 1e-6):
                        st_m, why_m = "pass", "재검증 pass"
                    else:
                        st_m, why_m = "review", "추가 검토 필요"
                    decision = {"status": st_m, "why": why_m, "flagged": f_keys,
                                "final_sha256": VR.sha256_file(final)}
                else:
                    decision = {"status": "fail", "why": "collect_one 실패"}

            mgr_status = str((decision or {}).get("status") or "")
            cur_sha = VR.sha256_file(final)
            sha_ok = (not (decision or {}).get("final_sha256")) or (decision.get("final_sha256") == cur_sha)
            mgr_ok = (mgr_status == "pass") and sha_ok

            # Gate 4: rr_verify 8항목 (음량 예외·구조 크로마·가사 언어 포함)
            rr = RV.check(title, work=work, dest=os.path.dirname(os.path.abspath(final)),
                          original=original, final_path=final)
            rr_ok = bool(rr.get("ok"))

            # Gate 5 & 6: 제외/현상유지 및 비악화
            held = (title in held_titles()) or ctx.get("is_user_hold", False)
            base_d = FM.baseline_distance(title)
            non_worsening = (base_d is None) or (float(cmp["distance"]) <= float(base_d) + 1e-6)

            passed = bool(
                cmp.get("distance") is not None
                and fc.get("mapping_ok")
                and not gm and not mf
                and mgr_ok
                and rr_ok
                and non_worsening
                and not held
            )
            return {
                "ok": True, "cmp": cmp, "fc": fc, "triage": triage, "triage_path": triage_path,
                "counts": counts, "gm": gm, "mf": mf, "decision": decision,
                "mgr_status": mgr_status, "mgr_ok": mgr_ok, "rr": rr, "rr_ok": rr_ok,
                "held": held, "non_worsening": non_worsening, "passed": passed,
            }

        ev = _evaluate_once()
        result["compare"] = {k: v for k, v in ev.get("cmp", {}).items() if k != "report"}
        if not ev.get("ok"):
            result["reason"] = ev.get("reason", "final_compare 실패")
            return result

        result["form_check"] = {k: ev["fc"].get(k) for k in (
            "mapping_ok", "dur_delta", "lag_measured", "chroma_mean", "chroma_p05", "reason")}
        result["triage"] = {"path": ev["triage_path"], "counts": ev["counts"],
                            "global_mismatch": ev["gm"], "master_form_mismatch": ev["mf"]}
        result["manager"] = {"status": ev["mgr_status"], "why": (ev["decision"] or {}).get("why"),
                             "ok": ev["mgr_ok"]}
        result["rr_verify"] = {"ok": ev["rr_ok"],
                               "failed_items": [x[0] for x in ev["rr"].get("items", []) if not x[1]]}
        result["held"] = ev["held"]
        result["global_mismatch"] = ev["gm"]
        result["passed"] = ev["passed"]

        if not ev["passed"]:
            if not promote_only:
                res = run_resolve(ev["triage_path"], title, original, work, final, apply, dispatch)
                result["resolve"] = res
                if not res.get("ok"):
                    result["status"] = "fail"
                    result["reason"] = "final_resolve 실패(다음 곡 계속)"
                    return result
                if apply:
                    ev = _evaluate_once()
                    result["passed"] = bool(ev.get("ok") and ev.get("passed"))
                    result["rr_verify"] = {
                        "ok": bool(ev.get("rr_ok")),
                        "failed_items": [x[0] for x in (ev.get("rr") or {}).get("items", []) if not x[1]],
                    }
            else:
                result["resolve"] = {"ok": True, "skipped": "promote-only(수정 없음)"}

        if not result["passed"]:
            if ev["gm"] or ev["mgr_status"] == "blocked":
                result["status"] = "blocked"
            elif ev["held"] or ev["mgr_status"] in ("hold", "user_hold"):
                result["status"] = "hold"
            else:
                result["status"] = "resolve"
            why_parts = []
            if not ev["fc"].get("mapping_ok"):
                why_parts.append("form_check:" + str(ev["fc"].get("reason", "")))
            if not ev["mgr_ok"]:
                why_parts.append("manager=%s(%s)" % (ev["mgr_status"], (ev["decision"] or {}).get("why", "")))
            if not ev["rr_ok"]:
                why_parts.append("rr_verify NG=" + ",".join(result["rr_verify"]["failed_items"]))
            if ev["held"]:
                why_parts.append("보류/제외 곡")
            result["reason"] = " / ".join(why_parts) or "승격 조건 미충족"
            result["promotion"] = {"promoted": False, "reason": "승격 차단: " + result["reason"]}
            return result

        result["status"] = "pass"
        result["promotion"] = promote(
            title, final, apply, original=original, work=work,
            allow_overwrite=allow_overwrite,
            dest_dir=(os.path.join(D.LEGACY_COMPLETE, "라이브")
                      if "라이브" in title else ""),
        )
        if result["promotion"].get("promoted"):
            result["status"] = "promoted"
        elif result["promotion"].get("rolled_back"):
            result["status"] = "fail"
            result["reason"] = result["promotion"].get("reason", "승격 후 검증 실패 롤백")
        elif result["promotion"].get("overwrite_blocked"):
            result["status"] = "hold"
            result["reason"] = result["promotion"].get("reason", "기존 납품본 덮어쓰기 확인 필요")
    except Exception as exc:
        result["status"] = "fail"
        result["reason"] = str(exc)
    return result


def make_prompt(results: list[dict], dispatch_items: list[dict]) -> str:
    bad = [r for r in results if r.get("status") == "fail"]
    todo = [r for r in results if r.get("status") in ("resolve", "promoted")]
    lines = ["OpenCode 전용 프롬프트(자동 전송 금지 — 사람이 확인 후 사용):",
             "다음 완성본을 검토하고 필요한 처방만 승인된 범위에서 적용해 줘.",
             "  검토=%d건 / 실패=%d건 / 처방·승격=%d건" % (len(results), len(bad), len(todo))]
    for r in bad:
        lines.append("  - 실패: %s — %s" % (r.get("title"), r.get("reason", "")))
    for r in todo[:10]:
        lines.append("  - %s: %s" % (r.get("title"), r.get("status")))
    lines.append("  참조: _fix_dispatch.json / _final_gate_result.json")
    if dispatch_items:
        first = dispatch_items[0]
        lines.append("  Big-Pickle: _fix_dispatch.json 의 `%s` 항목을 확인할 것." %
                     (first.get("title") or first.get("skill") or ""))
    return "\n".join(lines)


def cycle(state: dict, sources: dict, args, seeded: list[str], limit: int = 0) -> list[dict]:
    queue = detect_new(state, seeded, getattr(args, "include_old", False),
                       force=getattr(args, "force_all", False))
    results: list[dict] = []
    for item in queue:
        if limit and len(results) >= limit:
            print("[제한] --limit %d 건만 처리하고 이번 라운드 중단" % limit)
            break
        r = process_item(item, sources, args.apply, args.dispatch,
                         getattr(args, "promote_only", False),
                         getattr(args, "overwrite", False))
        results.append(r)
        print("[처리] %-22s %-8s %s" %
              (r["title"], r["status"], r.get("reason") or
               ("거리=%s" % r.get("compare", {}).get("distance", "-"))))
        key = os.path.normcase(item["path"])
        if r["status"] == "fail":
            # 동일 파일·동일 사유 fail은 3회까지만 재시도한다(전역 규칙: 무한 재시도 금지).
            # 3회 되면 seen에 blocked로 기록해 데몬이 같은 사유를 수천 번 반복하지 않게 한다.
            # 파일이 바뀌면 카운트를 초기화해 새 매핑/새 산출물은 다시 검토한다.
            reason = str(r.get("reason") or "fail")
            fails = state["final_gate"].setdefault("fail_counts", {})
            prev = fails.get(key) or {}
            fp_same = (prev.get("size") == item["size"] and
                       prev.get("mtime") == item["mtime"] and
                       prev.get("sha256") == item["sha256"])
            count = (int(prev.get("count") or 0) + 1) if (
                fp_same and prev.get("reason") == reason) else 1
            fails[key] = {"path": item["path"], "title": r["title"], "reason": reason,
                          "size": item["size"], "mtime": item["mtime"],
                          "sha256": item["sha256"], "count": count, "checked": now()}
            if count >= 3:
                state["final_gate"]["seen"][key] = {
                    "path": item["path"], "size": item["size"],
                    "mtime": item["mtime"], "sha256": item["sha256"],
                    "checked": now(), "status": "blocked", "reason": reason,
                    "count": count}
                print("[차단] %-22s 동일 fail %d회 — 재검토 중단(사유: %s)" %
                      (r["title"], count, reason))
        elif args.apply or getattr(args, "track_seen", False):
            # daemon(--track-seen)에서는 dry-run이어도 seen을 갱신해 같은 파일을
            # 30초마다 재검토하지 않는다.
            state["final_gate"].setdefault("fail_counts", {}).pop(key, None)
            state["final_gate"]["seen"][key] = {
                "path": item["path"], "size": item["size"],
                "mtime": item["mtime"], "sha256": item["sha256"],
                "checked": now(), "status": r["status"]}
    state["final_gate"]["last_check"] = now()
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--once", action="store_true", help="한 번만 검사하고 종료")
    ap.add_argument("--interval", type=float, default=30.0, help="폴링 간격(초, 기본 30)")
    ap.add_argument("--apply", action="store_true", help="승격/교체/큐등록 실제 수행")
    ap.add_argument("--dry-run", action="store_true", help="기본값. 분석만, 납품본 변경 없음")
    ap.add_argument("--dispatch", action="store_true",
                    help="_fix_dispatch.json 갱신 + OpenCode 전달 프롬프트 기록(외부 전송 없음)")
    ap.add_argument("--seed-completesong", action="store_true",
                    help="D.LEGACY_COMPLETE 루트 mp3만 _old로 이동/대기열 앞 등록 "
                         "(_bak 제외, 진행 중 4곡 본편 제외·복귀)")
    ap.add_argument("--include-old", action="store_true",
                    help="_old까지 감시(기본은 D.resolve()의 신규/변경 파일만)")
    ap.add_argument("--track-seen", action="store_true",
                    help="dry-run 데몬에서도 처리 완료 파일을 seen에 기록(무한 재검토 방지). "
                         "동일 사유 fail은 3회 후 blocked 처리")
    ap.add_argument("--promote-only", action="store_true",
                    help="수정(resolve) 없이 검열자 pass 곡만 납품 폴더로 승격")
    ap.add_argument("--overwrite", action="store_true",
                    help="기존 납품본과 오디오가 다를 때 사용자 확인 후 덮어쓰기 허용")
    ap.add_argument("--limit", type=int, default=0, help="한 라운드 최대 처리 건수(0=무제한)")
    ap.add_argument("--force-all", action="store_true",
                    help="seen 지문이 같은 파일도 전부 재검증(전수 스윕)")
    args = ap.parse_args(argv)

    try:
        import mutagen  # noqa: F401
    except Exception:
        print("[오류] mutagen 미설치 - rr_verify id3/lyrics_sanity가 항상 FAIL합니다. "
              "pip install mutagen 후 재실행하세요.")
        return 2

    state = state_load()
    # 진행 중 4곡 제외 목록과 이유는 상태 파일에 남긴다(메타데이터만, 납품본 변경 아님).
    state["final_gate"]["excluded_from_move"] = excluded_state_entries()
    seeded: list[str] = []
    if args.seed_completesong:
        for rec in seed_legacy(args.apply):
            if rec["action"] == "move" and (rec["moved"] or not args.apply):
                seeded.append(rec["src"] if not args.apply else rec["dst"])
        jdump(MONITOR, state)  # dry-run에서도 제외 목록 기록

    sources = source_map()
    print("[게이트] 감시=%s / 원곡매핑=%d건 / 간격=%.0fs / 모드=%s" %
          (D.resolve(), len(sources), args.interval,
           "APPLY" if args.apply else "DRY-RUN"))

    all_results: list[dict] = []
    rounds = 0
    try:
        while True:
            rounds += 1
            print("[라운드 %d] %s" % (rounds, now()))
            room = max(0, args.limit - len(all_results)) if args.limit else 0
            res = cycle(state, sources, args, seeded, room)
            all_results.extend(res)
            seeded = []
            # dry-run 폴링에서도 매 라운드 상태를 기록해야 한다. 기존엔
            # apply/dispatch일 때만 써서 다음 라운드가 _old 79건을 다시 검증했다.
            jdump(MONITOR, state)
            if args.apply or args.dispatch:
                jdump(RESULT, {"created": now(), "rounds": rounds,
                               "mode": "apply" if args.apply else "dry-run",
                               "results": all_results})
            if args.dispatch:
                generated = [
                    {"skill": r.get("title"), "reason": r.get("reason", ""),
                     "segments": [], "action": r.get("status"), "queue": "oc-prompt"}
                    for r in all_results if r.get("status") in ("resolve", "fail")]
                # 기존 코드 수정 없이 배선 변경만 제안한다(자동 수정 금지).
                manual = [
                    {"skill": "pipeline.py 경로 배선 변경 필요",
                     "reason": "mixing_toolkit/pipeline.py 43행·341행이 D.LEGACY_COMPLETE에 직접 저장",
                     "segments": [], "action": "수동 검토: D.resolve() 저장 경로로 배선 변경(자동 수정 금지)",
                     "queue": "manual-opencode"},
                    {"skill": "lyric_drop_scan.py 검증 경로 변경 필요",
                     "reason": "lyric_drop_scan.py 30행·134행이 D.LEGACY_COMPLETE/<제목>.mp3만 확인",
                     "segments": [], "action": "게이트가 찾은 실제 완성본 경로를 인자로 넘기도록 수동 배선(자동 수정 금지)",
                     "queue": "manual-opencode"},
                ]
                prev = jload(DISPATCH, {"items": []}) or {"items": []}
                items = list(prev.get("items") or [])
                keys = {(i.get("skill"), i.get("queue")) for i in items}
                for extra in generated + manual:
                    k = (extra.get("skill"), extra.get("queue"))
                    if k not in keys:
                        items.append(extra)
                        keys.add(k)
                dispatch_payload = {"title": "final_gate", "created": now(), "items": items}
                jdump(DISPATCH, dispatch_payload)
                state["final_gate"]["prompt"] = make_prompt(all_results, generated + manual)
                jdump(MONITOR, state)
            if not all_results:
                print("[대기] 새 완성본 없음.")
            if args.once:
                break
            time.sleep(max(1.0, args.interval))
    except KeyboardInterrupt:
        print("[중단] 사용자가 폴링을 중지했습니다.")

    fails = [r for r in all_results if r.get("status") == "fail"]
    print("[요약] 처리=%d / 성공=%d / 실패=%d / 라운드=%d" %
          (len(all_results), len(all_results) - len(fails), len(fails), rounds))
    for r in fails[:5]:
        print("  [FAIL] %s — %s" % (r.get("title"), r.get("reason", "")))
    if state["final_gate"].get("prompt"):
        print("[전달] OpenCode 프롬프트를 상태 파일에 기록했습니다(자동 전송 없음).")
    if not (args.apply or args.dispatch):
        print("[DRY-RUN] 승격/교체 없음. 기록하려면 --apply / --dispatch 사용.")
    return 0 if not fails else 2


if __name__ == "__main__":
    sys.exit(main())
