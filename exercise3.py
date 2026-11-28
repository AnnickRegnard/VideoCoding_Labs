"""
Test for Exercise 3:

1. Saves the amazonas image in 4:4:4, 4:2:2, 4:2:0 and 4:1:1 with the commands
(run by this script; the .yuv files are written to output/)...
ffmpeg -y -i images/amazonas.jpg -pix_fmt yuv444p output/amazonas_444.yuv
ffmpeg -y -i images/amazonas.jpg -pix_fmt yuv422p output/amazonas_422.yuv
ffmpeg -y -i images/amazonas.jpg -pix_fmt yuv420p output/amazonas_420.yuv
ffmpeg -y -i images/amazonas.jpg -pix_fmt yuv411p output/amazonas_411.yuv
Then compares their sizes.

2. Converts the amazonas image to YUV. Applies a Gaussian blur only to Y in one copy,
and only to U and V in another, to see which loss is more noticeable.
"""

import os
import subprocess
from pathlib import Path
from humanize import naturalsize
from first_seminar import ColorTranslator, require_ffmpeg
import numpy as np
from PIL import Image, ImageFilter
from matplotlib import pyplot as plt

# Paths relative to this file, so the script works from any working directory
IMAGES = Path(__file__).resolve().parent / "images"
# Generated (regenerable) files go here; the folder is git-ignored
OUTPUT = Path(__file__).resolve().parent / "output"


if __name__ == "__main__":
    # 1. Generate the raw YUV files (not stored in the repo: ~28 MB in total)
    require_ffmpeg()
    OUTPUT.mkdir(exist_ok=True)
    for fmt in ["444", "422", "420", "411"]:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(IMAGES / "amazonas.jpg"),
                "-pix_fmt",
                f"yuv{fmt}p",
                str(OUTPUT / f"amazonas_{fmt}.yuv"),
            ],
            check=True,
        )

    size411 = os.stat(OUTPUT / "amazonas_411.yuv").st_size
    size420 = os.stat(OUTPUT / "amazonas_420.yuv").st_size
    size422 = os.stat(OUTPUT / "amazonas_422.yuv").st_size
    size444 = os.stat(OUTPUT / "amazonas_444.yuv").st_size

    print("size of 4:4:4 is " + naturalsize(size444))
    print("size of 4:2:2 is " + naturalsize(size422))
    print("size of 4:2:0 is " + naturalsize(size420))
    print("size of 4:1:1 is " + naturalsize(size411))

    img = np.asarray(Image.open(IMAGES / "amazonas.jpg").convert("RGB"))

    yuv = ColorTranslator(img).rgb_to_yuv()
    c1 = yuv.copy()
    c2 = yuv.copy()

    blur = ImageFilter.GaussianBlur(radius=8)

    c1[:, :, 0] = np.asarray(Image.fromarray(c1[:, :, 0]).filter(blur))
    c2[:, :, 1] = np.asarray(Image.fromarray(c2[:, :, 1]).filter(blur))
    c2[:, :, 2] = np.asarray(Image.fromarray(c2[:, :, 2]).filter(blur))

    rgb1 = ColorTranslator(c1).yuv_to_rgb()
    rgb2 = ColorTranslator(c2).yuv_to_rgb()

    fig, axes = plt.subplots(1, 3, figsize=(10, 5))

    axes[0].imshow(rgb1)
    axes[0].set_title("Blur in Luma")
    axes[0].axis("off")

    axes[1].imshow(rgb2)
    axes[1].set_title("Blur in Chromas")
    axes[1].axis("off")

    axes[2].imshow(img)
    axes[2].set_title("Original Image")
    axes[2].axis("off")

    plt.tight_layout()
    plt.show()

    """
    Blurring luma (Y) is immediately noticeable because the human eye is much more
    sensitive to brightness and fine spatial detail than to color. JPEG and video codecs
    exploit this by subsampling or compressing chroma (U, V) more aggressively, saving
    significant bandwidth and storage with minimal perceived quality loss.
    """
