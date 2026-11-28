# VideoCoding_Labs

## Setup & run

Tested with **Python 3.15.2** and **FFmpeg 9.0.2** (full build, which includes
the `libopenjpeg` JPEG 2000 encoder needed by Exercise 9) on Windows 11.

1. Install FFmpeg and make sure `ffmpeg -version` works in a terminal (it
   must be on the `PATH`). The scripts stop with a clear error if it is not.
2. Create a virtual environment and install the pinned dependencies:

   ```bash
   python -m venv venv
   venv\Scripts\activate          # Windows  (Linux/macOS: source venv/bin/activate)
   pip install -r requirements.txt
   ```

3. Run any exercise with `python exerciseN.py`. Paths are relative to the
   script, so they can be started from any folder. Input images are read from
   `images/`; everything the scripts generate is written to `output/`
   (git-ignored, created automatically).

| Exercise | Command | What it does |
|---|---|---|
| 1 | – | FFmpeg installation (screenshots below) |
| 2 | `python exercise2.py` | RGB → YUV → RGB round trip, shows the Y/U/V channels |
| 3 | `python exercise3.py` | Generates the 4:4:4 / 4:2:2 / 4:2:0 / 4:1:1 `.yuv` files with FFmpeg and compares sizes; blur in luma vs chroma |
| 4 | `python exercise4.py` | 1/8 downscale with FFmpeg: bicubic vs nearest-neighbour |
| 5 | `python exercise5.py` | Zigzag scan and its inverse on an 8×8 matrix |
| 6 | `python exercise6.py` | DCT, quantization at QF 90/50/10, inverse DCT and MSE |
| 7 | `python exercise7.py` | RLE encode/decode and Huffman coding of the RLE output |
| 8 | `python exercise8.py` | Mini-JPEG on the Y channel vs FFmpeg JPEG (size and PSNR) |
| 9 | `python exercise9.py` | DWT subbands; JPEG vs JPEG 2000 at the same file size (PSNR/SSIM) |

The shared classes are in `first_seminar.py`. Unit tests: `python -m pytest -v`
(tests that need FFmpeg are skipped if it is not installed).


## Exercise 10 – AI code review

The AI code review ([AI_REVIEW.md](https://github.com/AnnickRegnard/VideoCoding_Labs/blob/ai-review/AI_REVIEW.md)), the AI-generated unit tests and the code changes we accepted from the review are on the [`ai-review`](https://github.com/AnnickRegnard/VideoCoding_Labs/tree/ai-review) branch.
The `main` branch keeps our original code for exercises 1–9.


# Screenshots

## 1. Install FFmpeg

ffmpeg -version:

![alt text](images/image-2.png)

ffmpeg -codecs:

![alt text](images/image-1.png)

## 9. DWT: JPEG vs JPEG2000 battle

Comparison of artifacts:

![alt text](images/image.png)