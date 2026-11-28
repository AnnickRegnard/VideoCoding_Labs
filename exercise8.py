import os
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from first_seminar import ColorTranslator, DCTQuantization, require_ffmpeg
from matplotlib import pyplot as plt

# Paths relative to this file, so the script works from any working directory
IMAGES = Path(__file__).resolve().parent / "images"
# Generated (regenerable) files go here; the folder is git-ignored
OUTPUT = Path(__file__).resolve().parent / "output"


def mini_jpeg(image, qual_factor):
    """
    Encode: 8x8 blocks -> DCT -> quantization -> zigzag -> RLE
    Decode: RLE -> inverse zigzag -> dequantization -> inverse DCT
    Returns the decoded image and the compressed size (number of RLE pairs).
    Images whose size is not a multiple of 8 are padded by repeating the
    last row/column (as JPEG does) and the result is cropped back.
    """
    translator = ColorTranslator()
    h, w = image.shape
    pad_h, pad_w = (-h) % 8, (-w) % 8
    padded = np.pad(image, ((0, pad_h), (0, pad_w)), mode="edge")
    decoded = np.zeros(padded.shape)
    size = 0

    for i in range(0, padded.shape[0], 8):
        for j in range(0, padded.shape[1], 8):
            codec = DCTQuantization(padded[i : i + 8, j : j + 8])

            # Encode
            dct_q = codec.quantization(codec.dct(), qual_factor)
            zigzagged = translator.zigzag(dct_q)
            rle = translator.rle_encode(zigzagged)
            size += len(rle) // 2  # each (value, count) pair

            # Decode
            zigzag_rec = list(translator.rle_decode(rle))
            dct_q_rec = translator.inverse_zigzag(zigzag_rec)
            decoded[i : i + 8, j : j + 8] = codec.inverse_dct(
                codec.dequantize(dct_q_rec, qual_factor)
            )

    decoded = decoded[:h, :w]
    return np.clip(np.round(decoded), 0, 255).astype(np.uint8), size


"""
Test for Exercise 8:
The Y channel of amazonas.jpg is compressed with our MiniJPEG at QF 90, 50 and 10,
and we print the size (RLE pairs) and the PSNR against the original. Then the same
image is compressed with FFmpeg at q 2, 10 and 28 to compare, and with q 31 to get
the hardest b/w compression.
"""


def psnr(original, compressed):
    mse = np.mean((original.astype(float) - compressed.astype(float)) ** 2)
    return 10 * np.log10(255**2 / mse)


if __name__ == "__main__":
    require_ffmpeg()
    OUTPUT.mkdir(exist_ok=True)
    # Y channel of the image, cropped to a multiple of 8
    img = np.asarray(Image.open(IMAGES / "amazonas.jpg").convert("RGB"))
    y = ColorTranslator(img).rgb_to_yuv()[:, :, 0]
    y = y[: y.shape[0] - y.shape[0] % 8, : y.shape[1] - y.shape[1] % 8]
    y_png = OUTPUT / "amazonas_y.png"
    Image.fromarray(y).save(y_png)

    # Test Mini-JPEG with 3 quality factors
    for qf in [90, 50, 10]:
        decoded, size = mini_jpeg(y, qf)
        Image.fromarray(decoded).save(OUTPUT / f"minijpeg_qf{qf}.png")
        print(
            "Mini-JPEG QF", qf, "-> size:", size, "RLE pairs, PSNR:", psnr(y, decoded)
        )

    # Test FFmpeg JPEG (-q:v from 2 = best to 31 = worst)
    # q = 31 is the hardest compression FFmpeg allows -> hardest b/w version
    for q in [2, 10, 28, 31]:
        out = OUTPUT / f"ffmpeg_q{q}.jpg"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(y_png),
                "-q:v",
                str(q),
                str(out),
            ],
            check=True,
        )
        ff = np.asarray(Image.open(out).convert("L"))
        print(
            "FFmpeg q", q, "-> size:", os.path.getsize(out), "bytes, PSNR:", psnr(y, ff)
        )

    """
    Results:
    Mini-JPEG QF 90 -> size: 1640345 RLE pairs, PSNR: 39.84560230969351
    Mini-JPEG QF 50 -> size: 762641 RLE pairs, PSNR: 33.799092694091065
    Mini-JPEG QF 10 -> size: 300790 RLE pairs, PSNR: 28.272746948762336
    vs.
    FFmpeg q 2 -> size: 1027901 bytes, PSNR: 41.62
    FFmpeg q 10 -> size: 308817 bytes, PSNR: 32.51
    FFmpeg q 28 -> size: 149799 bytes, PSNR: 28.29
    FFmpeg q 31 -> size: 141526 bytes, PSNR: 27.91

    Our MiniJPEG loses... Our size is in RLE pairs, so we have to count around 2 bytes
    per pair. For example, for the same PSNR (28.3 dB) FFmpeg q 28 needs 150 KB and we
    need approx. 600 KB. This is because our RLE stores a count for every value, even
    when it only appears once, and we didn't use the Huffman coding.
    """

    # Visualize the FFmpeg b/w version with the hardest compression (q 31) vs. the
    # original image:
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    axes[0].imshow(y, cmap="gray")
    axes[0].set_title("Original Y")
    axes[1].imshow(Image.open(OUTPUT / "ffmpeg_q31.jpg"), cmap="gray")
    axes[1].set_title("FFmpeg q 31")
    plt.show()

    """
    Zooming in, the 8x8 blocks are clearly visible in the water and in the dark areas of
    the trees, the texture of the leaves is lost, but the big shapes (trees, boat,
    person) are still easy to recognize because JPEG keeps the low frequencies.
    """
