# -*- coding: utf-8 -*-
"""라이브 보컬 RVC 변환 — f0_file(절대값) 주입 + 청크 크로스페이드.

사용 (Applio env):
  D:\\ApplioV3.2.9\\env\\python.exe live_convert.py <prep.wav> <f0.txt> <out.wav> [--chunk 20] [--pitch 0]

f0.txt는 live_prep.py가 만든 (t,f0) 10ms 격자이며, 값이 곧 최종 출력 음높이(Hz)다.
청크마다 f0_file을 청크 시작 기준으로 잘라 넣는다(EI_F0_MODE=abs).
"""
import sys
import os
import json
import argparse

sys.stdout.reconfigure(encoding="utf-8")
os.environ["EI_F0_MODE"] = "abs"

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import uniform_filter1d
from math import gcd

sys.path.insert(0, r"D:\ApplioV3.2.9")
from rvc.infer.infer import VoiceConverter  # noqa: E402

MODEL = r"D:\ApplioV3.2.9\rvc\models\pretraineds\custom\meguminV2d_e420.pth"
INDEX = (r"C:\Users\dal04\AppData\Roaming\Replay\com.replay.Replay\models"
         r"\meguminv2d_e420\added_IVF3146_Flat_nprobe_1_v2.index")
SR = 44100


def load_f0(path):
    a = np.loadtxt(path, delimiter=",", dtype=np.float64)
    return a[:, 0], a[:, 1]


def chunk_f0_file(t, f0, t0, t1, dst):
    m = (t >= t0 - 1e-9) & (t < t1 - 1e-9)
    tt = t[m] - t0
    vv = f0[m]
    with open(dst, "w", encoding="utf-8") as f:
        for a, b in zip(tt, vv):
            f.write("%.3f,%.3f\n" % (a, b))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prep")
    ap.add_argument("f0")
    ap.add_argument("out")
    ap.add_argument("--chunk", type=float, default=20.0)
    ap.add_argument("--xfade", type=float, default=1.0)
    ap.add_argument("--pitch", type=int, default=0)
    ap.add_argument("--index-rate", type=float, default=0.3)
    ap.add_argument("--protect", type=float, default=0.33)
    ap.add_argument("--work", default=None)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=0.0)
    a = ap.parse_args()

    # Applio는 상대경로 rvc\configs\... 를 열기 때문에 cwd 고정이 필요
    a.prep = os.path.abspath(a.prep)
    a.f0 = os.path.abspath(a.f0)
    a.out = os.path.abspath(a.out)
    a.work = os.path.abspath(a.work) if a.work else None
    os.chdir(r"D:\ApplioV3.2.9")

    work = a.work or os.path.join(os.path.dirname(os.path.abspath(a.out)), "_conv_tmp")
    os.makedirs(work, exist_ok=True)

    y, sr = sf.read(a.prep, dtype="float32", always_2d=True)
    y = y.mean(1)
    if sr != SR:
        y = resample_poly(y, SR // gcd(sr, SR), sr // gcd(sr, SR)).astype(np.float32)
    t, f0 = load_f0(a.f0)

    s0 = int(round(max(0.0, a.start) * SR))
    if a.dur > 0:
        y = y[s0:s0 + int(round(a.dur * SR))]
    else:
        y = y[s0:]
    base_t = s0 / float(SR)

    c = VoiceConverter()
    c.get_vc(MODEL, 0)

    # 활성 구간 기준 소스 RMS (청크 레벨 정합용)
    e = np.sqrt(uniform_filter1d(y ** 2, size=441, mode="nearest"))
    act = e > max(0.0025, np.percentile(e, 95) * 0.02)
    src_rms = float(np.sqrt((y[act] ** 2).mean())) if act.any() else float(np.sqrt((y ** 2).mean()))

    step = max(1, int((a.chunk - a.xfade) * SR))
    win = int(a.chunk * SR)
    n = len(y)
    out = np.zeros(n + 1, dtype=np.float64)
    wsum = np.zeros(n + 1, dtype=np.float64)
    xf = int(a.xfade * SR)
    rows = []
    i = 0
    while i < n:
        seg = y[i:i + win]
        if len(seg) < SR // 2:
            break
        t0 = base_t + i / SR
        t1 = t0 + len(seg) / SR
        f0f = os.path.join(work, "f0_%06d.txt" % i)
        chunk_f0_file(t, f0, t0, t1, f0f)
        inp = os.path.join(work, "in_%06d.wav" % i)
        sf.write(inp, seg, SR, subtype="FLOAT")
        raw = os.path.join(work, "out_%06d.wav" % i)
        c.convert_audio(audio_input_path=inp, audio_output_path=raw,
                        model_path=MODEL, index_path=INDEX,
                        pitch=a.pitch, f0_method="crepe",
                        index_rate=a.index_rate, volume_envelope=1,
                        protect=a.protect, hop_length=160,
                        embedder_model="contentvec", export_format="WAV",
                        f0_file=f0f)
        o, osr = sf.read(raw, dtype="float32", always_2d=True)
        o = o.mean(1)
        if osr != SR:
            g = gcd(osr, SR)
            o = resample_poly(o, SR // g, osr // g).astype(np.float32)
        # 청크 레벨 정합 (소스 활성 RMS 대비)
        eo = np.sqrt(uniform_filter1d(o ** 2, size=441, mode="nearest"))
        ao = eo > max(0.0025, np.percentile(eo, 95) * 0.02)
        if ao.any():
            ro = float(np.sqrt((o[ao] ** 2).mean()))
            g = min(4.0, max(0.25, src_rms / max(ro, 1e-6)))
            o = o * g
        else:
            g = 0.0
        rows.append({"t0": round(t0, 2), "t1": round(t1, 2), "gain": round(g, 3),
                     "rms": round(float(np.sqrt((o ** 2).mean())), 4)})
        w = np.ones(len(o), dtype=np.float64)
        if xf > 0 and len(o) > 2 * xf:
            w[:xf] = np.linspace(0, 1, xf)
            w[-xf:] = np.linspace(1, 0, xf)
        s = min(i, len(out))
        e2 = min(s + len(o), len(out))
        out[s:e2] += o[:e2 - s] * w[:e2 - s]
        wsum[s:e2] += w[:e2 - s]
        for p in (f0f, inp, raw):
            try:
                os.remove(p)
            except OSError:
                pass
        i += step

    out = (out / np.maximum(wsum, 1e-6))[:n].astype(np.float32)

    # 무음 게이트: 소스 에너지 없는 구간은 무음화 (RVC 고스트 제거)
    # act는 샘플 단위 이동 RMS(10ms) 결과이므로 그대로 게이트로 쓴다.
    gate = uniform_filter1d(act.astype(np.float32), size=int(0.03 * SR), mode="nearest")
    if len(gate) < n:
        gate = np.pad(gate, (0, n - len(gate)), mode="edge")
    gate = gate[:n]
    out = out * gate
    peak = float(np.abs(out).max())
    q = {"chunks": rows, "peak_before_norm": peak,
         "rms_active": float(np.sqrt((out[gate > 0.5] ** 2).mean())) if (gate > 0.5).any() else 0}
    if peak > 0.98:
        out = out * (0.95 / peak)
        q["peak_scale"] = 0.95 / peak
    sf.write(a.out, np.stack([out, out], 1), SR, subtype="PCM_24")
    json.dump(q, open(a.out + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(q, ensure_ascii=False)[:1200])


if __name__ == "__main__":
    main()
