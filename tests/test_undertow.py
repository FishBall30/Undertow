"""Verification and regression test suite for Undertow."""
import os
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import baths
import compute
import encode
import finish
import render
import review
import setbuild as sb
import timeline


def test_scene_geometry_atlas_and_bvh():
    """Both office and bath scenes must construct finite float32 BVHs and lightmap atlases."""
    for is_bath, expected_min_objects in ((0, 600), (1, 2000)):
        objects, tiles, near = baths.scene() if is_bath else sb.scene()
        assert len(objects) >= expected_min_objects
        assert near.shape == (64, 64, 20, 2, 4)
        assert near.dtype == np.float32
        assert np.isfinite(near).all()

        density = 10 if is_bath else 13
        faces, tags, count = sb.atlas(objects, density, is_bath)
        assert count > 4_000_000
        assert faces.dtype == np.float32
        assert faces.flags.c_contiguous

        bvh = sb.tree(objects, tags)
        assert bvh.dtype == np.float32
        assert bvh.flags.c_contiguous
        assert bvh.shape == (2 * len(objects) - 1, 6, 4)
        assert np.isfinite(bvh).all()


def test_all_5400_frames_camera_waves_and_numpy2_float32():
    """Sweep all 5400 frames to ensure float32 C-contiguous buffers (NumPy 2.x NEP 50 regression)."""
    shutter = 0.0147
    for frame in range(5400):
        t = frame / 30.0
        # Check exact center frame and shutter endpoints (particularly 26.31 <= t < 27.71).
        for tt in (t - shutter / 2.0, t, t + shutter / 2.0):
            cam = timeline.camera(np.float64(tt))
            assert cam.shape == (4, 4), f"Unexpected camera shape at t={tt}"
            assert cam.dtype == np.float32, f"Camera promoted to {cam.dtype} at t={tt} (frame {frame})"
            assert cam.flags.c_contiguous
            assert cam.nbytes == 64
            assert np.isfinite(cam).all()

        w = timeline.waves(t)
        assert w.shape == (9, 4)
        assert w.dtype == np.float32
        assert w.flags.c_contiguous
        assert w.nbytes == 9 * 16

    # Verify full 64-sample shutter stack fits inside render.py's Array(64*64) GPU buffer.
    t_transition = 790 / 30.0
    track = np.stack([timeline.camera(tt) for tt in np.linspace(t_transition - shutter / 2, t_transition + shutter / 2, 64)])
    assert track.dtype == np.float32
    assert track.flags.c_contiguous
    assert track.nbytes == 64 * 64


def test_entity_bvh_bounds_across_appearances():
    """Articulated entity BVH stays float32 and strictly below the 4096-node half-buffer limit."""
    sample_times = [10.0, 120.5, 122.0, 130.7, 143.2, 152.5, 160.5, 167.5, 176.5, 177.8, 179.0]
    active_count = 0
    for t in sample_times:
        et, ep = timeline.entity(t)
        assert et.dtype == np.float32
        assert et.flags.c_contiguous
        assert et.ndim == 3 and et.shape[1:] == (6, 4)
        assert len(et) < 4096
        assert ep.shape == (3,) and ep.dtype == np.float32
        if len(et) > 1:
            active_count += 1
    assert active_count >= 7


def test_cuda_shader_assembly_and_kernels():
    """negative.cu + water.cuh merge cleanly and define all expected CUDA __global__ kernels."""
    neg = (ROOT / "negative.cu").read_bytes()
    wat = (ROOT / "water.cuh").read_bytes()
    assert b"// BATH_SHADER" in neg
    assert b"// SURFACES" in neg
    merged = neg.replace(b"// BATH_SHADER", wat).decode("utf-8")
    for kernel in ("irradiance", "bounce", "smoothBake", "film", "resize", "blur", "develop", "tape"):
        assert f"K void {kernel}(" in merged, f"Missing CUDA kernel: {kernel}"


def test_nvrtc_resolver_skips_alt_dll(tmp_path):
    """_find_nvrtc skips PyTorch cu130 *.alt.dll and pairs matching major versions."""
    torch_lib = tmp_path / "torch_lib"
    torch_lib.mkdir()
    (torch_lib / "nvrtc64_130_0.alt.dll").write_bytes(b"alt")
    (torch_lib / "nvrtc64_130_0.dll").write_bytes(b"real")
    (torch_lib / "nvrtc-builtins64_130.dll").write_bytes(b"builtins130")

    lib_path, builtins_path = compute._find_nvrtc([str(torch_lib)])
    assert Path(lib_path).name == "nvrtc64_130_0.dll"
    assert Path(builtins_path).name == "nvrtc-builtins64_130.dll"

    # Also validate MATLAB-style fallback where minor builtins version differs (120 + 122).
    matlab_dir = tmp_path / "matlab_win64"
    matlab_dir.mkdir()
    (matlab_dir / "nvrtc64_120_0.dll").write_bytes(b"real120")
    (matlab_dir / "nvrtc-builtins64_122.dll").write_bytes(b"builtins122")
    lib2, builtins2 = compute._find_nvrtc([str(matlab_dir)])
    assert Path(lib2).name == "nvrtc64_120_0.dll"
    assert Path(builtins2).name == "nvrtc-builtins64_122.dll"

    # Missing NVRTC must raise a descriptive FileNotFoundError instead of StopIteration.
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    with pytest.raises(FileNotFoundError):
        compute._find_nvrtc([str(empty_dir)])


def test_path_anchoring():
    """All core scripts anchor their root directory to the repository directory."""
    assert compute.ROOT == ROOT
    assert render.ROOT == ROOT
    assert encode.root == ROOT
    assert review.root == ROOT
