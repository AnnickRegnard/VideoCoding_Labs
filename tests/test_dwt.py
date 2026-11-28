"""Tests for exercise9.DWT and the exercise9.ffmpeg_metric helper."""
import shutil

import numpy as np
import pytest
from PIL import Image

from exercise9 import DWT, ffmpeg_metric

requires_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None,
                                     reason="FFmpeg not installed")


def random_image(h, w, seed=0):
    return np.random.default_rng(seed).integers(0, 256, (h, w), dtype=np.uint8)


# --------------------------------------------------------------------------
# DWT.encode
# --------------------------------------------------------------------------

def test_encode_gives_four_half_size_subbands():
    bands = DWT().encode(random_image(32, 48))
    assert len(bands) == 4
    for band in bands:
        assert band.shape == (16, 24)


def test_encode_constant_image_haar_known_values():
    # Orthonormal 2-D Haar: LL = (sum of the 2x2 block) / 2 = 2c, and all
    # detail bands are zero for a constant image.
    LL, LH, HL, HH = DWT("haar").encode(np.full((8, 8), 100, dtype=np.uint8))
    # 1e-9: float64 result of a few additions/multiplications by 1/sqrt(2).
    assert np.allclose(LL, 200, atol=1e-9)
    for band in (LH, HL, HH):
        assert np.allclose(band, 0, atol=1e-9)


def test_encode_preserves_energy_haar():
    img = random_image(16, 16, seed=1).astype(float)
    bands = DWT("haar").encode(img)
    # Orthonormal transform -> Parseval. rel 1e-12: float64 rounding only.
    assert sum(np.sum(b ** 2) for b in bands) == pytest.approx(np.sum(img ** 2),
                                                               rel=1e-12)


# --------------------------------------------------------------------------
# DWT.decode
# --------------------------------------------------------------------------

@pytest.mark.parametrize("wavelet", ["haar", "db2", "db4"])
@pytest.mark.parametrize("shape", [(16, 16), (64, 40)])
def test_decode_of_encode_reconstructs_the_image(wavelet, shape):
    img = random_image(*shape)
    dwt = DWT(wavelet)
    out = dwt.decode(*dwt.encode(img))
    assert out.shape == img.shape
    assert out.dtype == np.uint8
    # Exact equality: DWT/IDWT is perfect-reconstruction; the float error
    # (~1e-12) is far below the 0.5 needed to change the final rounding.
    assert np.array_equal(out, img)


def test_decode_clips_to_uint8_range():
    LL = np.full((2, 2), 600.0)   # would reconstruct to 300 > 255
    zero = np.zeros((2, 2))
    out = DWT("haar").decode(LL, zero, zero, -LL)
    assert out.dtype == np.uint8
    assert out.min() >= 0 and out.max() <= 255


# --------------------------------------------------------------------------
# ffmpeg_metric (needs FFmpeg)
# --------------------------------------------------------------------------

def _save(path, arr):
    Image.fromarray(arr).save(path)
    return str(path)


@requires_ffmpeg
def test_ffmpeg_metric_identical_images(tmp_path):
    img = random_image(32, 32)
    a = _save(tmp_path / "a.png", img)
    b = _save(tmp_path / "b.png", img)
    assert ffmpeg_metric("psnr", a, b) == float("inf")
    # FFmpeg prints SSIM with 6 decimals, so identical images give 1.000000.
    assert ffmpeg_metric("ssim", a, b) == pytest.approx(1.0, abs=1e-6)


@requires_ffmpeg
def test_ffmpeg_metric_psnr_matches_definition(tmp_path):
    img = random_image(32, 32, seed=2)
    noisy = np.clip(img.astype(int) + np.random.default_rng(3).integers(
        -10, 11, img.shape), 0, 255).astype(np.uint8)
    mse = np.mean((img.astype(float) - noisy.astype(float)) ** 2)
    expected = 10 * np.log10(255 ** 2 / mse)
    got = ffmpeg_metric("psnr", _save(tmp_path / "n.png", noisy),
                        _save(tmp_path / "o.png", img))
    # 0.01 dB: FFmpeg prints PSNR with 2 decimals.
    assert got == pytest.approx(expected, abs=0.01)


@requires_ffmpeg
def test_ffmpeg_metric_ssim_drops_for_distorted_image(tmp_path):
    img = random_image(32, 32, seed=4)
    other = random_image(32, 32, seed=5)
    o = _save(tmp_path / "o.png", img)
    assert ffmpeg_metric("ssim", _save(tmp_path / "x.png", other), o) < 0.5
