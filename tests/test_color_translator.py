"""Tests for first_seminar.ColorTranslator.

Expected values come from independent references (the BT.601 standard
formula, the ITU-T T.81 zigzag table), not from running the implementation.
"""
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from first_seminar import ColorTranslator

# Natural (row-major) index of each position in the JPEG zigzag scan,
# ITU-T T.81 Figure A.6.
JPEG_ZIGZAG_ORDER = [
    0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5,
    12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28,
    35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51,
    58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63,
]


def bt601_reference(rgb):
    """Studio-range BT.601 from its definition (Kr=0.299, Kb=0.114,
    Y in [16,235], Cb/Cr in [16,240]), with full-precision constants."""
    r, g, b = (np.asarray(rgb, dtype=float) / 255.0)
    y = 0.299 * r + 0.587 * g + 0.114 * b
    return (16 + 219 * y,
            128 + 224 * (b - y) / 1.772,
            128 + 224 * (r - y) / 1.402)


def to_yuv(rgb_pixels):
    img = np.array(rgb_pixels, dtype=np.uint8).reshape(1, -1, 3)
    return ColorTranslator(img).rgb_to_yuv().reshape(-1, 3)


def to_rgb(yuv_pixels):
    img = np.array(yuv_pixels, dtype=np.uint8).reshape(1, -1, 3)
    return ColorTranslator(img).yuv_to_rgb().reshape(-1, 3)


# --------------------------------------------------------------------------
# rgb_to_yuv
# --------------------------------------------------------------------------

def test_rgb_to_yuv_white_black_grey_known_values():
    # Exact studio-range values from the BT.601 definition.
    yuv = to_yuv([[255, 255, 255], [0, 0, 0]])
    assert yuv[0].tolist() == [235, 128, 128]
    assert yuv[1].tolist() == [16, 128, 128]
    # Mid grey: Y = 16 + 219*128/255 = 125.93 -> 126; any grey has U = V = 128.
    assert to_yuv([[128, 128, 128]])[0].tolist() == [126, 128, 128]


@pytest.mark.parametrize("rgb", [
    (255, 0, 0), (0, 255, 0), (0, 0, 255),
    (255, 255, 0), (0, 255, 255), (255, 0, 255),
    (12, 200, 99), (180, 30, 240),
])
def test_rgb_to_yuv_matches_bt601_definition(rgb):
    expected = bt601_reference(rgb)
    got = to_yuv([rgb])[0].astype(float)
    # Tolerance 1: the implementation uses the 3-decimal coefficients
    # (0.257, 0.504, ...), which differ from the exact ones by < 0.0005 each,
    # i.e. < 0.4 levels at 255, and the result is rounded to an integer
    # (another 0.5). So the integer output may be off by at most 1 level.
    assert np.all(np.abs(got - np.array(expected)) <= 1), (got, expected)


def test_rgb_to_yuv_output_range_dtype_and_shape():
    rng = np.random.default_rng(0)
    img = rng.integers(0, 256, (7, 5, 3), dtype=np.uint8)
    yuv = ColorTranslator(img).rgb_to_yuv()
    assert yuv.shape == img.shape
    assert yuv.dtype == np.uint8
    # Studio range by definition: Y in [16,235], U/V in [16,240].
    assert yuv[..., 0].min() >= 16 and yuv[..., 0].max() <= 235
    assert yuv[..., 1:].min() >= 16 and yuv[..., 1:].max() <= 240


# --------------------------------------------------------------------------
# yuv_to_rgb
# --------------------------------------------------------------------------

def test_yuv_to_rgb_known_values():
    rgb = to_rgb([[235, 128, 128], [16, 128, 128]])
    assert rgb[0].tolist() == [255, 255, 255]
    assert rgb[1].tolist() == [0, 0, 0]


def test_yuv_to_rgb_clips_instead_of_wrapping():
    # Out-of-gamut YUV: Y=255 gives 1.164*239 = 278 > 255, Y=0 gives < 0.
    # A uint8 cast without clipping would wrap around (278 -> 22).
    rgb = to_rgb([[255, 128, 128], [0, 128, 128], [255, 255, 255], [0, 0, 0]])
    assert rgb[0].tolist() == [255, 255, 255]
    assert rgb[1].tolist() == [0, 0, 0]
    assert rgb.dtype == np.uint8


def test_rgb_yuv_rgb_round_trip_within_tolerance():
    rng = np.random.default_rng(1)
    img = rng.integers(0, 256, (64, 64, 3), dtype=np.uint8)
    # include the extreme corners of the RGB cube explicitly
    corners = np.array([[r, g, b] for r in (0, 255) for g in (0, 255)
                        for b in (0, 255)], dtype=np.uint8)
    img[0, :8] = corners
    back = ColorTranslator(ColorTranslator(img).rgb_to_yuv()).yuv_to_rgb()
    err = np.abs(back.astype(int) - img.astype(int))
    # Max tolerance 2: the YUV image is stored as uint8, so each of Y, U, V
    # carries up to 0.5 rounding error. The inverse amplifies that, worst case
    # for B: 1.164*0.5 + 2.018*0.5 = 1.59; plus < 0.25 from the inverse
    # coefficients not being the exact inverse of the forward ones, then a
    # final rounding -> at most 2 levels. Exactness is impossible because 256
    # RGB levels are squeezed into 220 Y levels.
    assert err.max() <= 2
    # Mean tolerance 1: the worst case above is rare; on average the
    # error must be well below one level.
    assert err.mean() < 1


# --------------------------------------------------------------------------
# resize (needs FFmpeg)
# --------------------------------------------------------------------------

def _make_png(path, w=64, h=48):
    rng = np.random.default_rng(2)
    Image.fromarray(rng.integers(0, 256, (h, w, 3), dtype=np.uint8)).save(path)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg not installed")
def test_resize_divides_dimensions_by_scale(tmp_path):
    src = tmp_path / "input.png"
    _make_png(src, 64, 48)
    ColorTranslator().resize(4, str(src), str(tmp_path))
    out = tmp_path / "image_scaled_by_4.jpg"
    assert out.exists()
    assert Image.open(out).size == (16, 12)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg not installed")
def test_resize_works_with_spaces_in_path(tmp_path):
    folder = tmp_path / "folder with spaces"
    folder.mkdir()
    src = folder / "my input.png"
    _make_png(src, 32, 32)
    ColorTranslator().resize(2, str(src), str(folder))
    assert Image.open(folder / "image_scaled_by_2.jpg").size == (16, 16)


# --------------------------------------------------------------------------
# zigzag / inverse_zigzag
# --------------------------------------------------------------------------

def test_zigzag_matches_jpeg_order():
    m = np.arange(64).reshape(8, 8)
    assert [int(v) for v in ColorTranslator().zigzag(m)] == JPEG_ZIGZAG_ORDER


def test_zigzag_is_a_permutation_of_the_input():
    rng = np.random.default_rng(3)
    m = rng.normal(size=(8, 8))
    z = ColorTranslator().zigzag(m)
    assert len(z) == 64
    assert sorted(z) == sorted(m.ravel().tolist())


def test_inverse_zigzag_of_known_order():
    m = ColorTranslator().inverse_zigzag(list(JPEG_ZIGZAG_ORDER))
    assert np.array_equal(m, np.arange(64).reshape(8, 8))


@pytest.mark.parametrize("seed", range(5))
def test_inverse_zigzag_undoes_zigzag(seed):
    ct = ColorTranslator()
    m = np.random.default_rng(seed).integers(-1024, 1024, (8, 8))
    assert np.array_equal(ct.inverse_zigzag(list(ct.zigzag(m))), m)


def test_inverse_zigzag_does_not_modify_its_input():
    ct = ColorTranslator()
    values = list(range(64))
    ct.inverse_zigzag(values)
    assert values == list(range(64))


def test_inverse_zigzag_terminates_on_wrong_length():
    # Run in a separate process so a never-ending loop cannot hang the suite.
    code = textwrap.dedent("""
        from first_seminar import ColorTranslator
        try:
            ColorTranslator().inverse_zigzag(list(range(65)))
        except Exception:
            pass
    """)
    repo_root = Path(__file__).resolve().parent.parent
    try:
        subprocess.run([sys.executable, "-c", code], cwd=repo_root,
                       timeout=20, check=True)
    except subprocess.TimeoutExpired:
        # 20 s: the correct call takes well under 1 ms; even a slow CI
        # machine needs < 5 s to start Python and import numpy/scipy.
        pytest.fail("inverse_zigzag(65 values) did not return within 20 s")


# --------------------------------------------------------------------------
# rle_encode / rle_decode / rle_frequencies
# --------------------------------------------------------------------------

RLE_CASES = {
    "empty": [],
    "single value": [5],
    "all zeros (64)": [0] * 64,
    "trailing zeros": [-26, -3, 0, -3, -2, -6, 2] + [0] * 57,
    "no repeats": [1, 2, 3, 4, 5],
    "one long run": [7] * 10,
    "negative and float": [-1.5, -1.5, 0.0, 2.25, 2.25, 2.25],
}


@pytest.mark.parametrize("seq", RLE_CASES.values(), ids=RLE_CASES.keys())
def test_rle_decode_of_encode_is_identity(seq):
    ct = ColorTranslator()
    decoded = ct.rle_decode(ct.rle_encode(seq))
    assert list(decoded) == list(seq)


def test_rle_known_output():
    assert ColorTranslator().rle_encode([1, 1, 1, 6, 6, 4]) == [1, 3, 6, 2, 4, 1]


def test_rle_all_zeros_is_a_single_pair():
    assert ColorTranslator().rle_encode([0] * 64) == [0, 64]


def test_rle_counts_sum_to_input_length_and_no_adjacent_equal_values():
    seq = np.random.default_rng(4).integers(0, 3, 200).tolist()
    rle = ColorTranslator().rle_encode(seq)
    values, counts = rle[0::2], rle[1::2]
    assert sum(counts) == len(seq)
    assert all(c >= 1 for c in counts)
    assert all(a != b for a, b in zip(values, values[1:]))


def test_rle_works_on_zigzag_output_of_numpy_block():
    # mini_jpeg feeds zigzag(np.ndarray) into RLE.
    ct = ColorTranslator()
    block = np.zeros((8, 8))
    block[0, 0] = -26.0
    z = ct.zigzag(block)
    assert list(ct.rle_decode(ct.rle_encode(z))) == list(z)


def test_rle_frequencies_match_symbol_counts():
    seq = [1, 1, 1, 6, 6, 4, 7, 7, 7, 7, 8, 8, 5, 3, 3, 3, 3, 3, 3, 1]
    values, freq = ColorTranslator().rle_frequencies(ColorTranslator().rle_encode(seq))
    got = dict(zip(values.tolist(), freq.tolist()))
    expected = {v: seq.count(v) for v in set(seq)}
    assert got == expected
    assert freq.sum() == len(seq)
