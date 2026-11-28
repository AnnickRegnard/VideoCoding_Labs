import os
import shutil
import numpy as np
import subprocess
import heapq
import scipy.fft

# Standard JPEG luminance quantization table (QY)
QY = np.array(
    [
        [16, 11, 10, 16, 24, 40, 51, 61],
        [12, 12, 14, 19, 26, 58, 60, 55],
        [14, 13, 16, 24, 40, 57, 69, 56],
        [14, 17, 22, 29, 51, 87, 80, 62],
        [18, 22, 37, 56, 68, 109, 103, 77],
        [24, 35, 55, 64, 81, 104, 113, 92],
        [49, 64, 78, 87, 103, 121, 120, 101],
        [72, 92, 95, 98, 112, 100, 103, 99],
    ]
)


def require_ffmpeg():
    """Stop with a clear message if FFmpeg is not installed / not on PATH."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError(
            "FFmpeg was not found on PATH. Install it and make sure the "
            "'ffmpeg' command works in a terminal."
        )


class ColorTranslator:
    def __init__(self, picture=None):
        self.picture = picture

    def _check_three_channels(self):
        """Raise ValueError unless self.picture is an H x W x 3 image."""
        if (
            self.picture is None
            or np.ndim(self.picture) != 3
            or np.shape(self.picture)[2] != 3
        ):
            shape = None if self.picture is None else np.shape(self.picture)
            raise ValueError(
                f"expected an H x W x 3 image, got shape {shape} "
                f"(load images with Image.open(...).convert('RGB'))"
            )

    def rgb_to_yuv(self):
        """Convert RGB to YUV using BT.601 coefficients."""
        self._check_three_channels()
        R = self.picture[:, :, 0].astype(float)
        G = self.picture[:, :, 1].astype(float)
        B = self.picture[:, :, 2].astype(float)

        # BT.601 conversion with offset
        Y = 0.257 * R + 0.504 * G + 0.098 * B + 16
        U = -0.148 * R - 0.291 * G + 0.439 * B + 128
        V = 0.439 * R - 0.368 * G - 0.071 * B + 128

        picture_yuv = np.dstack((Y, U, V))
        return np.clip(np.round(picture_yuv), 0, 255).astype(np.uint8)

    def yuv_to_rgb(self):
        """Convert YUV back to RGB (inverse of rgb_to_yuv)."""
        self._check_three_channels()
        Y = self.picture[:, :, 0].astype(float)
        U = self.picture[:, :, 1].astype(float)
        V = self.picture[:, :, 2].astype(float)

        # Inverse BT.601 conversion
        B = 1.164 * (Y - 16) + 2.018 * (U - 128)
        G = 1.164 * (Y - 16) - 0.813 * (V - 128) - 0.391 * (U - 128)
        R = 1.164 * (Y - 16) + 1.596 * (V - 128)

        picture_rgb = np.dstack((R, G, B))
        return np.clip(np.round(picture_rgb), 0, 255).astype(np.uint8)

    def resize(self, scale, img_path, exit_path):
        """Downscale image by factor using FFmpeg (bicubic by default)."""
        require_ffmpeg()
        out = os.path.join(exit_path, f"image_scaled_by_{scale}.jpg")
        # Argument list (no shell): paths with spaces stay one argument
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(img_path),
            "-vf",
            f"scale=iw/{scale}:ih/{scale}",
            out,
        ]
        subprocess.run(cmd, check=True)

    def zigzag(self, matrix):
        """Zigzag scan 8x8 matrix -> list of 64 values (low-to-high frequency order)."""
        rows, columns = matrix.shape
        solution = [[] for _ in range(rows + columns - 1)]
        for i in range(rows):
            for j in range(columns):
                s = i + j
                if s % 2 == 0:
                    solution[s].insert(0, matrix[i][j])  # upward diagonal
                else:
                    solution[s].append(matrix[i][j])  # downward diagonal

        # Join all the diagonals into one list of 64 values
        result = []
        for diagonal in solution:
            result.extend(diagonal)
        return result

    def inverse_zigzag(self, zigzag):
        """Reconstruct 8x8 matrix from flat zigzag-ordered list (64 values).

        The input is not modified. Raises ValueError if it does not have
        exactly 64 values.
        """
        values = np.asarray(zigzag, dtype=float).ravel()
        if values.size != 64:
            raise ValueError(f"expected 64 values, got {values.size}")
        # order[k] = row-major index of the k-th zigzag position, obtained by
        # zigzag-scanning a matrix that holds its own indices 0..63
        order = np.array(self.zigzag(np.arange(64).reshape(8, 8)))
        matrix = np.zeros(64)
        matrix[order] = values
        return matrix.reshape(8, 8)

    def rle_encode(self, zigzag):
        """Run-length encode a flat list: [val, count, val, count, ...]."""
        # Note: this is a generic RLE of a series of values. Real baseline
        # JPEG codes the AC coefficients differently: as (zero-run, value)
        # pairs, i.e. how many zeros come before each non-zero value, plus an
        # End-Of-Block (EOB) symbol once the rest of the block is all zeros
        # (the DC coefficient is coded separately, as a difference from the
        # previous block).
        if len(zigzag) == 0:
            return []
        rle = []
        count = 1
        for i in range(1, len(zigzag)):
            if zigzag[i] == zigzag[i - 1]:
                count += 1
            else:
                rle.append(zigzag[i - 1])
                rle.append(count)
                count = 1
        rle.append(zigzag[-1])
        rle.append(count)
        return rle

    def rle_decode(self, rle):
        """Decode RLE list back to flat array.

        Raises ValueError if the list does not consist of (value, count)
        pairs, i.e. has an odd length.
        """
        if len(rle) % 2 != 0:
            raise ValueError(
                f"RLE data must have an even length (value, count pairs), "
                f"got {len(rle)} items"
            )
        decoded = []
        for i in range(1, len(rle), 2):
            value = rle[i - 1]
            count = int(rle[i])
            decoded.extend([value] * count)
        return np.array(decoded)

    def rle_frequencies(self, rle):
        """Compute symbol frequencies from RLE output for Huffman coding."""
        counts = {}
        for i in range(1, len(rle), 2):
            val = rle[i - 1]
            cnt = rle[i]
            counts[val] = counts.get(val, 0) + cnt
        values = np.array(list(counts.keys()))
        freq = np.array(list(counts.values()))
        return values, freq


# Class that encodes and decodes an 8x8 block with the DCT and its inverse:
# Quantization and dequantization is also added.
class DCTQuantization:
    def __init__(self, matrix=None):
        self.matrix = matrix

    @staticmethod
    def _dct_matrix(n=8):
        """Build the orthonormal DCT-II matrix C (n x n) from the formula.

        C[u][x] = a(u) * cos((pi / n) * (x + 0.5) * u),
        with a(0) = sqrt(1/n) and a(u) = sqrt(2/n) for u > 0.

        Row u of C is the u-th cosine basis vector, so for a block X the 2-D
        DCT-II is  sum_x sum_y a(u) a(v) X[x][y] cos(..x..u) cos(..y..v)
        = (C @ X @ C.T)[u][v].
        """
        C = np.zeros((n, n))
        for u in range(n):
            a = np.sqrt(1 / n) if u == 0 else np.sqrt(2 / n)
            for x in range(n):
                C[u][x] = a * np.cos((np.pi / n) * (x + 0.5) * u)
        return C

    def dct(self):
        """Forward DCT-II on 8x8 block with JPEG level shift (-128)."""
        if self.matrix.shape != (8, 8):
            raise ValueError(f"DCT expects an 8x8 block, got shape {self.matrix.shape}")
        block = self.matrix.astype(float) - 128.0
        # Separable 2-D DCT: transform the columns (C @ block), then the rows
        # (@ C.T). Same result as the 4 nested sums, ~100x faster.
        return _DCT_MATRIX @ block @ _DCT_MATRIX.T

    def inverse_dct(self, dct):
        """Inverse DCT using SciPy's orthonormal IDCT, then add back 128."""
        return scipy.fft.idctn(dct, norm="ortho") + 128.0

    @staticmethod
    def _scaled_q_table(qual_factor):
        """JPEG Q-table QY scaled for a quality factor (shared by
        quantization and dequantize)."""
        if not 1 <= qual_factor <= 100:
            raise ValueError(
                f"quality factor must be in the range 1-100, got {qual_factor}"
            )
        if qual_factor < 50:
            S = 5000 / qual_factor
        else:
            S = 200 - 2 * qual_factor

        return np.clip(np.round(QY * (S / 100)), 1, 255)

    def quantization(self, dct, qual_factor):
        """Quantize DCT coefficients using scaled JPEG Q-table."""
        return np.round(dct / self._scaled_q_table(qual_factor))

    def dequantize(self, dct_q, qual_factor):
        """Dequantize (approximate inverse of quantization)."""
        return dct_q * self._scaled_q_table(qual_factor)


# The 8x8 DCT matrix only depends on the block size, so it is built once.
_DCT_MATRIX = DCTQuantization._dct_matrix(8)


# Huffman coding:
# taken from https://www.geeksforgeeks.org/dsa/huffman-coding-in-python/
class Node:
    """Huffman tree node."""

    def __init__(self, symbol=None, frequency=None):
        self.symbol = symbol
        self.frequency = frequency
        self.left = None
        self.right = None

    def __lt__(self, other):
        return self.frequency < other.frequency


def build_huffman_tree(chars, freq):
    """Build Huffman tree from symbols and frequencies using min-heap.

    Raises ValueError if there are no symbols.
    """
    pq = [Node(c, f) for c, f in zip(chars, freq)]
    if not pq:
        raise ValueError("cannot build a Huffman tree without symbols")
    heapq.heapify(pq)

    while len(pq) > 1:
        left = heapq.heappop(pq)
        right = heapq.heappop(pq)
        merged = Node(frequency=left.frequency + right.frequency)
        merged.left = left
        merged.right = right
        heapq.heappush(pq, merged)

    return pq[0]


def generate_huffman_codes(node, code="", huffman_codes=None):
    """Traverse Huffman tree to generate prefix-free codes for each symbol."""
    if huffman_codes is None:
        huffman_codes = {}
    # A tree with a single symbol is just a leaf: give it the code '0',
    # otherwise its code would be '' and the bitstream could not be decoded.
    if node is not None and code == "" and node.left is None and node.right is None:
        huffman_codes[node.symbol] = "0"
        return huffman_codes
    if node is not None:
        if node.symbol is not None:
            huffman_codes[node.symbol] = code
        generate_huffman_codes(node.left, code + "0", huffman_codes)
        generate_huffman_codes(node.right, code + "1", huffman_codes)
    return huffman_codes
