"""Tests for first_seminar.DCTQuantization (dct, inverse_dct, quantization,
dequantize)."""
import numpy as np
import pytest

from first_seminar import DCTQuantization, QY

# 8x8 example block used in the JPEG literature (Wallace 1991; also the
# Wikipedia "JPEG" article), with its published quantized DCT at quality 50.
EXAMPLE_BLOCK = np.array([
    [52, 55, 61, 66, 70, 61, 64, 73],
    [63, 59, 55, 90, 109, 85, 69, 72],
    [62, 59, 68, 113, 144, 104, 66, 73],
    [63, 58, 71, 122, 154, 106, 70, 69],
    [67, 61, 68, 104, 126, 88, 68, 70],
    [79, 65, 60, 70, 77, 68, 58, 75],
    [85, 71, 64, 59, 55, 61, 65, 83],
    [87, 79, 69, 68, 65, 76, 78, 94],
], dtype=float)

EXAMPLE_QUANTIZED_Q50 = np.zeros((8, 8))
EXAMPLE_QUANTIZED_Q50[:5] = [
    [-26, -3, -6, 2, 2, -1, 0, 0],
    [0, -2, -4, 1, 1, 0, 0, 0],
    [-3, 1, 5, -1, -1, 0, 0, 0],
    [-3, 1, 2, -1, 0, 0, 0, 0],
    [1, 0, 0, 0, 0, 0, 0, 0],
]

# Absolute tolerance for comparing floating-point DCT results: each output
# is a sum of 64 products of values up to ~255, so float64 rounding error is
# of order 64 * 255 * 1e-16 ~ 2e-12. 1e-9 leaves a large margin while still
# being far below anything that could change a quantized value.
FLOAT_ATOL = 1e-9


def basis(u, v):
    """Orthonormal DCT-II basis image (u = row frequency, v = column)."""
    a = np.sqrt(1 / 8) if u == 0 else np.sqrt(2 / 8)
    b = np.sqrt(1 / 8) if v == 0 else np.sqrt(2 / 8)
    x = np.arange(8)
    return a * b * np.outer(np.cos(np.pi * (x + 0.5) * u / 8),
                            np.cos(np.pi * (x + 0.5) * v / 8))


def scaled_table(q):
    """Quality scaling written from the IJG description (float version)."""
    s = 5000 / q if q < 50 else 200 - 2 * q
    return np.clip(np.round(QY * s / 100), 1, 255)


# --------------------------------------------------------------------------
# dct
# --------------------------------------------------------------------------

@pytest.mark.parametrize("c", [0, 100, 128, 200, 255])
def test_dct_of_constant_block_has_only_dc(c):
    dct = DCTQuantization(np.full((8, 8), c, dtype=float)).dct()
    # Orthonormal 2-D DCT: DC = (1/8) * sum(block - 128) = 8 * (c - 128).
    assert dct[0, 0] == pytest.approx(8 * (c - 128), abs=FLOAT_ATOL)
    ac = dct.copy()
    ac[0, 0] = 0
    assert np.allclose(ac, 0, atol=FLOAT_ATOL)


@pytest.mark.parametrize("u,v", [(0, 1), (1, 0), (1, 2), (3, 5), (7, 7)])
def test_dct_of_a_basis_image_is_a_single_coefficient(u, v):
    amplitude = 50.0
    block = 128 + amplitude * basis(u, v)
    expected = np.zeros((8, 8))
    expected[u, v] = amplitude
    assert np.allclose(DCTQuantization(block).dct(), expected, atol=FLOAT_ATOL)


def test_dct_preserves_energy_parseval():
    # An orthonormal transform keeps the sum of squares (Parseval).
    block = np.random.default_rng(0).integers(0, 256, (8, 8)).astype(float)
    dct = DCTQuantization(block).dct()
    # Relative tolerance 1e-12: both sums are ~1e6 and float64 keeps ~15-16
    # significant digits; 1e-12 allows for accumulated rounding.
    assert np.sum(dct ** 2) == pytest.approx(np.sum((block - 128) ** 2),
                                             rel=1e-12)


def test_dct_accepts_uint8_without_overflow():
    block = np.full((8, 8), 200, dtype=np.uint8)
    # If the -128 shift were done in uint8 it would still work for 200, but
    # 50 - 128 would wrap to 178; check a value below 128 as well.
    assert DCTQuantization(block).dct()[0, 0] == pytest.approx(576, abs=FLOAT_ATOL)
    block = np.full((8, 8), 50, dtype=np.uint8)
    assert DCTQuantization(block).dct()[0, 0] == pytest.approx(-624, abs=FLOAT_ATOL)


def test_dct_of_example_block_known_dc():
    # Published DC coefficient of the example block: -415.38 (2 decimals).
    dc = DCTQuantization(EXAMPLE_BLOCK).dct()[0, 0]
    # Tolerance 0.005: the reference value is only given to 2 decimals.
    assert dc == pytest.approx(-415.375, abs=0.005)


# --------------------------------------------------------------------------
# inverse_dct
# --------------------------------------------------------------------------

def test_inv_dct_of_zero_coefficients_is_mid_grey():
    out = DCTQuantization().inverse_dct(np.zeros((8, 8)))
    assert np.allclose(out, 128, atol=FLOAT_ATOL)


@pytest.mark.parametrize("seed", range(5))
def test_inv_dct_undoes_dct(seed):
    block = np.random.default_rng(seed).integers(0, 256, (8, 8)).astype(float)
    codec = DCTQuantization(block)
    assert np.allclose(codec.inverse_dct(codec.dct()), block, atol=FLOAT_ATOL)


# --------------------------------------------------------------------------
# quantization / dequantize
# --------------------------------------------------------------------------

def test_quantization_example_block_q50_known_result():
    codec = DCTQuantization(EXAMPLE_BLOCK)
    q = codec.quantization(codec.dct(), 50)
    assert np.array_equal(q, EXAMPLE_QUANTIZED_Q50)


def test_quantization_q50_uses_the_standard_table_unscaled():
    # At Q=50, S=100, so the table is QY itself: quantizing QY*k gives k.
    k = np.random.default_rng(1).integers(-5, 6, (8, 8))
    assert np.array_equal(DCTQuantization().quantization(QY * k, 50), k)


def test_quantization_q100_divides_by_one():
    # Q=100 -> S=0 -> table clipped to 1: quantization is plain rounding.
    dct = np.random.default_rng(2).normal(0, 100, (8, 8))
    assert np.array_equal(DCTQuantization().quantization(dct, 100), np.round(dct))


def test_quantization_q1_divides_by_255():
    # Q=1 -> S=5000 -> every entry clipped to the maximum 255.
    dct = np.random.default_rng(3).normal(0, 500, (8, 8))
    assert np.array_equal(DCTQuantization().quantization(dct, 1),
                          np.round(dct / 255))


def test_lower_quality_gives_more_zeros_especially_high_frequencies():
    codec = DCTQuantization(EXAMPLE_BLOCK)
    dct = codec.dct()
    u, v = np.indices((8, 8))
    high = (u + v) >= 8   # bottom-right half = high frequencies
    zeros, high_zeros = [], []
    for q in [100, 90, 75, 50, 25, 10, 1]:
        dq = codec.quantization(dct, q)
        zeros.append(int(np.sum(dq == 0)))
        high_zeros.append(int(np.sum(dq[high] == 0)))
    # Never fewer zeros when quality goes down (the table only grows).
    assert zeros == sorted(zeros)
    assert high_zeros == sorted(high_zeros)
    assert zeros[-1] > zeros[0]
    # High frequencies are zeroed first: at Q=50 every high-frequency
    # coefficient of this smooth example block is already 0.
    assert high_zeros[3] == int(high.sum())


@pytest.mark.parametrize("q", [1, 10, 50, 90, 100])
def test_dequantize_multiplies_by_scaled_table(q):
    levels = np.random.default_rng(4).integers(-10, 11, (8, 8)).astype(float)
    assert np.array_equal(DCTQuantization().dequantize(levels, q),
                          levels * scaled_table(q))


@pytest.mark.parametrize("q", [1, 10, 50, 90, 100])
def test_dequantize_of_quantize_error_is_at_most_half_a_step(q):
    dct = np.random.default_rng(5).normal(0, 200, (8, 8))
    codec = DCTQuantization()
    rec = codec.dequantize(codec.quantization(dct, q), q)
    # Rounding to the nearest multiple of the step size can move a
    # coefficient by at most step/2; 1e-9 absorbs float rounding at exact
    # half-way values.
    assert np.all(np.abs(rec - dct) <= scaled_table(q) / 2 + 1e-9)


@pytest.mark.parametrize("q", [0, -5, 101, 150])
def test_quantization_rejects_quality_outside_1_to_100(q):
    # The quality factor is defined on 1..100; values outside it should be
    # rejected instead of silently producing a table.
    with pytest.raises((ValueError, ZeroDivisionError)):
        DCTQuantization().quantization(np.zeros((8, 8)), q)
