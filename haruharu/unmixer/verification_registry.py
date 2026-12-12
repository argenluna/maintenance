# -*- coding: utf-8 -*-
"""최종 검증 프로세스 단일 진실 원천 (정책·예외·매핑·지문·크로마 공용 모듈).

모든 검증 도구(final_compare / final_form_check / final_triage / final_performance /
final_provenance / final_manager / final_gate / final_reverify / final_audit /
rr_verify / verify_pipeline)가 이 모듈에서 동일한 정책·예외·경로·컨텍스트를 읽는다.

소유 범위:
  - `_verification_registry.json`: 승인 음량 예외, 사용자 현상유지, 이동 제외, 별칭,
    확정 곡 매핑, 공용 비교 루트, MAD/크로마 정책.
  - `_scoped_item_flags.json`: (곡, 항목) 단위 오판 면제/오픈 플래그.
  - 오디오 지문(SHA-256, ffmpeg 오디오 스트림 MD5), 포맷 검사, 청크 기반 크로마 유사도.
  - 모든 작업 폴더(`_*`)와 매니페스트를 통합한 추측 없는 컨텍스트 해석.
"""
from __future__ import annotations

import glob
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import delivery_config as D  # noqa: E402

SPEC_VERSION = "2.0"
KST = timezone(timedelta(hours=9))
FFMPEG = r"c:\ffmpeg\bin\ffmpeg.exe"
FFPROBE = r"c:\ffmpeg\bin\ffprobe.exe"

REGISTRY_PATH = os.path.join(HERE, "_verification_registry.json")
SCOPED_FLAGS_PATH = os.path.join(HERE, "_scoped_item_flags.json")
MASTER_AB_PATH = os.path.join(HERE, "_master_ab.json")
FORM_CHECK_PATH = os.path.join(HERE, "_final_form_check.json")
MANIFEST_PATH = os.path.join(HERE, "_delivery_manifest.txt")
SUMMARY_PATH = os.path.join(HERE, "_today_rr_summary.json")
MONITOR_PATH = os.path.join(HERE, "_rr_monitor_state.json")
MANAGER_REPORT_PATH = os.path.join(HERE, "_final_manager_report.json")
DISPATCH_PATH = os.path.join(HERE, "_fix_dispatch.json")
PROMPTS_PATH = os.path.join(HERE, "_manager_prompts.json")
OUT_ROOT = os.path.join(HERE, "_final_gate_out")

DEFAULT_COMPARE_ROOTS = [
    OUT_ROOT,
    r"Z:\opencode\verify_run",
    r"Z:\opencode\old_compare",
]

GENERIC_SOURCE_NAMES = {
    "key_shift.wav", "key_shift.mp3", "final.wav", "final.mp3",
    "b.wav", "m.wav", "b.mp3", "m.mp3", "s1.mp3", "s2.mp3",
    "반주.wav", "vocal.wav", "mastered.mp3",
}

HANGUL_RE = re.compile(r"[\uac00-\ud7a3]")
ALPHA_RE = re.compile(r"[A-Za-z]")


def now_kst() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


def safe_title(title: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "_", str(title)).strip() or "compare"


_JLOAD_CACHE: dict = {}


def jload(path: str, default=None):
    """(경로, mtime, 크기) 키 캐시. 작업 폴더 매니페스트 전수 스캔 비용을 줄인다.

    캐시 객체를 그대로 반환한다(deepcopy 없음) — 호출자는 반환값을 수정하지 말 것.
    load_registry의 setdefault는 멱등이라 캐시 객체에 적용돼도 안전하다.
    """
    if not path:
        return default
    try:
        st = os.stat(path)
    except Exception:
        return default
    key = (os.path.abspath(path), st.st_mtime_ns, st.st_size)
    hit = _JLOAD_CACHE.get(key)
    if hit is not None:
        return hit
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception:
        return default
    if len(_JLOAD_CACHE) > 512:
        _JLOAD_CACHE.clear()
    _JLOAD_CACHE[key] = data
    return data


def jdump(path: str, data) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp.%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    ap = os.path.abspath(path)
    for k in [k for k in _JLOAD_CACHE if k[0] == ap]:
        del _JLOAD_CACHE[k]


def load_registry() -> dict:
    data = jload(REGISTRY_PATH, {}) or {}
    if not isinstance(data, dict):
        data = {}
    data.setdefault("spec_version", SPEC_VERSION)
    data.setdefault("policy", {})
    data.setdefault("compare_roots", list(DEFAULT_COMPARE_ROOTS))
    data.setdefault("loudness_exceptions", {})
    data.setdefault("user_holds", {})
    data.setdefault("excluded_from_move", {})
    data.setdefault("title_aliases", {})
    data.setdefault("song_overrides", {})
    return data


def save_registry(data: dict) -> None:
    data["updated"] = datetime.now(KST).strftime("%Y-%m-%d")
    jdump(REGISTRY_PATH, data)


def get_policy() -> dict:
    p = dict(load_registry().get("policy") or {})
    p.setdefault("keep_staging_on_promote", True)
    p.setdefault("require_overwrite_confirm", True)
    p.setdefault("max_same_fail_retries", 3)
    p.setdefault("default_loudness", {
        "target_i": -9.0, "tol_i": 1.0,
        "max_tp": -0.5,
    })
    p.setdefault("chroma_thresholds", {"mean_min": 0.80, "p05_min": 0.55})
    p.setdefault("mad_noise_floor", 0.10)
    p.setdefault("systemic_median_cap", 0.40)
    p.setdefault("systemic_high_count", 4)
    p.setdefault("systemic_high_val", 0.50)
    return p


def get_compare_roots() -> list[str]:
    roots = load_registry().get("compare_roots") or DEFAULT_COMPARE_ROOTS
    out = []
    for r in roots:
        if r and r not in out:
            out.append(r)
    return out


def get_loudness_spec(title: str) -> dict:
    reg = load_registry()
    default = dict((reg.get("policy") or {}).get("default_loudness") or {})
    default.setdefault("target_i", -9.0)
    default.setdefault("tol_i", 1.0)
    default.setdefault("max_tp", -0.5)
    exc = (reg.get("loudness_exceptions") or {}).get(title)
    if isinstance(exc, dict):
        return {
            "target_i": float(exc.get("target_i", default["target_i"])),
            "tol_i": float(exc.get("tol_i", 0.5)),
            "max_tp": float(exc.get("max_tp", default["max_tp"])),
            "is_exception": True,
            "reason": str(exc.get("reason") or "승인된 곡별 음량 예외"),
            "approved_at": str(exc.get("approved_at") or ""),
            "source_doc": str(exc.get("source_doc") or ""),
        }
    return {
        "target_i": float(default["target_i"]),
        "tol_i": float(default["tol_i"]),
        "max_tp": float(default["max_tp"]),
        "is_exception": False,
        "reason": "기본 규격(-9 LUFS ±1 / TP ≤ -0.5)",
        "approved_at": "",
        "source_doc": "",
    }


def get_user_holds() -> dict[str, str]:
    raw = load_registry().get("user_holds") or {}
    if isinstance(raw, list):
        return {str(x): "사용자 청취 확정(현상 유지)" for x in raw}
    return {str(k): str(v) for k, v in raw.items()}


def get_excluded_from_move() -> dict[str, str]:
    raw = load_registry().get("excluded_from_move") or {}
    return {str(k): str(v) for k, v in raw.items()}


def get_title_aliases() -> dict[str, str]:
    raw = load_registry().get("title_aliases") or {}
    return {str(k): str(v) for k, v in raw.items()}


def get_song_overrides() -> dict[str, dict]:
    raw = load_registry().get("song_overrides") or {}
    return {str(k): dict(v) for k, v in raw.items() if isinstance(v, dict)}


def get_scoped_flags() -> tuple[set[tuple[str, str]], set[tuple[str, str]], list[dict]]:
    data = jload(SCOPED_FLAGS_PATH, {}) or {}
    entries = list(data.get("entries") or [])
    open_set: set[tuple[str, str]] = set()
    waived_set: set[tuple[str, str]] = set()
    for ent in entries:
        t, k, st = ent.get("title"), ent.get("key"), str(ent.get("status") or "")
        if not (t and k):
            continue
        if st == "open":
            open_set.add((str(t), str(k)))
        elif st == "waived":
            waived_set.add((str(t), str(k)))
    return open_set, waived_set, entries


# ------------------------------------------------------------------ fingerprints
def sha256_file(path: str) -> str:
    if not path or not os.path.exists(path):
        return ""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def audio_md5(path: str) -> str:
    """디코드된 오디오 스트림만의 MD5(ID3 태그/커버 변경과 무관하게 오디오 동일성 판정)."""
    if not path or not os.path.exists(path):
        return ""
    exe = FFMPEG if os.path.exists(FFMPEG) else "ffmpeg"
    try:
        r = subprocess.run(
            [exe, "-v", "error", "-i", path, "-map", "0:a", "-f", "md5", "-"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=180,
        )
        out = (r.stdout or "").strip()
        if out.startswith("MD5="):
            return out.split("=", 1)[1].strip()
        return out
    except Exception:
        return ""


def file_fingerprint(path: str) -> dict:
    if not path or not os.path.exists(path):
        return {"path": os.path.abspath(path) if path else "", "exists": False,
                "size": 0, "mtime": 0.0, "sha256": ""}
    st = os.stat(path)
    return {
        "path": os.path.abspath(path),
        "exists": True,
        "size": int(st.st_size),
        "mtime": round(float(st.st_mtime), 3),
        "sha256": sha256_file(path),
    }


def audio_format_info(path: str) -> dict:
    """mp3/wav 기본 포맷(sr, channels, duration, bitrate_kbps, codec)."""
    info = {"exists": False, "sr": 0, "channels": 0, "duration": 0.0,
            "bitrate_kbps": 0, "codec": "", "size": 0}
    if not path or not os.path.exists(path):
        return info
    info["exists"] = True
    info["size"] = int(os.path.getsize(path))
    try:
        import soundfile as sf
        si = sf.info(path)
        info["sr"] = int(si.samplerate)
        info["channels"] = int(si.channels)
        info["duration"] = round(float(si.duration), 3)
    except Exception:
        pass
    exe = FFPROBE if os.path.exists(FFPROBE) else "ffprobe"
    try:
        r = subprocess.run(
            [exe, "-v", "error", "-select_streams", "a:0",
             "-show_entries", "stream=codec_name,sample_rate,channels,bit_rate,duration",
             "-of", "json", path],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30,
        )
        if r.returncode == 0 and r.stdout.strip():
            streams = (json.loads(r.stdout) or {}).get("streams") or []
            if streams:
                s0 = streams[0]
                info["codec"] = str(s0.get("codec_name") or "")
                if s0.get("sample_rate"):
                    info["sr"] = int(s0["sample_rate"])
                if s0.get("channels"):
                    info["channels"] = int(s0["channels"])
                if s0.get("bit_rate"):
                    info["bitrate_kbps"] = int(round(float(s0["bit_rate"]) / 1000.0))
                if s0.get("duration") and not info["duration"]:
                    info["duration"] = round(float(s0["duration"]), 3)
    except Exception:
        pass
    return info


# ------------------------------------------------------------------ mapping
def _score_pair(a: str, b: str) -> float:
    try:
        import build_delivery_manifest as B
        return float(B.score_pair(a, b))
    except Exception:
        sa, sb = set(str(a).lower()), set(str(b).lower())
        return len(sa & sb) / max(len(sa | sb), 1)


def _manifest_entries() -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not os.path.exists(MANIFEST_PATH):
        return out
    try:
        with open(MANIFEST_PATH, encoding="utf-8-sig") as fh:
            for line in fh:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                parts = [x.strip() for x in s.split("|")]
                if len(parts) >= 2:
                    out[parts[0]] = {
                        "original": parts[1],
                        "final": parts[2] if len(parts) >= 3 else "",
                        "work": parts[3] if len(parts) >= 4 else "",
                    }
    except Exception:
        pass
    return out


_WORK_DIRS_CACHE = {"at": 0.0, "dirs": []}


def _all_work_dirs() -> list[str]:
    """unmixer 하위 레거시 폴더뿐 아니라 bam 작업 폴더까지 탐색 (60초 TTL 캐시).

    종전에는 HERE(unmixer) 하위만 뒤져 bam/BUS_manifest 곡들의
    매핑이 실패했다 (2026-12-12 감사에서 확인). resolve가 호출마다
    전수 glob을 하면 느려 TTL 캐시를 둔다.
    """
    now = datetime.now(timezone.utc).timestamp()
    if _WORK_DIRS_CACHE["dirs"] and now - _WORK_DIRS_CACHE["at"] < 60:
        return list(_WORK_DIRS_CACHE["dirs"])
    found: set[str] = set()
    roots = [HERE, os.path.normpath(os.path.join(HERE, "..", "bam"))]
    for pat in ("BUS_manifest.json", "auto_chain_report.json"):
        for root in roots:
            for p in glob.glob(os.path.join(root, "*", pat)):
                d = os.path.dirname(p)
                base = os.path.basename(d)
                if base in ("_final_recheck", "_final_gate_out", "_provenance", "_calibration"):
                    continue
                found.add(d)
    out = sorted(found)
    _WORK_DIRS_CACHE.update(at=now, dirs=out)
    return list(out)


def find_work_dir(title: str, original: str = "") -> tuple[str, str]:
    """곡에 해당하는 작업 폴더와 매칭 근거를 찾는다(추측 금지).

    반환: (절대 경로 또는 "", matched_via 설명)
    """
    overrides = get_song_overrides()
    ov = overrides.get(title) or {}
    if ov.get("work"):
        w = ov["work"] if os.path.isabs(ov["work"]) else os.path.join(HERE, ov["work"])
        if os.path.isdir(w):
            return os.path.abspath(w), "registry.song_overrides"

    man = _manifest_entries().get(title) or {}
    if man.get("work"):
        w = man["work"] if os.path.isabs(man["work"]) else os.path.join(HERE, man["work"])
        if os.path.isdir(w):
            return os.path.abspath(w), "_delivery_manifest.txt"

    # summary jobs
    summ = jload(SUMMARY_PATH, {}) or {}
    for j in summ.get("jobs") or []:
        if j.get("name") == title and j.get("work"):
            w = j["work"] if os.path.isabs(j["work"]) else os.path.join(HERE, j["work"])
            if os.path.isdir(w):
                return os.path.abspath(w), "_today_rr_summary.json"

    aliases = get_title_aliases()
    rev_aliases = {v: k for k, v in aliases.items()}
    names = [title]
    if title in aliases:
        names.append(aliases[title])
    if title in rev_aliases:
        names.append(rev_aliases[title])
    # 라이브 접미사 변형(다섯째 손가락 (라이브 org) 등)은 원곡명이 같은 작업 폴더를 찾는다
    stripped = re.sub(r"\s*\(라이브[^)]*\)\s*$", "", title).strip()
    if stripped and stripped not in names:
        names.append(stripped)

    # 1) 모든 작업 폴더의 auto_chain_report.song 정확/고유사도 매칭 (최신 우선)
    best_w, best_s, best_mt, best_via = "", 0.0, -1.0, ""
    for d in _all_work_dirs():
        rp = os.path.join(d, "auto_chain_report.json")
        if os.path.exists(rp):
            rep = jload(rp, {}) or {}
            cand = str(rep.get("song") or "")
            if cand:
                s = max(_score_pair(n, cand) for n in names)
                mt = os.path.getmtime(rp)
                if s >= 0.85 and (s > best_s + 1e-6 or (abs(s - best_s) <= 1e-6 and mt > best_mt)):
                    best_w, best_s, best_mt = d, s, mt
                    best_via = "auto_chain_report.song(%s)" % cand
    if best_w:
        return os.path.abspath(best_w), best_via

    # 2) BUS_manifest.input 경로 정확 일치(원곡을 이미 아는 경우)
    if original:
        norm_o = os.path.normcase(os.path.abspath(original))
        for d in _all_work_dirs():
            mp = os.path.join(d, "BUS_manifest.json")
            if not os.path.exists(mp):
                continue
            inp = str((jload(mp, {}) or {}).get("input") or "")
            if inp and os.path.normcase(os.path.abspath(inp)) == norm_o:
                return os.path.abspath(d), "BUS_manifest.input(exact)"

    # 3) BUS_manifest.input 파일명 고유사도 매칭
    best_w, best_s, best_mt, best_via = "", 0.0, -1.0, ""
    for d in _all_work_dirs():
        mp = os.path.join(d, "BUS_manifest.json")
        if not os.path.exists(mp):
            continue
        inp = str((jload(mp, {}) or {}).get("input") or "")
        base = os.path.basename(inp)
        if not base or base.lower() in GENERIC_SOURCE_NAMES:
            continue
        s = max(_score_pair(n, base) for n in names)
        mt = os.path.getmtime(mp)
        if s >= 0.85 and (s > best_s + 1e-6 or (abs(s - best_s) <= 1e-6 and mt > best_mt)):
            best_w, best_s, best_mt = d, s, mt
            best_via = "BUS_manifest.input(%s)" % base
    if best_w:
        return os.path.abspath(best_w), best_via

    # 4) 기존 provenance 기록
    prov = jload(os.path.join(HERE, "_provenance", safe_title(title) + "_provenance.json"), {}) or {}
    pw = str(prov.get("work_dir") or "")
    if pw:
        w = pw if os.path.isabs(pw) else os.path.join(HERE, pw)
        if os.path.isdir(w):
            return os.path.abspath(w), "_provenance"

    return "", ""


def find_original(title: str, work: str = "", extra_sources: dict[str, str] | None = None) -> tuple[str, str]:
    """곡에 해당하는 원곡 경로와 매칭 근거를 찾는다(추측 금지)."""
    overrides = get_song_overrides()
    ov = overrides.get(title) or {}
    if ov.get("original") and os.path.exists(ov["original"]):
        return os.path.abspath(ov["original"]), "registry.song_overrides"

    if extra_sources and extra_sources.get(title) and os.path.exists(extra_sources[title]):
        return os.path.abspath(extra_sources[title]), "extra_sources"

    man = _manifest_entries().get(title) or {}
    if man.get("original") and os.path.exists(man["original"]):
        return os.path.abspath(man["original"]), "_delivery_manifest.txt"

    # 실오디오 형태검증으로 이미 mapping_ok 확정된 원곡
    fc = jload(FORM_CHECK_PATH, {}) or {}
    for rec in fc.get("items") or []:
        if rec.get("title") == title and rec.get("mapping_ok"):
            orig = str(rec.get("original") or "")
            if orig and os.path.exists(orig):
                return os.path.abspath(orig), "_final_form_check(mapping_ok)"

    # work/BUS_manifest.json의 input (단 KEY_SHIFT.wav 같은 중간 파일 제외)
    if work:
        w = work if os.path.isabs(work) else os.path.join(HERE, work)
        mp = os.path.join(w, "BUS_manifest.json")
        if os.path.exists(mp):
            inp = str((jload(mp, {}) or {}).get("input") or "")
            if inp and os.path.exists(inp) and os.path.basename(inp).lower() not in GENERIC_SOURCE_NAMES:
                return os.path.abspath(inp), "work/BUS_manifest.input"

    # _missing_src
    fetched = os.path.join(HERE, "_missing_src", title + ".mp3")
    if os.path.exists(fetched):
        return os.path.abspath(fetched), "_missing_src"

    # 모든 작업 폴더의 BUS_manifest.input (고유사도)
    best, best_s = "", 0.0
    for d in _all_work_dirs():
        mp = os.path.join(d, "BUS_manifest.json")
        inp = str((jload(mp, {}) or {}).get("input") or "")
        if not inp or not os.path.exists(inp):
            continue
        if os.path.basename(inp).lower() in GENERIC_SOURCE_NAMES:
            continue
        s = _score_pair(title, os.path.basename(inp))
        if s > best_s:
            best, best_s = inp, s
    if best and best_s >= 0.85:
        return os.path.abspath(best), "BUS_manifest_scan(%.2f)" % best_s

    # build_delivery_manifest 소스 풀 (매우 엄격: >= 0.92)
    try:
        import build_delivery_manifest as B
        best, best_s = "", 0.0
        for cand, _pri in B.collect_source_pool():
            s = B.score_pair(title, os.path.basename(cand))
            if s > best_s:
                best, best_s = cand, s
        if best and best_s >= 0.92:
            return os.path.abspath(best), "source_pool(%.2f)" % best_s
    except Exception:
        pass
    return "", ""


def resolve_song_context(title: str, final_path: str = "", original: str = "",
                         work: str = "") -> dict:
    """검증 체인 전체가 공유하는 단일 곡 컨텍스트."""
    w = work
    w_via = "explicit" if w else ""
    if w and not os.path.isabs(w):
        w = os.path.join(HERE, w)
    if not (w and os.path.isdir(w)):
        w, w_via = find_work_dir(title, original)

    orig = original
    o_via = "explicit" if orig else ""
    if not (orig and os.path.exists(orig)):
        orig, o_via = find_original(title, w)
        if orig and not w:
            w, w_via = find_work_dir(title, orig)

    fin = final_path
    if not (fin and os.path.exists(fin)):
        cands = [
            os.path.join(D.NEW_COMPLETE, title + ".mp3"),
            os.path.join(D.LEGACY_COMPLETE, title + ".mp3"),
            os.path.join(D.LEGACY_COMPLETE, "_old", title + ".mp3"),
        ]
        fin = next((p for p in cands if os.path.exists(p)), cands[0])
    fin = os.path.abspath(fin)

    holds = get_user_holds()
    excl = get_excluded_from_move()
    ov = get_song_overrides().get(title) or {}
    return {
        "title": title,
        "final": fin,
        "final_exists": os.path.exists(fin),
        "original": os.path.abspath(orig) if orig else "",
        "original_exists": bool(orig and os.path.exists(orig)),
        "original_via": o_via,
        "work": os.path.abspath(w) if w else "",
        "work_exists": bool(w and os.path.isdir(w)),
        "work_via": w_via,
        "loudness_spec": get_loudness_spec(title),
        "is_user_hold": title in holds,
        "user_hold_reason": holds.get(title, ""),
        "is_excluded_from_move": title in excl,
        "language_hint": str(ov.get("language") or ("ko" if HANGUL_RE.search(title) else "auto")),
    }


# ------------------------------------------------------------------ chroma (streaming)
def _chroma_matrix_from_mono(y: np.ndarray, sr: int, hop_sec: float = 0.5) -> np.ndarray:
    """모노 신호에서 12-bin STFT 크로마 행렬 (T, 12)을 메모리 안전하게 추출(전곡 FFT 금지)."""
    hop = max(512, int(round(sr * hop_sec)))
    nfft = 4096
    if len(y) < nfft:
        return np.zeros((0, 12), dtype=np.float64)
    win = np.hanning(nfft).astype(np.float64)
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    valid = (freqs >= 65.0) & (freqs <= 4200.0)
    f_idx = np.flatnonzero(valid)
    midi = 69.0 + 12.0 * np.log2(freqs[f_idx] / 440.0)
    pc = np.mod(np.round(midi).astype(int), 12)
    # 12 x K 투영 행렬 (한 번만 생성)
    proj = np.zeros((len(f_idx), 12), dtype=np.float64)
    proj[np.arange(len(f_idx)), pc] = 1.0

    nf = (len(y) - nfft) // hop + 1
    out = np.zeros((nf, 12), dtype=np.float64)
    # 64프레임 배치씩 처리해 피크 메모리 < 5MB 유지
    batch = 64
    for a in range(0, nf, batch):
        b = min(nf, a + batch)
        frames = np.stack([y[i * hop:i * hop + nfft] for i in range(a, b)], axis=0).astype(np.float64)
        spec = np.abs(np.fft.rfft(frames * win[None, :], axis=1))[:, f_idx] ** 2
        ch = spec @ proj
        norms = np.linalg.norm(ch, axis=1, keepdims=True)
        out[a:b] = ch / np.maximum(norms, 1e-12)
    return out


def _read_mono_resampled(path: str, sr: int = 22050, max_sec: float = 0.0) -> np.ndarray:
    import soundfile as sf
    from scipy.signal import resample_poly
    info = sf.info(path)
    src_sr = int(info.samplerate)
    total_frames = int(info.frames)
    if max_sec > 0:
        total_frames = min(total_frames, int(max_sec * src_sr))
    step = max(1, int(20.0 * src_sr))
    chunks = []
    pos = 0
    g = math.gcd(src_sr, sr)
    up, down = sr // g, src_sr // g
    while pos < total_frames:
        n = min(step, total_frames - pos)
        y, _ = sf.read(path, start=pos, frames=n, dtype="float32", always_2d=True)
        m = y.mean(axis=1)
        if src_sr != sr:
            m = resample_poly(m, up, down).astype(np.float32)
        chunks.append(m)
        pos += n
    return np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)


def chroma_similarity_arrays(orig_mono: np.ndarray, final_mono: np.ndarray,
                             sr: int = 22050, hop_sec: float = 0.5,
                             lag_sec: float = 0.0) -> dict:
    """이미 로드된 모노 배열 두 개의 프레임별 크로마 코사인 유사도.

    lag_sec > 0 이면 final[t + lag] ↔ orig[t].
    """
    shift = int(round(lag_sec * sr))
    if shift >= 0:
        a = orig_mono
        b = final_mono[shift:] if shift < len(final_mono) else np.zeros(0, dtype=np.float32)
    else:
        a = orig_mono[-shift:] if -shift < len(orig_mono) else np.zeros(0, dtype=np.float32)
        b = final_mono
    n = min(len(a), len(b))
    if n < 4096:
        return {"ok": False, "frames": 0, "mean": 0.0, "median": 0.0,
                "p05": 0.0, "min": 0.0, "below_06_pct": 100.0,
                "best_shift": 0, "best_shift_mean": 0.0}
    a, b = a[:n], b[:n]
    ca = _chroma_matrix_from_mono(a, sr, hop_sec)
    cb = _chroma_matrix_from_mono(b, sr, hop_sec)
    nf = min(len(ca), len(cb))
    if nf < 2:
        return {"ok": False, "frames": int(nf), "mean": 0.0, "median": 0.0,
                "p05": 0.0, "min": 0.0, "below_06_pct": 100.0,
                "best_shift": 0, "best_shift_mean": 0.0}
    ca, cb = ca[:nf], cb[:nf]
    # 무음 창 제외(양쪽 모두 노름이 거의 0인 구간)
    hop = max(512, int(round(sr * hop_sec)))
    ea = np.array([float(np.sqrt(np.mean(a[i * hop:i * hop + 4096] ** 2))) for i in range(nf)])
    thr = max(float(np.quantile(ea, 0.15)), 1e-4)
    active = ea >= thr
    if active.sum() < 2:
        active = np.ones(nf, dtype=bool)

    cos0 = np.sum(ca * cb, axis=1)[active]
    best_shift, best_mean = 0, float(np.mean(cos0))
    for s in range(1, 12):
        m = float(np.mean(np.sum(ca[active] * np.roll(cb[active], -s, axis=1), axis=1)))
        if m > best_mean:
            best_mean = m
            best_shift = s if s <= 6 else s - 12

    return {
        "ok": True,
        "frames": int(active.sum()),
        "total_frames": int(nf),
        "mean": round(float(np.mean(cos0)), 4),
        "median": round(float(np.median(cos0)), 4),
        "p05": round(float(np.percentile(cos0, 5)), 4),
        "min": round(float(np.min(cos0)), 4),
        "below_06_pct": round(float(np.mean(cos0 < 0.60) * 100.0), 2),
        "best_shift": int(best_shift),
        "best_shift_mean": round(float(best_mean), 4),
    }


def chroma_similarity(orig_path: str, final_path: str, sr: int = 22050,
                      hop_sec: float = 0.5, lag_sec: float = 0.0,
                      max_sec: float = 0.0) -> dict:
    """파일 경로 두 개의 크로마 코사인 유사도."""
    if not (orig_path and final_path and os.path.exists(orig_path) and os.path.exists(final_path)):
        return {"ok": False, "error": "파일 없음", "frames": 0, "mean": 0.0,
                "median": 0.0, "p05": 0.0, "min": 0.0, "below_06_pct": 100.0,
                "best_shift": 0, "best_shift_mean": 0.0}
    try:
        a = _read_mono_resampled(orig_path, sr, max_sec)
        b = _read_mono_resampled(final_path, sr, max_sec)
        return chroma_similarity_arrays(a, b, sr=sr, hop_sec=hop_sec, lag_sec=lag_sec)
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:200], "frames": 0, "mean": 0.0,
                "median": 0.0, "p05": 0.0, "min": 0.0, "below_06_pct": 100.0,
                "best_shift": 0, "best_shift_mean": 0.0}


def check_lyrics_sanity(mp3_path: str, title: str, language_hint: str = "auto") -> dict:
    """ID3 USLT::kor 본문의 실존·길이·언어 정합성을 검사한다(19차 영어 오매칭 차단)."""
    out = {
        "ok": False, "has_uslt": False, "chars": 0, "hangul_chars": 0,
        "alpha_chars": 0, "hangul_ratio": 0.0, "language_hint": language_hint,
        "matches_lyrics_cache": None, "detail": "",
    }
    if not (mp3_path and os.path.exists(mp3_path)):
        out["detail"] = "파일 없음"
        return out
    try:
        from mutagen.id3 import ID3
        tags = ID3(mp3_path)
    except Exception as exc:
        out["detail"] = "ID3 읽기 실패: %s" % exc
        return out

    uslt = tags.get("USLT::kor")
    if uslt is None:
        # 다른 언어 코드 USLT가 있는지 확인
        others = [k for k in tags.keys() if k.startswith("USLT")]
        out["detail"] = "USLT::kor 없음(기타=%s)" % others
        return out

    text = str(getattr(uslt, "text", uslt) or "").strip()
    out["has_uslt"] = True
    non_ws = re.sub(r"\s+", "", text)
    out["chars"] = len(non_ws)
    ko_n = len(HANGUL_RE.findall(non_ws))
    en_n = len(ALPHA_RE.findall(non_ws))
    out["hangul_chars"] = ko_n
    out["alpha_chars"] = en_n
    denom = max(ko_n + en_n, 1)
    out["hangul_ratio"] = round(ko_n / denom, 3)

    # _lyrics 캐시 파일과 교차 대조(있으면)
    cache_candidates = [
        os.path.join(HERE, "_lyrics", title.replace(" ", "_") + ".txt"),
        os.path.join(HERE, "_lyrics", title + ".txt"),
    ]
    for cp in cache_candidates:
        if os.path.exists(cp):
            try:
                ct = re.sub(r"\s+", "", open(cp, encoding="utf-8", errors="replace").read())
                if ct:
                    c_ko = len(HANGUL_RE.findall(ct))
                    # 캐시가 한글 곡인데 태그에 한글이 거의 없으면 오매칭!
                    out["matches_lyrics_cache"] = (c_ko >= 20 and ko_n >= 10) or (c_ko < 20)
            except Exception:
                pass
            break

    issues = []
    if out["chars"] < 20:
        issues.append("가사 본문 너무 짧음(%d자)" % out["chars"])
    # 한국어 제목이거나 language_hint=="ko"인데 한글이 거의 없으면 영어 동명곡 오매칭!
    expect_ko = (language_hint == "ko") or bool(HANGUL_RE.search(title))
    if expect_ko and ko_n < 15:
        issues.append("한국어 곡인데 USLT 한글 %d자(영문 %d자) — 동명 다른 곡 오매칭 의심" % (ko_n, en_n))
    if out["matches_lyrics_cache"] is False:
        issues.append("_lyrics 캐시는 한국어인데 mp3 USLT에 한글 누락")

    out["ok"] = len(issues) == 0
    out["detail"] = (
        "정상(chars=%d, 한글=%d, 영문=%d, 한글비=%.1f%%)" %
        (out["chars"], ko_n, en_n, out["hangul_ratio"] * 100.0)
        if out["ok"] else "; ".join(issues)
    )
    return out


if __name__ == "__main__":
    reg = load_registry()
    print("spec_version=%s overrides=%d exceptions=%d roots=%d" % (
        reg.get("spec_version"), len(reg.get("song_overrides", {})),
        len(reg.get("loudness_exceptions", {})), len(get_compare_roots())))
    for t in ("Baby Baby", "별 보러 가자", "스토커", "스물셋", "Fun Fun Shout"):
        ctx = resolve_song_context(t)
        print(" ", t, "orig=", bool(ctx["original_exists"]), "work=",
              os.path.basename(ctx["work"]) or "-", "lufs_exc=", ctx["loudness_spec"]["is_exception"])
    # 음량 예외 드리프트 감사: 예외 스펙과 현 파일 실측의 괴리 감지
    try:
        import master_unify_v3 as MU
        for t in sorted((reg.get("loudness_exceptions") or {}).keys()):
            cand = ""
            for root in (D.NEW_COMPLETE, D.LEGACY_COMPLETE,
                         os.path.join(D.LEGACY_COMPLETE, "라이브")):
                p = os.path.join(root, t + ".mp3")
                if os.path.exists(p):
                    cand = p
                    break
            if not cand:
                print(" DRIFT? %s 파일 없음(Becomp/completesong)" % t)
                continue
            lm = MU.measure(cand)
            spec = get_loudness_spec(t)
            ok = (abs(lm["I"] - spec["target_i"]) <= spec["tol_i"]
                  and lm["TP"] <= spec["max_tp"])
            print(" %s %s I=%.2f (target %.1f±%.1f) TP=%.2f" %
                  ("OK" if ok else "DRIFT", t, lm["I"], spec["target_i"],
                   spec["tol_i"], lm["TP"]))
    except Exception as e:
        print(" 드리프트 감사 실패:", e)
