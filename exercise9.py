import os
import subprocess
from pathlib import Path
import numpy as np
import pywt
from PIL import Image
from matplotlib import pyplot as plt
from first_seminar import require_ffmpeg

# Paths relative to this file, so the script works from any working directory
IMAGES = Path(__file__).resolve().parent / "images"
# Generated (regenerable) files go here; the folder is git-ignored
OUTPUT = Path(__file__).resolve().parent / "output"


class DWT:
    """Encode and decode a grayscale image with the DWT (PyWavelets)."""

    def __init__(self, wavelet="haar"):
        self.wavelet = wavelet

    def encode(self, image):
        LL, (LH, HL, HH) = pywt.dwt2(image.astype(float), self.wavelet)
        return LL, LH, HL, HH

    def decode(self, LL, LH, HL, HH, shape=None):
        """Inverse DWT. For odd image sizes the inverse transform is one
        row/column larger than the original; pass the original `shape`
        (rows, columns) to crop the result back to it."""
        image = pywt.idwt2((LL, (LH, HL, HH)), self.wavelet)
        if shape is not None:
            image = image[: shape[0], : shape[1]]
        return np.clip(np.round(image), 0, 255).astype(np.uint8)


def ffmpeg_metric(metric, compressed, original):
    """Run the FFmpeg psnr or ssim filter and return its average value."""
    cmd = [
        "ffmpeg",
        "-i",
        str(compressed),
        "-i",
        str(original),
        "-lavfi",
        metric,
        "-f",
        "null",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    key = "average:" if metric == "psnr" else "All:"
    for line in res.stderr.splitlines():
        if "Parsed_" + metric in line:
            return float(line.split(key)[1].split()[0])
    raise RuntimeError(
        f"FFmpeg did not report a {metric} value for " f"{compressed} vs {original}"
    )


if __name__ == "__main__":
    require_ffmpeg()
    OUTPUT.mkdir(exist_ok=True)
    # Grayscale image cropped to even size
    img = np.asarray(Image.open(IMAGES / "amazonas.jpg").convert("L"))
    img = img[: img.shape[0] - img.shape[0] % 2, : img.shape[1] - img.shape[1] % 2]
    original = OUTPUT / "amazonas_gray.png"
    Image.fromarray(img).save(original)

    """
    DWT encode, show subbands and decode
    """
    dwt = DWT()
    LL, LH, HL, HH = dwt.encode(img)

    fig, axes = plt.subplots(2, 2, figsize=(10, 7))
    axes[0, 0].imshow(LL, cmap="gray")
    axes[0, 0].set_title("LL")
    axes[0, 1].imshow(np.abs(LH), cmap="gray", vmax=50)
    axes[0, 1].set_title("LH")
    axes[1, 0].imshow(np.abs(HL), cmap="gray", vmax=50)
    axes[1, 0].set_title("HL")
    axes[1, 1].imshow(np.abs(HH), cmap="gray", vmax=50)
    axes[1, 1].set_title("HH")
    for ax in axes.flat:
        ax.axis("off")
    plt.show()

    decoded = dwt.decode(LL, LH, HL, HH, shape=img.shape)
    print("DWT decoded image equal to original:", np.array_equal(img, decoded))

    """
    JPEG vs JPEG2000 at the same file size
    """

    jpg = OUTPUT / "battle.jpg"
    j2k = OUTPUT / "battle.jp2"

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(original),
            "-q:v",
            "31",
            "-update",
            "1",
            str(jpg),
        ],
        check=True,
    )

    def encode_j2k(level):
        """Encode the original as JPEG2000 and return the file size."""
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(original),
                "-c:v",
                "libopenjpeg",
                "-compression_level",
                str(level),
                "-update",
                "1",
                str(j2k),
            ],
            check=True,
        )
        return os.path.getsize(j2k)

    # Using raw size / JPEG size as compression_level gives a JPEG2000 about
    # half the JPEG size (FFmpeg's libopenjpeg does not treat the value as the
    # exact ratio), so search for the level whose file size is closest to the
    # JPEG. The size gets smaller as the level grows, so bisection works.
    target = os.path.getsize(jpg)
    ratio = round(img.size / target)
    lo, hi = 1, 4 * ratio
    while lo < hi:  # smallest level whose file is not larger than the JPEG
        mid = (lo + hi) // 2
        if encode_j2k(mid) > target:
            lo = mid + 1
        else:
            hi = mid
    candidates = [lvl for lvl in (lo - 1, lo) if lvl >= 1]
    level = min(candidates, key=lambda lvl: abs(encode_j2k(lvl) - target))
    encode_j2k(level)

    print("JPEG size:", os.path.getsize(jpg), "bytes")
    print(
        "JPEG2000 size:", os.path.getsize(j2k), "bytes", f"(compression_level {level})"
    )

    print(
        "\nJPEG -> PSNR:",
        ffmpeg_metric("psnr", jpg, original),
        "SSIM:",
        ffmpeg_metric("ssim", jpg, original),
    )
    print(
        "JPEG2000 -> PSNR:",
        ffmpeg_metric("psnr", j2k, original),
        "SSIM:",
        ffmpeg_metric("ssim", j2k, original),
    )

    # Zoomed crop to see the artifacts:
    crop = (slice(900, 1100), slice(400, 700))
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    images = [
        img,
        np.asarray(Image.open(jpg).convert("L")),
        np.asarray(Image.open(j2k).convert("L")),
    ]
    titles = ["Original", "JPEG", "JPEG2000"]
    for ax, im, title in zip(axes, images, titles):
        ax.imshow(im[crop], cmap="gray", vmin=0, vmax=255)
        ax.set_title(title)
        ax.axis("off")
    plt.show()

    """
    If JPEG2000 wins, why is everyone still using JPEG? Because when JPEG2000
    came out (2000) JPEG was already supported everywhere: cameras, browsers,
    operating systems etc. JPEG2000 is also more complex and slower to encode and
    decode, there were doubts about patents at the start, and most browsers never
    supported it. So it stayed in specific fields like digital cinema and
    medical imaging, and for normal use JPEG was good enough.
    """
