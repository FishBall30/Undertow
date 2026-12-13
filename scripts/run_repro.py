"""Reproducible end-to-end runner & benchmark logger for Undertow.

Modes:
  --mode ci    Online CPU-only reproduction for GitHub Actions:
               1) pytest unit & 5400-frame timeline regression suite
               2) Real 180s procedural audio synthesis (sound.py -> field.wav)
               3) Hardlinked 5400-frame 1152x864 test sequence + real field.wav -> encode.py
               4) Strict MP4 atom repacking & verification (finish.py -> Undertow.mp4)
               5) Decoded proof extraction & stereo audio audit (review.py)
               6) Proxy downsampling & preview encode (proxy.py + encode.py --preview)

  --mode full  Complete local GPU reproduction (requires NVIDIA GPU + NVRTC):
               Runs sound.py -> render.py (0..3600 & 3600..5400) -> encode.py
               -> finish.py -> review.py -> proxy.py -> encode.py --preview,
               and stores sanitized logs + structured JSON metrics.
"""
import argparse
import datetime
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from encode import find_ffmpeg


def sanitize(text: str) -> str:
    """Redact machine-local absolute user paths before writing public logs."""
    out = text.replace(str(ROOT), "<REPO_ROOT>")
    home = str(Path.home())
    if home:
        out = out.replace(home, "<USER_HOME>")
    out = re.sub(r"[A-Za-z]:\\Users\\[^\\/\s]+", "<USER_HOME>", out)
    out = re.sub(r"[A-Za-z]:\\learning\\deeplearning_learn\\\.venv-torch312", "<CUDA_VENV>", out)
    return out


def run_step(name: str, cmd: list[str], log_dir: Path) -> dict:
    print(f"\n=== [{name}] ===", flush=True)
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    elapsed = round(time.perf_counter() - t0, 3)
    combined = (proc.stdout or "") + ("\n--- STDERR ---\n" + proc.stderr if proc.stderr else "")
    (log_dir / f"{name}.log").write_text(sanitize(combined), encoding="utf-8")
    print(f"Exit={proc.returncode}  Duration={elapsed:.2f}s", flush=True)
    if proc.returncode != 0:
        print(combined[-3000:], flush=True)
        raise RuntimeError(f"Step '{name}' failed with exit code {proc.returncode}")
    return {
        "name": name,
        "exit_code": proc.returncode,
        "duration_sec": elapsed,
        "stdout_tail": [sanitize(line) for line in proc.stdout.strip().splitlines()[-8:]] if isinstance(proc.stdout, str) else [],
        "raw_stdout": proc.stdout,
    }


def probe_media(ffmpeg_path: str, media_path: Path) -> dict:
    ffprobe = Path(ffmpeg_path).with_name("ffprobe.exe" if os.name == "nt" else "ffprobe")
    if not ffprobe.is_file():
        which_probe = shutil.which("ffprobe")
        ffprobe = Path(which_probe) if which_probe else ffprobe
    if not ffprobe.is_file():
        return {"size_bytes": media_path.stat().st_size}
    proc = subprocess.run(
        [str(ffprobe), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(media_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    info = json.loads(proc.stdout)
    streams = []
    for st in info.get("streams", []):
        streams.append({
            "codec_type": st.get("codec_type"),
            "codec_name": st.get("codec_name"),
            "width": st.get("width"),
            "height": st.get("height"),
            "avg_frame_rate": st.get("avg_frame_rate"),
            "nb_frames": st.get("nb_frames"),
            "sample_rate": st.get("sample_rate"),
            "channels": st.get("channels"),
            "duration": st.get("duration"),
            "bit_rate": st.get("bit_rate"),
        })
    fmt = info.get("format", {})
    return {
        "size_bytes": int(fmt.get("size", media_path.stat().st_size)),
        "duration_sec": float(fmt.get("duration", 0.0)),
        "bit_rate": int(fmt.get("bit_rate", 0)) if fmt.get("bit_rate") else None,
        "streams": streams,
    }


def get_gpu_info() -> dict:
    nvsmi = shutil.which("nvidia-smi")
    if not nvsmi:
        return {"available": False}
    try:
        out = subprocess.check_output(
            [nvsmi, "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        parts = [p.strip() for p in out.split(",")]
        return {
            "available": True,
            "name": parts[0] if len(parts) > 0 else out,
            "driver_version": parts[1] if len(parts) > 1 else None,
            "vram_total": parts[2] if len(parts) > 2 else None,
        }
    except Exception:
        return {"available": False}


def prepare_ci_synthetic_frames(frames_dir: Path, count: int = 5400, width: int = 1152, height: int = 864) -> float:
    """Create 5400 hardlinked 1152x864 PNG frames in ~0.2s using ~6 KB disk for CPU-only CI mux verification."""
    t0 = time.perf_counter()
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)
    # Build a deterministic minimal 1152x864 gradient PNG (display-referred sRGB).
    import numpy as np
    y = np.linspace(16, 48, height, dtype=np.uint8)[:, None]
    x = np.linspace(18, 54, width, dtype=np.uint8)[None, :]
    img = np.zeros((height, width, 3), dtype=np.uint8)
    img[:, :, 0] = x
    img[:, :, 1] = y
    img[:, :, 2] = 28
    base = frames_dir / "0000.png"
    Image.fromarray(img).save(base, compress_level=1)
    for i in range(1, count):
        dst = frames_dir / ("%04d.png" % i)
        os.link(base, dst)
    return round(time.perf_counter() - t0, 3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("ci", "full"), required=True)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--out-dir", type=str, default="")
    parser.add_argument("--clean-temp", action="store_true", help="Remove frames/, rush/, raw.mp4 after verification.")
    parser.add_argument("--fresh-cache", action="store_true", help="Delete cache*.npy before GPU render to benchmark GI baking.")
    args = parser.parse_args()

    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = Path(args.out_dir) if args.out_dir else (ROOT / "experiments" / f"{args.mode}_{ts}")
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    py = sys.executable
    ffmpeg = find_ffmpeg()
    ff_ver = subprocess.check_output([ffmpeg, "-version"], text=True, stderr=subprocess.STDOUT).splitlines()[0]

    import numpy, scipy, PIL
    nvrtc_info = None
    if os.name == "nt":
        try:
            import compute
            lib_p, b_p = compute._find_nvrtc()
            nvrtc_info = {"lib": Path(lib_p).name, "builtins": Path(b_p).name}
        except Exception as e:
            nvrtc_info = {"error": str(e)}

    report = {
        "mode": args.mode,
        "timestamp_utc": ts,
        "environment": {
            "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
            "python": platform.python_version(),
            "numpy": numpy.__version__,
            "scipy": scipy.__version__,
            "pillow": PIL.__version__,
            "gpu": get_gpu_info(),
            "nvrtc": nvrtc_info,
            "ffmpeg": ff_ver,
        },
        "steps": [],
        "artifacts": {},
    }

    def record(step_res: dict):
        report["steps"].append({
            "name": step_res["name"],
            "exit_code": step_res["exit_code"],
            "duration_sec": step_res["duration_sec"],
        })

    # 1. Pytest verification suite
    record(run_step("01_pytest", [py, "-m", "pytest", "-v", "tests/test_undertow.py"], out_dir))

    # 2. Procedural 180s audio synthesis
    record(run_step("02_sound", [py, "sound.py"], out_dir))
    report["artifacts"]["field_wav"] = {
        "size_bytes": (ROOT / "field.wav").stat().st_size,
        "expected_bytes": 180 * 48000 * 2 * 2 + 44,
    }
    assert report["artifacts"]["field_wav"]["size_bytes"] == report["artifacts"]["field_wav"]["expected_bytes"]

    # 3. Frame generation (real GPU raytracing in full mode; hardlinked 5400 test frames in CPU CI mode)
    if args.mode == "full":
        if args.fresh_cache:
            for c in ROOT.glob("cache*.npy"):
                c.unlink()
        record(run_step("03_render_part1_0_3599", [py, "render.py", "--end", "3600", "--samples", str(args.samples)], out_dir))
        record(run_step("04_render_part2_3600_5399", [py, "render.py", "--start", "3600", "--samples", str(args.samples)], out_dir))
        report["artifacts"]["frames_count"] = len(list((ROOT / "frames").glob("*.png")))
    else:
        dt = prepare_ci_synthetic_frames(ROOT / "frames", count=5400, width=1152, height=864)
        report["steps"].append({
            "name": "03_prepare_5400_ci_test_frames",
            "exit_code": 0,
            "duration_sec": dt,
            "note": "GitHub-hosted runner has no NVIDIA GPU; 5400 hardlinked 1152x864 PNGs exercise real encode.py + finish.py + review.py with real 180s field.wav.",
        })
        report["artifacts"]["frames_count"] = 5400

    # 4. Encode raw.mp4 + finish.py MP4 atom verification -> Undertow.mp4
    record(run_step("05_encode_full", [py, "encode.py"], out_dir))
    record(run_step("06_finish_mp4", [py, "finish.py"], out_dir))
    report["artifacts"]["undertow_mp4"] = probe_media(ffmpeg, ROOT / "Undertow.mp4")

    # 5. Review decoded frames + stereo audio stats
    rev = run_step("07_review", [py, "review.py"], out_dir)
    record(rev)
    report["artifacts"]["proof_frames_count"] = len(list((ROOT / "proof").glob("*.png")))
    m = re.search(r"decoded \((\d+), 2\) RMS ([0-9.]+) Peak ([0-9.]+)", rev["raw_stdout"])
    if m:
        report["artifacts"]["review_audio"] = {
            "samples": int(m.group(1)),
            "rms": float(m.group(2)),
            "peak": float(m.group(3)),
        }

    # 6. Proxy downsampling + 640x480@15fps preview encode
    record(run_step("08_proxy", [py, "proxy.py"], out_dir))
    record(run_step("09_encode_preview", [py, "encode.py", "--preview"], out_dir))
    report["artifacts"]["preview_mp4"] = probe_media(ffmpeg, ROOT / "preview.mp4")

    report["total_duration_sec"] = round(sum(s["duration_sec"] for s in report["steps"]), 3)
    report_path = out_dir / "repro_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote reproduction report -> {report_path}", flush=True)

    if args.clean_temp:
        for p in (ROOT / "frames", ROOT / "rush", ROOT / "raw.mp4"):
            if p.is_dir():
                shutil.rmtree(p)
            elif p.is_file():
                p.unlink()
        print("Cleaned temporary frames/, rush/, and raw.mp4.", flush=True)


if __name__ == "__main__":
    main()
