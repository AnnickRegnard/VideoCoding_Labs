"""Tests for the module-level functions in exercise8.py (mini_jpeg, psnr).
exercise8.py has no class; this file groups its two public functions."""
import numpy as np
import pytest

from exercise8 import mini_jpeg, psnr


def smooth_image(h=32, w=32):
    """Smooth gradient + gentle wave, like real image content."""
    y, x = np.mgrid[0:h, 0:w]
    img = 128 + 60 * np.sin(x / 6.0) + 40 * np.cos(y / 9.0)
    return np.clip(np.round(img), 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------
# psnr
# --------------------------------------------------------------------------

def test_psnr_identical_images_is_infinite():
    img = smooth_image()
    with np.errstate(divide="ignore"):
        assert psnr(img, img) == float("inf")


def test_psnr_known_value_for_mse_one():
    a = np.zeros((4, 4), dtype=np.uint8)
    b = np.ones((4, 4), dtype=np.uint8)
    # MSE = 1 -> PSNR = 10*log10(255^2) = 48.1308 dB.
    # 1e-9: closed-form value, only float rounding differs.
    assert psnr(a, b) == pytest.approx(20 * np.log10(255), abs=1e-9)


def test_psnr_uint8_inputs_do_not_wrap_around():
    a = np.zeros((2, 2), dtype=np.uint8)
    b = np.full((2, 2), 255, dtype=np.uint8)
    # uint8 0 - 255 would wrap to 1 and give ~48 dB; correct MSE is 255^2 -> 0 dB.
    assert psnr(a, b) == pytest.approx(0.0, abs=1e-9)
    assert psnr(b, a) == pytest.approx(0.0, abs=1e-9)


# --------------------------------------------------------------------------
# mini_jpeg
# --------------------------------------------------------------------------

def test_minijpeg_shape_and_dtype():
    decoded, size = mini_jpeg(smooth_image(16, 24), 50)
    assert decoded.shape == (16, 24)
    assert decoded.dtype == np.uint8
    assert isinstance(size, int) and size > 0


@pytest.mark.parametrize("value,pairs_per_block", [
    (128, 1),   # DC = 0 -> all 64 coefficients are 0 -> one (0, 64) pair
    (200, 2),   # DC = 8*72 = 576, /16 at Q=50 = 36 -> (36,1), (0,63)
])
def test_minijpeg_flat_image_exact_and_known_size(value, pairs_per_block):
    img = np.full((16, 16), value, dtype=np.uint8)   # 4 blocks
    decoded, size = mini_jpeg(img, 50)
    assert np.array_equal(decoded, img)
    assert size == 4 * pairs_per_block


def test_minijpeg_lower_quality_means_smaller_size_and_lower_psnr():
    img = smooth_image(64, 64)
    results = {q: mini_jpeg(img, q) for q in (90, 50, 10)}
    sizes = [results[q][1] for q in (90, 50, 10)]
    psnrs = [psnr(img, results[q][0]) for q in (90, 50, 10)]
    assert sizes[0] > sizes[1] > sizes[2]
    assert psnrs[0] > psnrs[1] > psnrs[2]


def test_minijpeg_q100_is_near_lossless():
    img = np.random.default_rng(0).integers(0, 256, (32, 32), dtype=np.uint8)
    decoded, _ = mini_jpeg(img, 100)
    # 50 dB threshold: at Q=100 each coefficient is only rounded (error
    # uniform in +-0.5, variance 1/12); the orthonormal IDCT keeps that
    # variance per pixel, and the final rounding adds another 1/12, so
    # MSE ~ 1/6 and PSNR ~ 55.9 dB. 50 dB leaves ~6 dB of margin.
    assert psnr(img, decoded) > 50


def test_minijpeg_q90_quality_on_smooth_image():
    img = smooth_image(64, 64)
    decoded, _ = mini_jpeg(img, 90)
    # 35 dB: generally considered visually near-transparent for 8-bit
    # images; a smooth image at Q=90 must reach it easily.
    assert psnr(img, decoded) > 35
