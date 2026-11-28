# AI Review – Seminar 1 "Build your own JPEG" (Exercise 10)

## 1. Context

| Item | Value |
|---|---|
| AI tool | Claude Code (Anthropic CLI agent), run on Windows 11 |
| Model | Claude Opus 5.5 (`claude-opus-5-5`) |
| Date | 2026-11-28 |
| Commit reviewed | `303830521701952f7033b365c4764e1dd00acbd6` (branch `main`, "added the images folder") |
| Working branch | `ai-review` |
| Scope | `first_seminar.py` (classes `ColorTranslator`, `DCTQuantization`, `Node`; functions `build_huffman_tree`, `generate_huffman_codes`) and the exercise scripts `exercise2.py` – `exercise9.py`. Exercises 1–9 were written by the student without AI. `README.md`, `requirements.txt` and `images/` are not reviewed as code. |

The accept/reject decisions, the test-failure verdicts and a draft of section 8 were discussed with a second AI assistant (Claude, chat) and then checked and edited by me.

## 2. Prompts used

### Prompt 1

```text
This is a university lab (Video Coding, Seminar 1 "Build your own JPEG"). Exercises 1-9 were written by me without AI. Exercise 10 asks for an AI code review and AI-generated unit tests, delivered in an AI_REVIEW.md file.

Rules for this whole session:
- Do NOT modify any existing source file unless I explicitly approve a specific suggestion ID.
- Work on a new git branch called "ai-review". Make small commits with clear messages.
- Every prompt I send you in this session must be copied VERBATIM into AI_REVIEW.md under "2. Prompts used", numbered, including this one.
- Never write my opinions or decisions for me. Where my judgement is needed, write "TODO (student)".

Now:
1. Explore the repository and list each file, class and public method, with a one-line summary of each.
2. Create AI_REVIEW.md in the repo root with these sections:
   1. Context (AI tool and model, date, commit hash of the code reviewed, scope)
   2. Prompts used
   3. Code review (AI output)
   4. Suggestions: decision table (columns: ID | Suggestion | File/line | Accepted/Rejected | Why)
   5. Unit tests (what is covered, how to run them)
   6. Test results and failures: whose fault?
   7. Changes applied (commit list)
   8. Critical reflection
3. Fill in section 1 with the current commit hash (git rev-parse HEAD) and today's date, then commit.
```

### Prompt 2

```text
Do a thorough code review of the whole repository. Do NOT change any code. Check in particular:
- Correctness against the theory: BT.601 RGB<->YUV coefficients, offsets, rounding and clipping to [0,255]; zigzag order and its inverse; DCT-II/IDCT normalisation (orthonormal?) and level shift (-128); quantization with the standard JPEG luminance table and how the quality factor (1-100) scales it, including edge cases Q=1 and Q=100; RLE edge cases (empty input, all zeros, trailing zeros, a single value); DWT perfect reconstruction; PSNR computation (data type, MAX=255, identical images).
- FFmpeg calls via subprocess: argument lists vs shell=True, error handling (check=True / return codes), paths with spaces, overwriting files (-y), what happens if FFmpeg is not installed.
- Readability: comments, docstrings, naming, PEP8 (run flake8 or pycodestyle if available and report the counts).
- Structure and reproducibility: duplicated code, hardcoded paths, a missing requirements.txt, large binary files in the repo.

Write the output into section 3 of AI_REVIEW.md as a numbered list of suggestions (S1, S2, ...). For each one give: file and line, severity (bug / risk / style), what you found, why it matters, and the change you propose. Pre-fill the section 4 table with the IDs and suggestions, and put "TODO (student)" in the Accepted/Rejected and Why columns. Commit.
```

### Prompt 3

```text
Write pytest unit tests covering EVERY class and EVERY public method in the repository.
- Put them in a tests/ folder, one test file per class. Add a conftest.py if needed so the imports work.
- Prefer tests based on properties and known values over copying my implementation's output. For example: white/black/grey RGB give the expected Y,U,V; the RGB->YUV->RGB round trip stays within a stated tolerance; zigzag of an 8x8 matrix numbered 0..63 matches the known JPEG order; inverse_zigzag(zigzag(M)) == M; the DCT of a constant block has only a DC coefficient; IDCT(DCT(B)) is close to B; lower quality gives more zero high-frequency coefficients; RLE decode(encode(x)) == x, including edge cases; DWT reconstruction is close to the input; PSNR of identical images is inf (or however my code handles it).
- Tests that need FFmpeg must use @pytest.mark.skipif(shutil.which("ffmpeg") is None, ...), generate tiny test images in tmp_path, and never add image files to the repo.
- Every tolerance must have a comment explaining why that value was chosen.
- Do NOT modify the source code to make the tests pass.
- Add pytest (and any other test dependencies) to requirements.txt.
Fill in section 5 of AI_REVIEW.md with a table (test file | class/method | what is checked) and the command to run the tests. Commit.
```

### Prompt 4

```text
Run: python -m pytest -v
Paste the summary (passed/failed/skipped) into section 6 of AI_REVIEW.md, with the date and commit hash.
For EACH failing test, do NOT fix anything. Write:
- the test name and the assertion error,
- evidence for both hypotheses: (A) a bug in the student's code, or (B) a wrong test (wrong expected value, unrealistic tolerance, misread specification), or (C) the environment,
- which hypothesis you think is more likely, and why.
Leave a "Verdict (student): TODO" line under each failure. Commit.
```

### Prompt 5

```text
These are my decisions. Copy my reasons VERBATIM into the section 4 table and do not add any of your own:

- S1: ACCEPTED — This is a real bug: with more than 64 values the loop never ends, and it changes the caller's list as a side effect. A precomputed zigzag index order with a length check is simpler and always ends.
- S2: ACCEPTED — An empty input is a valid edge case, and an encoder should return an empty list instead of crashing.
- S3: ACCEPTED — Silently dropping an odd trailing element hides corrupted data. Raising a ValueError on odd length and casting counts with int() makes the decoder robust.
- S4: PARTIALLY ACCEPTED — Exercise 7 asks for generic RLE of a series of values, and Exercise 8 depends on its current interface, so I keep the implementation. I only add a comment explaining that real JPEG uses (zero-run, value) pairs plus an EOB symbol.
- S5: ACCEPTED — The slides define the quality factor as 1-100. Q=0 crashes with ZeroDivisionError and out-of-range values silently act like Q=100, so I raise a ValueError outside 1-100.
- S6: REJECTED — The assignment does not require bit-exact libjpeg tables. The differences are rounding of individual table entries with a negligible effect on PSNR. Matching libjpeg would not make the Exercise 8 comparison fairer either, because FFmpeg's -q:v does not use the IJG 1-100 quality scale.
- S7: ACCEPTED — The AI is right: the main cause of the round-trip error is storing YUV as uint8 and the studio range (Y uses 220 levels instead of 256), which maps several RGB values to the same YUV value. Coefficient rounding is secondary. I rewrite the comment myself.
- S8: ACCEPTED — PNGs with an alpha channel or in grayscale would break the colour methods. Adding .convert("RGB") when loading and a shape check is cheap and prevents confusing errors.
- S9: ACCEPTED — About 100 s per quality factor makes Exercise 8 impractical. C @ X @ C.T is still my own DCT, because I build the DCT matrix C myself from the DCT-II formula, so it keeps the "write it yourself" extra points. I keep the matrix construction commented so the formula stays visible.
- S10: ACCEPTED — Real images are not always multiples of 8. Padding by edge replication (as JPEG does) and cropping after decoding is the correct behaviour.
- S11: ACCEPTED — A block with only one symbol (for example all zeros) is common after quantization, and an empty code '' cannot be decoded. I give a single symbol the code '0' and handle empty input.
- S12: REJECTED — An infinite PSNR for identical images is mathematically correct, and the RuntimeWarning is harmless. It never happens in Exercise 8 because the compression is lossy, so extra code adds nothing.
- S13: REJECTED — The slides explicitly allow reporting the compressed size as "RLE symbols or bytes", and Huffman is only a bonus. I state the units clearly in the report so the comparison with FFmpeg's bytes is not misread.
- S14: ACCEPTED — The bonus asks for "Huffman coding of the RLE output". Coding the raw sequence does not follow the specification and makes the RLE step pointless in the bitstream.
- S15: ACCEPTED — Exercise 9 requires both files at the same size. Comparing a JPEG2000 that is half the size is a methodological error, so I tune compression_level until the sizes match.
- S16: PARTIALLY ACCEPTED — I keep the encode/decode names because they match the slide's wording ("encodes and decodes with the DWT") and the DCT class. The transform itself is what the exercise asks for, not compression. I accept cropping the reconstruction for odd sizes, since it must have the original shape.
- S17: ACCEPTED — Paths with spaces are common on Windows, and shell=True with f-strings breaks on them (and allows shell injection). Argument lists are the correct way to call FFmpeg from subprocess.
- S18: ACCEPTED — Silent failures are dangerous: if FFmpeg fails, ffmpeg_metric returns None and the report would contain wrong results without any error. check=True and an explicit check that FFmpeg is installed make failures visible.
- S19: ACCEPTED — Inputs and generated outputs should be separate, and the slides warn against uploading large files. Regenerable outputs go to a git-ignored output/ folder, and only the screenshots required for the delivery are kept in the repo.
- S20: ACCEPTED — The slides say PEP8 is a plus. I apply the formatter in one separate commit at the end so the functional changes stay easy to review in the history.
- S21: PARTIALLY ACCEPTED — Class names like DCT and MiniJPEG are PEP8-compliant (CapWords, with acronyms in capitals), so I keep them. Methods must be snake_case, so I rename RLE/RLE_decoder to rle_encode/rle_decode and update every caller and test.
- S22: ACCEPTED — Without a __main__ guard, importing a script runs it, including FFmpeg calls. Moving the explanations into real module docstrings is also cheap and correct.
- S23: REJECTED — exercise5.py is a demo script meant to print and show the result. Correctness checks belong in the pytest suite, which now covers zigzag and inverse_zigzag.
- S24: ACCEPTED — Truncating with astype(int) instead of rounding is a real error in quantization (JPEG rounds to the nearest integer). The f-strings without placeholders and the unused variable are trivial clean-ups.
- S25: ACCEPTED — Importing scipy.fft explicitly is clearer and does not depend on the SciPy version loading submodules on demand.
- S26: ACCEPTED — Extracting the quality scaling into one helper removes duplicated code, and the S5 validation then lives in a single place.
- S27: PARTIALLY ACCEPTED — Paths relative to the working directory break when the scripts are run from another folder, so I build them from Path(__file__). I keep the fixed crop in Exercise 9 because it is deliberate: it zooms into the region where blocking and ringing are visible for the screenshots.
- S28: ACCEPTED — Reproducibility: anyone grading the repo must be able to run it. I pin the dependency versions and document the FFmpeg version and how to run each exercise in the README.
- S29: ACCEPTED — The slides ask not to upload large files. I remove the regenerable .yuv files from the repo and git-ignore them and .vs/. I do not rewrite the git history, because the history is part of the evaluation.

Test failures (section 6). Copy each verdict VERBATIM under the matching "Verdict (student)" line:
- F1 (resize with spaces in path): MY FAULT — The AI's diagnosis is correct: the input path is not quoted, and running the command by hand confirmed it. This is the same bug as S17 and is fixed by switching to argument lists.
- F2 (inverse_zigzag modifies its input): MY FAULT — I do not accept the AI's option of documenting the behaviour to turn it into a wrong test. A function that silently empties the caller's list is a hidden side effect, not a feature. It is fixed by S1, which no longer uses pop(0).
- F3 (inverse_zigzag with 65 values): MY FAULT — The infinite loop is a real bug in my code, and the timing evidence rules out the environment. It is fixed by S1 (precomputed order plus a length check).
- F4 (RLE round trip on empty input): MY FAULT — Even if no exercise calls it with an empty list, a general-purpose encoder must not crash on a valid input. It is fixed by S2.
- F5a (Q = -5): MY FAULT — A negative quality behaving like the best quality is wrong under any convention. It is fixed by S5.
- F5b (Q = 101, 150): MY FAULT — I reject the AI's verdict that the test is wrong. In S5 I decided that values outside the 1-100 range given in the slides must raise a ValueError instead of being clamped, and the test checks exactly that. The AI's libjpeg argument is also inconsistent: libjpeg clamps Q <= 0 to 1 too, yet the AI blamed my code for Q = -5. Raising an error and clamping are both valid designs; I chose raising, and the code must follow it. It is fixed by S5.
- F6 (Huffman single symbol): MY FAULT — The behaviour comes from the GeeksforGeeks code I cited, but copying is only allowed if I understand it, so the bug is my responsibility. An empty code cannot be decoded. It is fixed by S11.
Summary for section 6: all failing tests were caused by my code, none by the AI's tests. The AI-generated tests found real edge-case bugs, but I rejected one of the AI's own verdicts (F5b).

Now apply ONLY the accepted suggestions (including the accepted part of the partially accepted ones). Do NOT modify any test: none of the failures was the AI's fault. The only exception is S21, where you update the method names in the tests and nothing else. Make one commit per suggestion, with the ID in the message (e.g. "S3: validate RLE_decoder input"). Apply S20 (formatter) last. For S21, update every caller and test in the same commit. Then run python -m pytest -v again and add the new result to section 6 next to the first run (before/after), showing which suggestion fixed each failure F1-F6. If any test still fails, do NOT fix it: report it to me. Finally, list the commits in section 7.

Also add this sentence to section 1: "The accept/reject decisions were discussed with a second AI assistant (Claude, chat) and then checked by me against the code."
```

### Prompt 6

```text
Do NOT change any of my answers to the exercise questions: no explanatory comments, conclusion texts, "Results" comments or README text in any exercise file, and do not overwrite images/image.png. Only change what this prompt explicitly asks for.

1. Corrected decisions. Replace these three rows in the section 4 table with my reasons VERBATIM:
- S19: PARTIALLY ACCEPTED — Inputs and generated outputs should be separate, and the slides warn against uploading large files, so regenerable outputs now go to a git-ignored output/ folder. I do not apply the part that adds the input file name to the resize output names, because it would break two existing tests and does not fix a bug.
- S21: ACCEPTED — DCT and inv_DCT are methods and MiniJPEG is a function, not classes, so PEP8 requires snake_case for all of them. I rename DCT→dct, inv_DCT→inverse_dct, RLE→rle_encode, RLE_decoder→rle_decode, RLE_frequencies→rle_frequencies and MiniJPEG→mini_jpeg, and keep the current class structure.
- S24: ACCEPTED — The quantization already rounds. The astype(int) only affects the printed reconstructed block, but truncating there shows values up to 1 lower than the real reconstruction, so rounding makes the printout correct. The f-strings without placeholders and the unused variable are trivial clean-ups.
Apply the remaining S21 renames (inv_DCT, RLE_frequencies, MiniJPEG and DCT if not already done) in one commit "S21: remaining snake_case renames", updating every caller and the method names in the tests and nothing else.

2. Unused import in the tests: this one is the AI's code, so remove it (one commit "tests: remove unused import"). Do not change anything else in the tests.

3. Exercise 9 investigation. Report only: do not commit code changes and do not edit my conclusion text.
- First run ffmpeg -h encoder=<the JPEG2000 encoder my code uses> and confirm which wavelet it uses by default and which option selects the 9/7 (irreversible) wavelet. Quote the relevant help lines.
- Then, in a temporary script in output/ (not committed), repeat the comparison with the 9/7 wavelet, tuning the setting until the JPEG2000 file is within 3% of the JPEG size. Report the file sizes, PSNR and SSIM for: (a) the old half-size JPEG2000, (b) the current equal-size 5/3 result, (c) the equal-size 9/7 result, next to the JPEG.
- Save comparison crops of each into output/ and tell me which screenshot I would need to retake. I will decide what to change in exercise9.py and in my conclusion myself.

4. Exercise 8: keep the crop to a multiple of 8 (I agree it keeps the results comparable) and keep my "Results" comment as it is. In section 7, document that S9 changed the results very slightly (for example 1,640,345 → 1,640,341 RLE pairs, PSNR under 0.001 dB) and that the comment shows the numbers from before the change.

5. S7 stays as "TODO (student)". I will rewrite that comment myself.

6. Section 7.4: keep your notes (the -update warning, .yuv files still in the history, Black in a temporary environment), and remove the unused-import note once step 2 is done.

Then run python -m pytest -v and flake8, update the "after" results in section 6 and the commit list in section 7, and list everything still marked TODO (student).
```

### Prompt 7

```text
Do NOT change any of my answers to the exercise questions, and do not change any code or tests in this step. Only edit AI_REVIEW.md, apart from the S7 commit below.

1. S7: I have rewritten the round-trip comment in exercise2.py myself. Do not change its content. Commit it as "S7: rewrite round-trip comment (student)", mark S7 as applied in section 7, and remove it from the TODO list.

2. N1 (Exercise 9): add this decision to section 7 VERBATIM:
"N1: REJECTED — I keep FFmpeg's default JPEG2000 settings, because Exercise 9 asks to compare the codecs as FFmpeg provides them, and tuning the wavelet type is beyond the scope of the exercise. My conclusion paragraph answers why JPEG is still used everywhere (compatibility, hardware support, decoding cost), which does not depend on which codec wins at this particular size. Known limitation: my conclusion text and images/image.png were produced with the earlier comparison, where the JPEG2000 file was about half the JPEG size. After S15, at equal size (JPEG2000 159,814 B vs JPEG 156,850 B) with FFmpeg's default reversible 5/3 wavelet, JPEG2000 scores lower (PSNR 29.25 vs 31.98 dB, SSIM 0.856 vs 0.929). This is probably because the 5/3 wavelet is designed for lossless coding, while lossy JPEG2000 normally uses the 9/7 wavelet."

3. Write section 8 (Critical reflection) with this text VERBATIM:
"## 8. Critical reflection

The AI was most useful for edge cases. All six failing tests (F1-F6) were caused by my code, not by the AI's tests: an unquoted input path, an infinite loop and a hidden side effect in inverse_zigzag, a crash on empty RLE input, no validation of the quality factor, and an undecodable Huffman code for a single symbol. None of them affected the results of the exercises, which is exactly why I had not found them myself.

The AI was weakest at the context of the assignment. Several suggestions contradicted or ignored what the slides ask for: reporting real Huffman bits when the slides allow RLE symbols (S13), adding asserts to a demo script that the test suite already covers (S23), and bit-exact libjpeg tables that the exercise does not require (S6). Its diagnosis of the failures also needed checking: for F5b it called its own test wrong using a libjpeg argument that contradicts its own verdict on F5a, and for F2 it offered to document a side effect instead of fixing it. I rejected both.

Being critical also applied to my own side. Two of my first reasons (S21, S24) were wrong about the code, and they were only corrected after checking them against the actual files. The most important lesson came from S15: once the JPEG2000 comparison was made fair (equal file size), the result changed. That showed me that a benchmark is only meaningful if the conditions are controlled, and that accepting a 'small' methodological suggestion can change a conclusion."

4. In section 1, replace the disclosure sentence with: "The accept/reject decisions, the test-failure verdicts and a draft of section 8 were discussed with a second AI assistant (Claude, chat) and then checked and edited by me."

Commit with the message "AI_REVIEW: S7 applied, N1 decision, critical reflection", then list anything still marked TODO (student).
```

## 3. Code review (AI output)

> Everything in this section was written by the AI. It describes the code at commit `3038305`. No repository file was changed during the review.

### 3.0 How the review was done

- I read every tracked file (`first_seminar.py`, `exercise2.py`–`exercise9.py`, `README.md`, `requirements.txt`, `.gitignore`, `images/`).
- I tested the claims below by running throwaway scripts that call the lab code directly. The scripts ran with the project's `venv` (Python 3.15.2, numpy 2.5.5, scipy 1.18.1, Pillow 13.0.0, PyWavelets 1.10.0, matplotlib 3.11.2, humanize 4.17.0) and FFmpeg 9.0.2. They were kept outside the repo, in the AI session's temporary folder, and are not committed. Where a finding says "verified", it was run; otherwise it comes from reading the code.
- flake8 and pycodestyle were not installed in the project venv. I installed them in a separate temporary venv (flake8 7.5.0 / pycodestyle 2.15.0), so the project environment was not touched.
- Severity: **bug** = wrong result or crash on a realistic input; **risk** = works now but is fragile, misleading or not reproducible; **style** = readability or PEP 8.

### 3.1 What was checked and found correct

These were verified and need no change. They are listed so the suggestions below are not read as "everything is wrong":

- **BT.601 forward coefficients and offsets** (`first_seminar.py` L31–33) are the standard studio-range ("video range") matrix. White maps to (235, 128, 128) and black to (16, 128, 128), as expected.
- **Zigzag order** (`zigzag`, L57–73): on the 1..64 matrix it gives exactly the JPEG order hard-coded in `exercise5.py` L27. **`inverse_zigzag`** rebuilds the 8×8 matrix exactly from a 64-element list.
- **DCT-II** (`DCT`, L138–151) is orthonormal (α(0)=√(1/8), α(k)=√(2/8)) with the −128 level shift. Its output equals `scipy.fft.dctn(block − 128, norm='ortho')` to floating-point precision. `inv_DCT(DCT(x))` gives back `x`, and a flat block of 128 has DC = 0.
- **QY** (L8–17) is the standard JPEG luminance table (ITU-T T.81, Annex K). The quality-factor formula (S = 5000/Q for Q<50, 200−2Q otherwise, clipped to [1, 255]) gives Q=1 → all entries 255 and Q=100 → all entries 1. That is the expected behaviour at both ends. At Q=100, quantization is not lossless: rounding still leaves a maximum coefficient error of about 0.48.
- **RLE edge cases** that already work: a single value `[5]` → `[5, 1]`; all zeros (64×0) → `[0, 64]`; trailing zeros `[3,1,0,0,0,0]` → `[3,1,1,1,0,4]`.
- **DWT perfect reconstruction** (`exercise9.py` `DWT`): exact for Haar and for db4 on even-sized images. With odd sizes the output grows by one row/column, but the overlapping part is exact. The script crops to even size first, so the real run is exact.
- **PSNR** (`exercise8.py` L46–48) converts to float before subtracting, so there is no uint8 wrap-around, and it uses MAX = 255.
- **Exercise 6 numbers** are reproducible: 35 / 44 / 57 zeros and MSE 6.35 / 35.77 / 175.36, matching the comment in `exercise6.py` L53–58.
- `generate_huffman_codes` uses `huffman_codes=None` and not a mutable `{}` default, so there is no shared-default bug.

### 3.2 Suggestions

#### Correctness against the theory

**S1 – `first_seminar.py` L75–94 (`inverse_zigzag`) – bug**
- *Found:* `inverse_zigzag` has three problems, all verified:
  - With more than 64 values it never stops: once diagonal 14 is passed, no cell matches, but the list is never emptied. A 65-element list was still running after 2 s.
  - It calls `.pop(0)`, so a numpy array as input raises `AttributeError`.
  - It empties the caller's list as a side effect. In `exercise5.py`, `zigzagged` is empty after the call.
  - With fewer than 64 values it silently fills the rest with zeros.
- *Why it matters:* A hang is the worst kind of failure in a pipeline. The side effect is surprising. It works in `exercise8.py` only because L31 passes a fresh `list(...)` each time.
- *Proposed change:* Build the index order once, e.g. `order = zigzag(np.arange(64).reshape(8, 8))`, and fill `matrix.flat[order] = values`. Check `len(values) == 64` and raise `ValueError` if not. Do not change the input.

**S2 – `first_seminar.py` L96–109 (`RLE`) – bug**
- *Found:* `RLE([])` raises `IndexError: list index out of range` at L107 (`zigzag[-1]`). Verified.
- *Why it matters:* The prompt lists empty input as an edge case. An encoder should return an empty encoding, not crash.
- *Proposed change:* Add `if len(zigzag) == 0: return []` at the start.

**S3 – `first_seminar.py` L111–118 (`RLE_decoder`) – risk**
- *Found:* (a) An odd-length input such as `[1, 2, 3]` silently drops the last element and returns `[1, 1]`. (b) Counts that are floats (`2.0`, or `np.float64` after a round trip through a numpy array) raise `TypeError: can't multiply sequence by non-int`. (c) Empty input returns a float64 array, whatever the value type. All verified.
- *Why it matters:* Corrupted or reshaped RLE data is not detected and can make the decoder crash.
- *Proposed change:* Raise `ValueError` when `len(rle) % 2 != 0`, and use `int(count)`.

**S4 – `first_seminar.py` L96–109 (`RLE`) – risk (theory)**
- *Found:* The RLE stores a `(value, count)` pair for every run, including runs of length 1. Real baseline JPEG codes AC coefficients as `(zero-run, value)` symbols and ends with an End-Of-Block (EOB) marker once the rest of the block is zero. The DC coefficient is coded separately as a difference from the previous block.
- *Why it matters:* Blocks with many non-repeated values get bigger, not smaller. This is the main reason for the size gap the student reports in `exercise8.py` L84–88. The student already notes this in that comment.
- *Proposed change:* Optionally add a JPEG-style `(run_of_zeros, value)` + EOB variant, or state clearly in the docstring that this is a generic RLE and not JPEG's.

**S5 – `first_seminar.py` L157–175 (`quantization`, `dequantize`) – bug**
- *Found:* The quality factor is not validated. `Q = 0` raises `ZeroDivisionError`. Negative Q gives a negative table that is clipped to 1, so it silently behaves like Q=100. Q > 100 also silently behaves like Q=100. Verified.
- *Why it matters:* An invalid quality setting should fail loudly, not produce near-lossless output.
- *Proposed change:* Add `if not 1 <= qual_factor <= 100: raise ValueError(...)`.

**S6 – `first_seminar.py` L159–164 – risk (theory)**
- *Found:* The scaling uses float division (`5000 / Q`) and `np.round`, which rounds halves to the nearest even number. The IJG libjpeg reference uses integer arithmetic: `S = 5000 // Q` and `(QY*S + 50) // 100`. For 41 of the 100 quality values (e.g. Q = 4, 8, 9, 11–48, 65, 75, 85), the tables differ. Up to 38 of the 64 entries change, by at most 2. Verified by comparing both formulas for Q = 1..100. Q = 1, 10, 50, 90 and 100 are identical.
- *Why it matters:* "Quality 75" in this code does not give exactly the libjpeg/FFmpeg quality-75 table. This matters only if the results are compared with libjpeg at the same Q. The effect is small.
- *Proposed change:* If matching libjpeg is the goal, use the integer formula. Otherwise, document that it is the textbook float version.

**S7 – `first_seminar.py` L20–34, L38–50; `exercise2.py` L55–58 – style (comment accuracy)**
- *Found:* The coefficients are correct (see 3.1). The `exercise2.py` comment gives three reasons the round trip is not exact, but the experiment points mainly to one of them:
  - Doing the round trip in float, without the uint8 step, gives a maximum error of 0.21, which rounds back to the exact original.
  - With the uint8 YUV step (as in the code), the maximum error is 2 and the mean 0.40 per channel on random images. Verified.
  - So most of the loss comes from storing YUV as uint8 in the studio range. 256 RGB levels per channel are squeezed into 220 Y levels (16–235), so different RGB values must collapse onto the same YUV value. Exactness is impossible by counting, not just by precision.
  - The inverse factor 2.018 is used in some references and 2.017 in others. This is a minor point.
- *Why it matters:* The current comment's ranking of causes is slightly misleading.
- *Proposed change:* Mention the studio-range compression and the uint8 step as the main cause.

**S8 – `first_seminar.py` L24–28, L40–42; `exercise2.py` L14; `exercise3.py` L35 – risk**
- *Found:* `rgb_to_yuv`/`yuv_to_rgb` assume an H×W×3 array. A grayscale image raises `IndexError`. An RGBA image's alpha channel is silently dropped. `exercise2.py` and `exercise3.py` call `Image.open(...)` without `.convert("RGB")`, while `exercise8.py` L53 does convert. `ColorTranslator()` with no picture fails with a `TypeError` on `None`.
- *Why it matters:* The scripts only work because `amazonas.jpg` happens to be RGB.
- *Proposed change:* Add `.convert("RGB")` in the scripts and a shape check (`picture.ndim == 3 and picture.shape[2] >= 3`) in the methods.

**S9 – `first_seminar.py` L138–151 (`DCT`) – risk (performance)**
- *Found:* The 4-nested-loop DCT takes about 1.9 ms per 8×8 block, against about 0.014 ms for `scipy.fft.dctn` (about 130× slower). For the 1504×2336 Y channel in `exercise8.py` that is 54,896 blocks, so roughly 100 s of DCT per quality factor, and about 5 minutes for the three QFs. Measured.
- *Why it matters:* The main experiment is slow to run again. Also, the forward transform is hand-written while the inverse (`inv_DCT`, L155) uses SciPy, which is inconsistent.
- *Proposed change:* Use a vectorised matrix form, `C @ X @ C.T` with a precomputed 8×8 DCT matrix `C`. It is still "your own DCT" and as fast as SciPy. Alternatively, call `scipy.fft.dctn(..., norm='ortho')` and keep the loop version as a reference. Whether a hand-written DCT is required by the assignment is for the student to decide.

**S10 – `first_seminar.py` L140–147; `exercise8.py` L16–22 – risk**
- *Found:* `DCT()` assumes an exact 8×8 block. `MiniJPEG` slices `image[i:i+8, j:j+8]`, which is smaller at the right and bottom edges when the size is not a multiple of 8. `MiniJPEG` on a 12×12 image raises `IndexError`. Verified. `exercise8.py` avoids this by cropping (L55).
- *Why it matters:* The function is not reusable on arbitrary images, and cropping throws away edge pixels.
- *Proposed change:* In `MiniJPEG`, pad to a multiple of 8 (e.g. `np.pad(..., mode='edge')`) and crop after decoding. Assert the block shape in `DCT`.

**S11 – `first_seminar.py` L191–215 (Huffman) – bug**
- *Found:* With only one distinct symbol, the root is a leaf and its code is `''`. Verified: `{7: ''}`. The encoded bitstream is then empty and cannot be decoded, which happens for a uniform block. Empty input raises `IndexError` at L204.
- *Why it matters:* A uniform 8×8 block is a realistic input after quantization.
- *Proposed change:* If `len(pq) == 1`, return the code `{symbol: '0'}`. Raise `ValueError` on empty input.

**S12 – `exercise8.py` L46–48 (`psnr`) – risk**
- *Found:* For identical images, `mse = 0`, and the function returns `inf` with `RuntimeWarning: divide by zero encountered in scalar divide`. Verified.
- *Why it matters:* `inf` is the right mathematical value, but it currently happens by accident, with a warning.
- *Proposed change:* Add `if mse == 0: return float('inf')`.

**S13 – `exercise8.py` L28, L84–88 – risk (methodology)**
- *Found:* MiniJPEG size is counted in RLE pairs, while FFmpeg size is in bytes. The comment assumes "around 2 bytes per pair". In the code, each pair is a float64 value plus a Python int, and no bit-level coding is done.
- *Why it matters:* The size comparison in the conclusions depends on this assumed conversion.
- *Proposed change:* Measure actual bits by Huffman-coding the RLE symbols with the existing `build_huffman_tree`/`generate_huffman_codes`, and compare bits with bits. Or state clearly that the pair-to-byte figure is an estimate.

**S14 – `exercise7.py` L27–40 – risk (theory)**
- *Found:* `RLE_frequencies` adds up the counts, so the frequencies equal the raw symbol frequencies of `zigzagged`. L40 then Huffman-codes the original `zigzagged`, not the RLE output, so the RLE step does not change the bitstream. In JPEG, the run-length symbols are what get Huffman-coded.
- *Why it matters:* The demo does not show RLE and Huffman working together, even though the docstring suggests it does.
- *Proposed change:* Build the Huffman table over the RLE symbols (values and counts, or `(value, count)` pairs) and encode the RLE list.

**S15 – `exercise9.py` L73–79 – bug (methodology)**
- *Found:* The comparison assumes `-compression_level ratio` gives a JPEG2000 file about the same size as the JPEG. With FFmpeg 9.0.2 on the actual image, ratio = 22, JPEG = 156,850 B and JPEG2000 = 79,959 B, so the JP2 is about half the size. Verified by running the same two FFmpeg commands on a temporary copy. `-compression_level 44` gave 39,950 B. FFmpeg's libopenjpeg wrapper seems to treat the value as about twice the actual compression ratio.
- *Why it matters:* The "battle at the same file size" is not at the same file size. JPEG2000 gets about half the bits.
- *Proposed change:* Search for the level whose JP2 size is within a few percent of the JPEG size (a loop or bisection over `compression_level`), or set the level to about `ratio / 2`, and print both sizes. Whether this changes the written conclusion is for the student to judge.

**S16 – `exercise9.py` L9–21 (`DWT`) – style**
- *Found:* `encode` only does the transform, with no quantization or thresholding, so nothing is compressed. `decode` returns a larger array for odd input sizes (63×65 → 64×66). Verified.
- *Why it matters:* The names suggest a codec. The shape change is a trap if the class is reused.
- *Proposed change:* Rename or document it as "transform / inverse transform", and crop the output to the original shape, passing it in or storing it.

#### FFmpeg calls via `subprocess`

**S17 – `first_seminar.py` L54; `exercise4.py` L28–32; `exercise8.py` L68; `exercise9.py` L26, L71, L75–76 – risk**
- *Found:* Every call builds one string with an f-string and runs it with `shell=True`. The input path is not quoted in `resize` (L54), `exercise8.py` L68 or `exercise9.py`. `resize` on an input file in a folder with a space in its name fails with `CalledProcessError`. Verified.
- *Why it matters:* Paths with spaces, typical on Windows ("Documents\My Labs"), break the scripts. A crafted file name could also inject shell commands.
- *Proposed change:* Pass an argument list without a shell, e.g. `subprocess.run(["ffmpeg", "-y", "-i", str(img_path), "-vf", f"scale=iw/{scale}:ih/{scale}", str(out)], check=True)`.

**S18 – `exercise8.py` L68; `exercise9.py` L27–31, L71, L75 – bug**
- *Found:* These calls lack `check=True`, and their return codes are ignored. `resize` and `exercise4.py` do use `check=True`. If FFmpeg is missing, Windows' shell prints "'ffmpeg' is not recognized…" and returns code 1 (verified), and the script continues:
  - `exercise8.py` then crashes later in `Image.open` with an unrelated-looking `FileNotFoundError`.
  - In `exercise9.py`, `ffmpeg_metric` finds no `Parsed_` line, falls off the end of the function and returns `None`, so `PSNR: None` is printed with no error.
  - With `check=True` (`resize`), the error is a `CalledProcessError` without a clear "FFmpeg not installed" message.
- *Why it matters:* Failures are silent or misleading.
- *Proposed change:* Check once at start-up with `if shutil.which("ffmpeg") is None: sys.exit("FFmpeg not found on PATH")`. Add `check=True` everywhere. In `ffmpeg_metric`, raise an error when the metric line is not found.

**S19 – `first_seminar.py` L54; `exercise4.py`; `exercise8.py`; `exercise9.py` – risk**
- *Found:* All writing calls use `-y`, so outputs are overwritten silently. That is fine for repeatable experiments. But every output is written into `images/`, next to the committed source assets, and none of these files are in `.gitignore`:
  - `exercise4.py`: `image_scaled_by_8*.jpg`
  - `exercise8.py`: `amazonas_y.png`, `minijpeg_qf*.png`, `ffmpeg_q*.jpg`
  - `exercise9.py`: `amazonas_gray.png`, `battle.jpg/.jp2`
  
  `resize` also always uses the name `image_scaled_by_{scale}.jpg`, whatever the input file. `exercise8.py` L68 does not pass `-loglevel error`, so its output is noisy.
- *Why it matters:* Generated files can easily end up committed by accident, and running `resize` on two different images overwrites the first result.
- *Proposed change:* Write outputs to a separate `output/` folder listed in `.gitignore`. Include the input file's stem in the `resize` output name.

#### Readability

**S20 – all `.py` files – style (PEP 8)**
- *Found:* `flake8` (default settings, max line length 79) reports **108** issues. `pycodestyle` alone reports 106; the 2 extra are pyflakes F541.

  | Code | Count | Meaning |
  |---|---|---|
  | E501 | 44 | line too long |
  | W291 | 27 | trailing whitespace |
  | E261 | 9 | fewer than 2 spaces before inline comment |
  | W292 | 8 | no newline at end of file |
  | E225 | 4 | missing whitespace around operator |
  | E303 | 4 | too many blank lines |
  | E302 | 3 | expected 2 blank lines |
  | W293 | 3 | whitespace on blank line |
  | F541 | 2 | f-string without placeholders (`exercise6.py` L47–48) |
  | E128, E231, E305, W391 | 1 each | indentation / spacing |

  Per file: `first_seminar.py` 22, `exercise8.py` 22, `exercise9.py` 14, `exercise3.py` 13, `exercise6.py` 12, `exercise4.py` 11, `exercise5.py` 6, `exercise7.py` 6, `exercise2.py` 2. With `--max-line-length 120`, the total drops to 65.
- *Why it matters:* Mostly cosmetic. Trailing whitespace and missing final newlines produce noisy diffs.
- *Proposed change:* Run an auto-formatter (`black` or `autopep8`) once in a dedicated commit, then fix the remainder by hand. Optionally add a `setup.cfg`/`.flake8` with the agreed line length.

**S21 – `first_seminar.py` (classes and names); `exercise8.py` L9 – style**
- *Found:*
  - `ColorTranslator` contains colour conversion plus `resize`, `zigzag`, `RLE` and Huffman helpers that have nothing to do with colour. The scripts create empty `ColorTranslator()` objects just to call them.
  - `DCTQuantization` stores `matrix` but only `DCT()` uses it; the other methods take their data as arguments.
  - Method and function names `RLE`, `RLE_decoder`, `RLE_frequencies`, `DCT`, `inv_DCT` and `MiniJPEG` are not snake_case (PEP 8 N802, not checked by default flake8).
- *Why it matters:* The structure makes the code harder to navigate and to test.
- *Proposed change:* Either module-level functions grouped by stage (colour, scan, entropy, transform), or one small class per stage, with consistent arguments. Renaming would break the exercise scripts, so it would have to be done in all files together. The assignment may require these names.

**S22 – `exercise2.py`–`exercise7.py` (top-level code) – risk**
- *Found:* `exercise2.py`–`exercise7.py` run everything at import time, with no `if __name__ == "__main__":` guard. `exercise8.py` and `exercise9.py` do have one. Importing `exercise4.py` would run FFmpeg, and `exercise2.py`/`exercise3.py` call `plt.show()`. The triple-quoted "docstrings" sit after the imports, so they are not module docstrings: `help()` and tools ignore them.
- *Why it matters:* These scripts cannot be imported by tests or other modules without side effects.
- *Proposed change:* Move the explanatory string to the first line of each file, and wrap the script body in a `main()` called under the `__main__` guard.

**S23 – `exercise5.py` L24–30 – style (verification)**
- *Found:* The script hard-codes the expected zigzag list (L27) and passes that list, not `zigzagged_matrix`, to `inverse_zigzag`. It never checks that the result matches `matrix1` or that `zigzagged_matrix` matches the expected list. Correctness is only shown by printing. Because of S1, `zigzagged` is empty after the call.
- *Why it matters:* A wrong result would not be noticed unless someone reads the printout carefully.
- *Proposed change:* Add `assert list(zigzagged_matrix) == zigzagged` and `assert np.array_equal(matrix_recovered, matrix1)`, or move these checks into the unit tests (section 5).

**S24 – `exercise6.py` L46–50; `exercise7.py` L21–22 – style**
- *Found:*
  - `exercise6.py`: `reconstructed.astype(int)` truncates instead of rounding (51.9 → 51), and there is no clipping to [0, 255], so the printed block is slightly biased downwards. L47–48 are f-strings without placeholders.
  - `exercise7.py`: `rle_decoder = ColorTranslator()` (L21) is created but never used; L22 decodes with `rle_encoder`.
- *Why it matters:* Small inaccuracies and dead code.
- *Proposed change:* Use `np.clip(np.round(reconstructed), 0, 255).astype(int)`, drop the `f` prefix, and remove or use `rle_decoder`.

**S25 – `first_seminar.py` L4, L155 – risk**
- *Found:* `import scipy` followed by `scipy.fft.idctn`. This depends on SciPy loading `scipy.fft` on demand, which recent versions do. With older SciPy versions, `scipy.fft` is not available after a bare `import scipy` and the call raises `AttributeError`.
- *Why it matters:* Portability across SciPy versions.
- *Proposed change:* Use `import scipy.fft` or `from scipy.fft import idctn`.

#### Structure and reproducibility

**S26 – `first_seminar.py` L159–174 – style (duplication)**
- *Found:* The quality-factor scaling block is duplicated in `quantization` and `dequantize`. `dequantize` also applies `np.round` to a product of integers, which does nothing.
- *Why it matters:* Any fix (S5, S6) has to be made twice, and the two copies can drift apart.
- *Proposed change:* Add a helper `_scaled_q_table(qual_factor)` that both methods call.

**S27 – all scripts (`'images/'`); `exercise9.py` L85 – risk**
- *Found:* Every path is relative (`'images/'`), so the scripts only work when started from the repository root. `exercise9.py` L85 hard-codes a crop (rows 900–1100, columns 400–700) that only fits images larger than 1100×700. `amazonas.jpg` is 2337×1506, so it works.
- *Why it matters:* Running a script from another folder, or from an IDE with a different working directory, fails with `FileNotFoundError`.
- *Proposed change:* Use `BASE = Path(__file__).resolve().parent` and `IMAGES = BASE / "images"`. Make the crop relative to the image size.

**S28 – `requirements.txt`; `README.md` – risk**
- *Found:* `requirements.txt` exists, but no versions are pinned. FFmpeg, a required external tool (version 9.0.2 was used here), is mentioned nowhere. `README.md` contains only screenshots and does not say how to set up or run the exercises.
- *Why it matters:* Someone else, or a grader, cannot reliably reproduce the results. `numpy` 2.x and older SciPy versions behave differently.
- *Proposed change:* Pin the versions that were tested, e.g. `numpy==2.5.5`, `scipy==1.18.1`, `pillow==13.0.0`, `matplotlib==3.11.2`, `humanize==4.17.0`, `PyWavelets==1.10.0`. Add a short "Setup & run" section to the README (Python version, `pip install -r requirements.txt`, FFmpeg on PATH, run from repo root).

**S29 – `images/*.yuv`, `images/amazonas.jpg`; `.gitignore` – risk**
- *Found:*
  - The repository contains about 34 MB of binary images: the four raw `.yuv` files are 5.3 / 5.3 / 7.0 / 10.6 MB and `amazonas.jpg` is 6.2 MB. `.git` is already 44 MB.
  - The `.yuv` files can be regenerated with the four FFmpeg commands that are currently only written in the `exercise3.py` docstring.
  - The untracked Visual Studio folder `.vs/` is not in `.gitignore`.
- *Why it matters:* Cloning is slow, and every change to a binary adds its full size to the history.
- *Proposed change:* Generate the `.yuv` files from `exercise3.py` with `subprocess` (or a small setup script), stop tracking them (`git rm --cached`) and add `images/*.yuv` and `.vs/` to `.gitignore`. Rewriting history to actually shrink `.git` is possible but destructive and not recommended for a submitted repo. Whether the files must stay so graders can see them is for the student to decide.

## 4. Suggestions: decision table

| ID | Suggestion | File/line | Accepted/Rejected | Why |
|---|---|---|---|---|
| S1 | `inverse_zigzag`: never-ending loop with >64 values, empties the caller's list, rejects numpy arrays; rewrite with a precomputed index order + length check | `first_seminar.py` L75–94 | ACCEPTED | This is a real bug: with more than 64 values the loop never ends, and it changes the caller's list as a side effect. A precomputed zigzag index order with a length check is simpler and always ends. |
| S2 | `RLE([])` raises `IndexError`; return `[]` | `first_seminar.py` L96–109 | ACCEPTED | An empty input is a valid edge case, and an encoder should return an empty list instead of crashing. |
| S3 | `RLE_decoder`: drops odd trailing element silently, fails on float counts; validate and use `int(count)` | `first_seminar.py` L111–118 | ACCEPTED | Silently dropping an odd trailing element hides corrupted data. Raising a ValueError on odd length and casting counts with int() makes the decoder robust. |
| S4 | RLE differs from JPEG's (zero-run, value) + EOB; add variant or document | `first_seminar.py` L96–109 | PARTIALLY ACCEPTED | Exercise 7 asks for generic RLE of a series of values, and Exercise 8 depends on its current interface, so I keep the implementation. I only add a comment explaining that real JPEG uses (zero-run, value) pairs plus an EOB symbol. |
| S5 | Validate quality factor 1–100 (Q=0 → `ZeroDivisionError`, Q<0/Q>100 silently behave like Q=100) | `first_seminar.py` L157–175 | ACCEPTED | The slides define the quality factor as 1-100. Q=0 crashes with ZeroDivisionError and out-of-range values silently act like Q=100, so I raise a ValueError outside 1-100. |
| S6 | Q-table scaling differs from libjpeg integer formula for 41 Q values; use integer formula or document | `first_seminar.py` L159–164 | REJECTED | The assignment does not require bit-exact libjpeg tables. The differences are rounding of individual table entries with a negligible effect on PSNR. Matching libjpeg would not make the Exercise 8 comparison fairer either, because FFmpeg's -q:v does not use the IJG 1-100 quality scale. |
| S7 | Round-trip comment: main cause is uint8 YUV + studio range (256→220 levels), not coefficient rounding | `exercise2.py` L55–58 | ACCEPTED | The AI is right: the main cause of the round-trip error is storing YUV as uint8 and the studio range (Y uses 220 levels instead of 256), which maps several RGB values to the same YUV value. Coefficient rounding is secondary. I rewrite the comment myself. |
| S8 | Colour methods assume H×W×3; add `.convert("RGB")` in scripts + shape check | `first_seminar.py` L24–42; `exercise2.py` L14; `exercise3.py` L35 | ACCEPTED | PNGs with an alpha channel or in grayscale would break the colour methods. Adding .convert("RGB") when loading and a shape check is cheap and prevents confusing errors. |
| S9 | Loop DCT is about 130× slower than SciPy (about 100 s per QF in Ex. 8); vectorise as `C @ X @ C.T` | `first_seminar.py` L138–151 | ACCEPTED | About 100 s per quality factor makes Exercise 8 impractical. C @ X @ C.T is still my own DCT, because I build the DCT matrix C myself from the DCT-II formula, so it keeps the "write it yourself" extra points. I keep the matrix construction commented so the formula stays visible. |
| S10 | `DCT`/`MiniJPEG` crash on non-multiple-of-8 sizes; pad and crop | `first_seminar.py` L140–147; `exercise8.py` L16–22 | ACCEPTED | Real images are not always multiples of 8. Padding by edge replication (as JPEG does) and cropping after decoding is the correct behaviour. |
| S11 | Huffman: single symbol gets empty code `''`, empty input crashes | `first_seminar.py` L191–215 | ACCEPTED | A block with only one symbol (for example all zeros) is common after quantization, and an empty code '' cannot be decoded. I give a single symbol the code '0' and handle empty input. |
| S12 | `psnr`: handle identical images explicitly (currently `inf` + RuntimeWarning) | `exercise8.py` L46–48 | REJECTED | An infinite PSNR for identical images is mathematically correct, and the RuntimeWarning is harmless. It never happens in Exercise 8 because the compression is lossy, so extra code adds nothing. |
| S13 | Size comparison uses RLE pairs vs bytes; measure actual Huffman bits | `exercise8.py` L28, L84–88 | REJECTED | The slides explicitly allow reporting the compressed size as "RLE symbols or bytes", and Huffman is only a bonus. I state the units clearly in the report so the comparison with FFmpeg's bytes is not misread. |
| S14 | Huffman codes the raw sequence, not the RLE output, so RLE has no effect on the bitstream | `exercise7.py` L27–40 | ACCEPTED | The bonus asks for "Huffman coding of the RLE output". Coding the raw sequence does not follow the specification and makes the RLE step pointless in the bitstream. |
| S15 | JPEG2000 file is about half the JPEG size (80 KB vs 157 KB), not equal; tune `compression_level` | `exercise9.py` L73–79 | ACCEPTED | Exercise 9 requires both files at the same size. Comparing a JPEG2000 that is half the size is a methodological error, so I tune compression_level until the sizes match. |
| S16 | `DWT.encode/decode` do no compression; output shape grows for odd sizes; rename/crop | `exercise9.py` L9–21 | PARTIALLY ACCEPTED | I keep the encode/decode names because they match the slide's wording ("encodes and decodes with the DWT") and the DCT class. The transform itself is what the exercise asks for, not compression. I accept cropping the reconstruction for odd sizes, since it must have the original shape. |
| S17 | FFmpeg via `shell=True` f-strings with unquoted paths (fails with spaces); use argument lists | `first_seminar.py` L54; `exercise4.py` L28–32; `exercise8.py` L68; `exercise9.py` L26, L71, L75–76 | ACCEPTED | Paths with spaces are common on Windows, and shell=True with f-strings breaks on them (and allows shell injection). Argument lists are the correct way to call FFmpeg from subprocess. |
| S18 | Missing `check=True` / FFmpeg-not-installed check; `ffmpeg_metric` silently returns `None` | `exercise8.py` L68; `exercise9.py` L27–31, L71, L75 | ACCEPTED | Silent failures are dangerous: if FFmpeg fails, ffmpeg_metric returns None and the report would contain wrong results without any error. check=True and an explicit check that FFmpeg is installed make failures visible. |
| S19 | Outputs overwritten with `-y` into `images/`, not git-ignored; use an `output/` folder | `first_seminar.py` L54; `exercise4.py`; `exercise8.py`; `exercise9.py` | PARTIALLY ACCEPTED | Inputs and generated outputs should be separate, and the slides warn against uploading large files, so regenerable outputs now go to a git-ignored output/ folder. I do not apply the part that adds the input file name to the resize output names, because it would break two existing tests and does not fix a bug. |
| S20 | 108 flake8 issues (44 E501, 27 W291, …); run a formatter | all `.py` files | ACCEPTED | The slides say PEP8 is a plus. I apply the formatter in one separate commit at the end so the functional changes stay easy to review in the history. |
| S21 | Class structure / non-snake_case names (`RLE`, `DCT`, `MiniJPEG`, …) | `first_seminar.py`; `exercise8.py` L9 | ACCEPTED | DCT and inv_DCT are methods and MiniJPEG is a function, not classes, so PEP8 requires snake_case for all of them. I rename DCT→dct, inv_DCT→inverse_dct, RLE→rle_encode, RLE_decoder→rle_decode, RLE_frequencies→rle_frequencies and MiniJPEG→mini_jpeg, and keep the current class structure. |
| S22 | No `__main__` guard in Ex. 2–7; explanatory strings are not real module docstrings | `exercise2.py`–`exercise7.py` | ACCEPTED | Without a __main__ guard, importing a script runs it, including FFmpeg calls. Moving the explanations into real module docstrings is also cheap and correct. |
| S23 | `exercise5.py` never asserts the zigzag/inverse results | `exercise5.py` L24–30 | REJECTED | exercise5.py is a demo script meant to print and show the result. Correctness checks belong in the pytest suite, which now covers zigzag and inverse_zigzag. |
| S24 | `astype(int)` truncates instead of rounding; f-strings without placeholders; unused `rle_decoder` | `exercise6.py` L46–50; `exercise7.py` L21–22 | ACCEPTED | The quantization already rounds. The astype(int) only affects the printed reconstructed block, but truncating there shows values up to 1 lower than the real reconstruction, so rounding makes the printout correct. The f-strings without placeholders and the unused variable are trivial clean-ups. |
| S25 | `import scipy` + `scipy.fft` relies on SciPy loading submodules on demand; import `scipy.fft` explicitly | `first_seminar.py` L4, L155 | ACCEPTED | Importing scipy.fft explicitly is clearer and does not depend on the SciPy version loading submodules on demand. |
| S26 | Duplicated Q-scaling code; extract a helper | `first_seminar.py` L159–174 | ACCEPTED | Extracting the quality scaling into one helper removes duplicated code, and the S5 validation then lives in a single place. |
| S27 | Hard-coded relative `images/` paths and fixed crop; use `Path(__file__)` | all scripts; `exercise9.py` L85 | PARTIALLY ACCEPTED | Paths relative to the working directory break when the scripts are run from another folder, so I build them from Path(__file__). I keep the fixed crop in Exercise 9 because it is deliberate: it zooms into the region where blocking and ringing are visible for the screenshots. |
| S28 | Unpinned `requirements.txt`, FFmpeg not documented, no run instructions | `requirements.txt`; `README.md` | ACCEPTED | Reproducibility: anyone grading the repo must be able to run it. I pin the dependency versions and document the FFmpeg version and how to run each exercise in the README. |
| S29 | About 34 MB of binaries (`.yuv` can be regenerated); `.vs/` not git-ignored | `images/`; `.gitignore` | ACCEPTED | The slides ask not to upload large files. I remove the regenerable .yuv files from the repo and git-ignore them and .vs/. I do not rewrite the git history, because the history is part of the evaluation. |

## 5. Unit tests

> The tests were written by the AI (prompt 3). No source file was changed to make them pass.

### 5.1 Layout

```
tests/
├── conftest.py                 # adds repo root to sys.path, sets MPLBACKEND=Agg
├── test_color_translator.py    # class ColorTranslator
├── test_dct_quantization.py    # class DCTQuantization
├── test_huffman.py             # class Node + build_huffman_tree, generate_huffman_codes
├── test_dwt.py                 # class DWT + ffmpeg_metric (exercise9.py)
└── test_minijpeg.py            # MiniJPEG, psnr (exercise8.py has no class)
```

There is one test file per class: `ColorTranslator`, `DCTQuantization`, `Node`, `DWT`. Module-level functions are tested in the file of the class they belong with. `exercise8.py` has no class, so its two functions have their own file. `exercise2.py`–`exercise7.py` define no classes or functions; they are scripts without a `__main__` guard (see S22). Their logic is covered through the `first_seminar.py` tests.

Expected values come from independent references wherever possible, not from running the implementation:
- the BT.601 definition with full-precision constants
- the ITU-T T.81 zigzag table
- the published DC (−415.38) and Q=50 quantized matrix of the standard 8×8 example block (Wallace 1991)
- the CLRS Huffman example (optimal cost 224)
- closed-form PSNR values

Every numeric tolerance has a comment in the code explaining why that value was chosen. FFmpeg tests are marked `@pytest.mark.skipif(shutil.which("ffmpeg") is None, ...)` and only use tiny images generated in `tmp_path`. No image files are added to the repo.

### 5.2 What is covered

| Test file | Class / method | What is checked |
|---|---|---|
| `test_color_translator.py` | `ColorTranslator.rgb_to_yuv` | White → (235,128,128), black → (16,128,128), grey 128 → (126,128,128). Primaries, secondaries and two arbitrary colours match the BT.601 definition within ±1. Output is uint8, keeps the input shape and stays in the studio range (Y 16–235, U/V 16–240). |
| | `ColorTranslator.yuv_to_rgb` | (235,128,128) → white and (16,128,128) → black. Out-of-gamut YUV is clipped to 0/255 instead of wrapping around in uint8. |
| | `rgb_to_yuv` + `yuv_to_rgb` | Round trip on 4096 random pixels plus the 8 RGB-cube corners: max error ≤ 2, mean < 1 (bound derived in the code comment). |
| | `ColorTranslator.resize` *(FFmpeg)* | Output file exists and its size is input / scale (64×48, scale 4 → 16×12). Works when the folder and file name contain spaces. |
| | `ColorTranslator.zigzag` | The 0..63 matrix gives exactly the T.81 zigzag order. The output is a permutation of the 64 inputs. |
| | `ColorTranslator.inverse_zigzag` | The T.81 order maps back to the 0..63 matrix. `inverse_zigzag(zigzag(M)) == M` for 5 random matrices. The input list is not modified. The call returns or raises, instead of hanging, for a 65-element list (run in a subprocess with a 20 s timeout). |
| | `ColorTranslator.RLE` / `RLE_decoder` (renamed `rle_encode` / `rle_decode` in S21) | `decode(encode(x)) == x` for: empty, single value, 64 zeros, a block with trailing zeros, no repeats, one long run, negative/float values, and the zigzag output of a numpy block. Known output `[1,1,1,6,6,4] → [1,3,6,2,4,1]`. 64 zeros → `[0, 64]`. Counts sum to the input length, and no two consecutive runs have the same value. |
| | `ColorTranslator.RLE_frequencies` | Frequencies equal the symbol counts of the original sequence and sum to its length. |
| `test_dct_quantization.py` | `DCTQuantization.DCT` | A constant block has only a DC term, equal to 8·(c−128), for c ∈ {0, 100, 128, 200, 255}. Each DCT basis image (5 frequencies) gives a single coefficient equal to its amplitude. Energy is preserved (Parseval, i.e. orthonormal). uint8 input does not overflow in the −128 shift. The example block has the published DC of −415.38. |
| | `DCTQuantization.inv_DCT` | All-zero coefficients → flat 128 block. `IDCT(DCT(B)) ≈ B` for 5 random blocks. |
| | `DCTQuantization.quantization` | Example block at Q=50 = published quantized matrix. Q=50 uses the standard table unscaled. Q=100 is plain rounding (table = 1). Q=1 divides by 255. Lowering Q never decreases the number of zeros, overall or among high frequencies (u+v ≥ 8). All high frequencies of the example block are zero at Q=50. Q ∈ {0, −5, 101, 150} must raise an error. |
| | `DCTQuantization.dequantize` | Equals levels × scaled table for Q ∈ {1, 10, 50, 90, 100}. `|dequantize(quantize(d)) − d| ≤ step/2`. |
| `test_huffman.py` | `Node` | Fields are stored and there are no children initially. `<` compares by frequency only. |
| | `build_huffman_tree` | Root frequency = total. The tree is a full binary tree with each internal frequency = sum of its children. The leaves are exactly the input symbols and frequencies. |
| | `generate_huffman_codes` | Codes are non-empty, binary and prefix-free. Total cost = 224 on the CLRS example (optimal). More frequent symbols never get longer codes. Encode → decode returns the sequence. Two calls do not share state. A single symbol gets a non-empty code. |
| `test_dwt.py` | `DWT.encode` | 4 subbands of half size. Constant image with Haar → LL = 2c, details = 0. Energy is preserved (Haar is orthonormal). |
| | `DWT.decode` | `decode(encode(x)) == x` exactly, for haar/db2/db4 on 16×16 and 64×40. Output is uint8 and clipped to [0, 255]. |
| | `ffmpeg_metric` *(FFmpeg)* | Identical images → PSNR = inf, SSIM = 1. PSNR of a noisy image matches the PSNR formula within 0.01 dB. SSIM < 0.5 for two unrelated images. |
| `test_minijpeg.py` | `psnr` | Identical images → inf. MSE = 1 → 20·log10(255) = 48.13 dB. uint8 inputs 0 vs 255 → 0 dB (no wrap-around), in both argument orders. |
| | `MiniJPEG` | Output shape and dtype, size is a positive int. Flat images are reconstructed exactly with known size: value 128 → 1 RLE pair per block, value 200 → 2. Lower Q gives a smaller size and a lower PSNR (90 > 50 > 10). Q=100 on noise gives > 50 dB (≈ 55.9 dB expected in theory). Q=90 on a smooth image gives > 35 dB. |

Tests linked to review suggestions: resize with spaces → S17; `inverse_zigzag` not modifying its input / wrong length → S1; RLE empty input → S2; quality outside 1–100 → S5; Huffman single symbol → S11. The test for Q=0 accepts the current `ZeroDivisionError` as a valid rejection.

### 5.3 How to run

From the repository root:

```bash
pip install -r requirements.txt      # pytest was added to requirements.txt
python -m pytest tests -v
```

On Windows with the project venv: `venv\Scripts\python.exe -m pytest tests -v`. The tests that need FFmpeg are skipped automatically, and reported as "skipped", when `ffmpeg` is not on the `PATH`.

Environment used when the tests were written: Python 3.15.2, pytest 9.2.0, numpy 2.5.5, scipy 1.18.1, Pillow 13.0.0, PyWavelets 1.10.0, FFmpeg 9.0.2. Full run time is about 20 s.

## 6. Test results and failures: whose fault?

> The analysis below was written by the AI (prompt 4). Nothing was fixed. The verdicts are left to the student.

### 6.1 Run summary

| Item | Value |
|---|---|
| Date | 2026-11-28 |
| Commit tested | `535eeb72ac79f849eae503778eea36133ac38f03` (branch `ai-review`) |
| Command | `python -m pytest -v`, from the repo root |
| Interpreter | Run as `venv\Scripts\python.exe -m pytest -v`. On this machine plain `python` is only the Microsoft Store alias ("Python was not found"). The venv interpreter is the one the project uses. |
| Platform | Windows 11, Python 3.15.2, pytest 9.2.0, pluggy 1.7.0, FFmpeg 9.0.2 on PATH |
| **Result** | **106 collected – 98 passed, 8 failed, 0 skipped** in 23.30 s |

No tests were skipped because FFmpeg was found. All random inputs use fixed seeds, so the result is deterministic. The first run, just after the tests were written, gave the same 8 failures.

Failed tests:

```
FAILED tests/test_color_translator.py::test_resize_works_with_spaces_in_path
FAILED tests/test_color_translator.py::test_inverse_zigzag_does_not_modify_its_input
FAILED tests/test_color_translator.py::test_inverse_zigzag_terminates_on_wrong_length
FAILED tests/test_color_translator.py::test_rle_decode_of_encode_is_identity[empty]
FAILED tests/test_dct_quantization.py::test_quantization_rejects_quality_outside_1_to_100[-5]
FAILED tests/test_dct_quantization.py::test_quantization_rejects_quality_outside_1_to_100[101]
FAILED tests/test_dct_quantization.py::test_quantization_rejects_quality_outside_1_to_100[150]
FAILED tests/test_huffman.py::test_single_symbol_gets_a_non_empty_code
```

Hypotheses: **(A)** a bug in the student's code, **(B)** a wrong test (wrong expected value, unrealistic tolerance, misread specification), **(C)** the environment.

These tests were written by the same AI that wrote the review. Each failure matches a review suggestion (S1, S2, S5, S11, S17). That means the tests were written with these problems already in mind. They are not independent evidence that the problems matter.

### 6.2 Failure analysis

#### F1 – `test_color_translator.py::test_resize_works_with_spaces_in_path`

- **Error:** `subprocess.CalledProcessError: Command 'ffmpeg -y -i C:\...\folder with spaces\my input.png -vf "scale=iw/2:ih/2" "C:\...\folder with spaces/image_scaled_by_2.jpg"' returned non-zero exit status 4294967294.` It is raised at `first_seminar.py:55` (`resize`).
- **(A) Student's code:**
  - In the command string (L54), the output path is in quotes but `{img_path}` is not.
  - So the shell splits `C:\...\folder with spaces\my input.png` into several arguments, and FFmpeg tries to open `C:\...\folder` as the input.
  - Running the same command separately gave the same exit code (4294967294 = −2, "No such file or directory"). FFmpeg printed `Error opening input files: No such file or directory`.
  - The only change needed to make it succeed (exit code 0) was putting quotes around the input path.
- **(B) Wrong test:**
  - The assignment never says paths may contain spaces. The repo's own paths (`images/amazonas.jpg`) have none, so the test checks a requirement the student was never given.
  - The test itself is otherwise correct: the expected output size (32→16) and the file name follow the method's own naming rule.
- **(C) Environment:**
  - FFmpeg is installed and works; `test_resize_divides_dimensions_by_scale`, the same call without spaces, passes.
  - The failure is not Windows-specific. On Linux/macOS `/bin/sh` splits unquoted arguments the same way.
- **More likely: (A).** The failure comes directly from the missing quotes around one path, and adding them fixes it. Whether spaces in paths should be supported at all is a scope question, which is where (B) has some weight.

Verdict (student): MY FAULT — The AI's diagnosis is correct: the input path is not quoted, and running the command by hand confirmed it. This is the same bug as S17 and is fixed by switching to argument lists.

#### F2 – `test_color_translator.py::test_inverse_zigzag_does_not_modify_its_input`

- **Error:** `AssertionError: assert [] == [0, 1, 2, 3, 4, 5, ...]`. After the call, the caller's list is empty.
- **(A) Student's code:**
  - `inverse_zigzag` reads values with `zigzag.pop(0)` (L88, L90), which removes items from the list the caller passed in.
  - Python functions are generally expected not to change their arguments unless they say so, and the docstring ("Reconstruct 8x8 matrix from flat zigzag-ordered list") does not say so.
  - In `exercise5.py`, `zigzagged` is silently empty after L30.
- **(B) Wrong test:**
  - "Must not change its input" is a design expectation chosen by the AI, not a requirement of the assignment or of JPEG.
  - The student's code already handles this where it matters: `exercise8.py` L31 passes a fresh `list(...)` every time. That suggests the behaviour is known or harmless in practice.
  - The returned matrix is correct; that is checked by the passing `test_inverse_zigzag_undoes_zigzag` and `test_inverse_zigzag_of_known_order`.
- **(C) Environment:** No influence. This is pure Python list behaviour.
- **More likely: (A), with low severity.** The side effect is real and not documented, but the output is correct. If the student considers changing the input acceptable, documenting it in the docstring would turn this into (B).

Verdict (student): MY FAULT — I do not accept the AI's option of documenting the behaviour to turn it into a wrong test. A function that silently empties the caller's list is a hidden side effect, not a feature. It is fixed by S1, which no longer uses pop(0).

#### F3 – `test_color_translator.py::test_inverse_zigzag_terminates_on_wrong_length`

- **Error:** `subprocess.TimeoutExpired: ... timed out after 20 seconds`, then `Failed: inverse_zigzag(65 values) did not return within 20 s`.
- **(A) Student's code:**
  - The `while len(zigzag) != 0` loop (L82) only removes values while `diagonal_num` ≤ 14. An 8×8 matrix has diagonals 0–14.
  - With 65 values, one value is left after diagonal 14. No later diagonal matches any `(i, j)`, so the list never empties and the loop never ends.
  - The same behaviour was seen during the review, with a 2 s thread timeout.
- **(B) Wrong test:**
  - The method is only meant for 64 values, and every caller in the repo passes exactly 64. A 65-element input is a misuse.
  - The test accepts any outcome except hanging, whether a result or any exception, so its expectation is minimal.
  - The 20 s timeout is not too tight: starting Python, importing the module and running `inverse_zigzag` on 64 values in a subprocess took 0.12 s on this machine.
- **(C) Environment:** A very slow or overloaded machine could in theory need more than 20 s just to start Python. Measured: 0.12 s, so this is ruled out here.
- **More likely: (A).** Hanging forever on bad input is a defect, even though correct inputs never trigger it. The fix is to check the input length, or to stop after the last diagonal.

Verdict (student): MY FAULT — The infinite loop is a real bug in my code, and the timing evidence rules out the environment. It is fixed by S1 (precomputed order plus a length check).

#### F4 – `test_color_translator.py::test_rle_decode_of_encode_is_identity[empty]`

- **Error:** `IndexError: list index out of range` at `first_seminar.py:107` (`rle.append(zigzag[-1])`).
- **(A) Student's code:**
  - The loop is skipped for an empty input, but L107 still reads the last element, which does not exist.
  - The other six RLE round-trip edge cases pass: single value, all zeros, trailing zeros, no repeats, one long run, negative/float values. Empty input is the only one that crashes.
  - Empty input was explicitly listed as an edge case to check in prompt 2.
- **(B) Wrong test:**
  - In the JPEG pipeline, RLE always gets exactly 64 coefficients, so empty input never happens in the exercises.
  - The expected value `decode(encode([])) == []` is the obvious one, so the expected value is not in question. Only whether this case is in scope is.
- **(C) Environment:** None; a pure Python index error.
- **More likely: (A).** It is a real crash on a valid, if unusual, input of a general-purpose function, and the expected result is not ambiguous. It has no effect on the exercise results.

Verdict (student): MY FAULT — Even if no exercise calls it with an empty list, a general-purpose encoder must not crash on a valid input. It is fixed by S2.

#### F5 – `test_dct_quantization.py::test_quantization_rejects_quality_outside_1_to_100[-5]`, `[101]`, `[150]` (3 cases, same test)

- **Error:** `Failed: DID NOT RAISE any of (ValueError, ZeroDivisionError)` for Q = −5, 101 and 150. The 4th case, Q = 0, passes only because the test accepts the current `ZeroDivisionError` as a rejection.
- **(A) Student's code:**
  - `quantization` does not check the quality factor.
  - Q = −5 gives S = 5000/−5 = −1000. The scaled table is negative, and clipping turns it into all 1s, so **Q = −5 behaves like Q = 100, the best quality**. That is the opposite end of the scale from what a very low Q suggests.
  - Q = 101 and Q = 150 give S < 0, so the table is also clipped to 1s and they behave like Q = 100.
  - No error is raised in any of these cases.
- **(B) Wrong test:**
  - The test assumes invalid Q must **raise an error**, and that is a specification the AI chose.
  - The IJG libjpeg reference (`jpeg_quality_scaling` in `jcparam.c`) does not raise an error. It **clamps**: Q ≤ 0 → 1, Q > 100 → 100.
  - Under that convention, the student's behaviour for **101 and 150** (acting like Q = 100) is exactly the reference behaviour, and the test is wrong for those two cases.
  - For **−5**, libjpeg would act like Q = 1 (worst quality), while the code acts like Q = 100. Even under clamping, the student's result is wrong for this case.
- **(C) Environment:** None.
- **More likely:**
  - **Q = 101 and Q = 150: (B).** The test demands an error, while the standard reference silently clamps to 100, which is what the code already does in effect.
  - **Q = −5: (A).** Under either convention (raise or clamp), the result should not be best quality.
  - A better test would check behaviour: Q > 100 acts like Q = 100, and Q < 1 acts like Q = 1 or raises.

Verdict (student), F5a (Q = -5): MY FAULT — A negative quality behaving like the best quality is wrong under any convention. It is fixed by S5.

Verdict (student), F5b (Q = 101, 150): MY FAULT — I reject the AI's verdict that the test is wrong. In S5 I decided that values outside the 1-100 range given in the slides must raise a ValueError instead of being clamped, and the test checks exactly that. The AI's libjpeg argument is also inconsistent: libjpeg clamps Q <= 0 to 1 too, yet the AI blamed my code for Q = -5. Raising an error and clamping are both valid designs; I chose raising, and the code must follow it. It is fixed by S5.

#### F6 – `test_huffman.py::test_single_symbol_gets_a_non_empty_code`

- **Error:** `AssertionError: assert 0 >= 1` where `0 = len('')`. For one symbol the code is the empty string.
- **(A) Student's code:**
  - With a single symbol, `build_huffman_tree` returns a leaf as the root, and `generate_huffman_codes` gives it `code=""` (L206, L211–212).
  - Encoding n copies of that symbol produces an empty bitstream, so the decoder cannot tell how many symbols there were.
  - This is a realistic case for a uniform 8×8 block after quantization. In actual JPEG, a symbol always gets a code of at least 1 bit.
- **(B) Wrong test:**
  - The code is taken from the cited GeeksforGeeks implementation (comment at L179), which has the same behaviour. The student used the source as given.
  - In the repo, Huffman is only used in `exercise7.py`, with a 7-symbol sequence, and `MiniJPEG` does not use Huffman at all. So no exercise result is affected.
  - The test demands one specific fix, a code of at least 1 bit. Another design, sending the symbol count separately, would also make the empty code decodable.
- **(C) Environment:** None.
- **More likely: (A).** The code really cannot encode a one-symbol input in a decodable way, and that input is realistic. The impact on the submitted exercises is nil, and the bug comes from the cited source, not from the student's own logic.

Verdict (student): MY FAULT — The behaviour comes from the GeeksforGeeks code I cited, but copying is only allowed if I understand it, so the bug is my responsibility. An empty code cannot be decoded. It is fixed by S11.

### 6.3 Summary of the AI's assessment

| Failure | Test | AI's more likely hypothesis | Related suggestion |
|---|---|---|---|
| F1 | `test_resize_works_with_spaces_in_path` | A (input path not quoted) | S17 |
| F2 | `test_inverse_zigzag_does_not_modify_its_input` | A, low severity (B if documented) | S1 |
| F3 | `test_inverse_zigzag_terminates_on_wrong_length` | A | S1 |
| F4 | `test_rle_decode_of_encode_is_identity[empty]` | A (no effect on exercises) | S2 |
| F5 | `test_quantization_rejects_quality_outside_1_to_100[-5]` | A | S5 |
| F5 | `test_quantization_rejects_quality_outside_1_to_100[101]`, `[150]` | **B** (libjpeg clamps; test over-specifies) | S5 |
| F6 | `test_single_symbol_gets_a_non_empty_code` | A (comes from the cited source, no effect on exercises) | S11 |

No failure was attributed to the environment (C).

**Student's summary:** all failing tests were caused by my code, none by the AI's tests. The AI-generated tests found real edge-case bugs, but I rejected one of the AI's own verdicts (F5b).


### 6.4 Before / after: re-run once the accepted suggestions were applied (prompt 5)

| | Before (first run, 6.1) | After |
|---|---|---|
| Date | 2026-11-28 | 2026-11-28 |
| Commit tested | `535eeb72ac79f849eae503778eea36133ac38f03` | `091c453b98cd82b3d91b5bfa53666a493896aaa5` (after the prompt 6 changes: remaining S21 renames and the removed unused import in the tests) |
| Command | `python -m pytest -v` (run as `venv\Scripts\python.exe -m pytest -v`) | same |
| Platform | Windows 11, Python 3.15.2, pytest 9.2.0, FFmpeg 9.0.2 | same |
| **Result** | **106 collected – 98 passed, 8 failed, 0 skipped** (23.30 s) | **106 collected – 106 passed, 0 failed, 0 skipped** (9.37 s) |
| flake8 | 108 issues in the source files (default settings, at `3038305`) | **0** in the source files and **0** in `tests/` (flake8 7.5.0 with the project's `.flake8`, max-line-length 88) |

Most of the drop in run time comes from F3: its 20 s timeout no longer triggers. An intermediate run right after S20 (`2e48cc3`) also gave 106 passed (9.36 s).

| Failure | Test | Before | After | Fixed by |
|---|---|---|---|---|
| F1 | `test_resize_works_with_spaces_in_path` | FAILED | PASSED | **S17** – FFmpeg called with an argument list (`451a6f0`) |
| F2 | `test_inverse_zigzag_does_not_modify_its_input` | FAILED | PASSED | **S1** – precomputed index order, no `pop(0)` (`8375dbf`) |
| F3 | `test_inverse_zigzag_terminates_on_wrong_length` | FAILED | PASSED | **S1** – length check raises `ValueError` (`8375dbf`) |
| F4 | `test_rle_decode_of_encode_is_identity[empty]` | FAILED | PASSED | **S2** – `RLE([])` returns `[]` (`76729d7`) |
| F5a | `test_quantization_rejects_quality_outside_1_to_100[-5]` | FAILED | PASSED | **S5** – `ValueError` outside 1–100 (`465a076`) |
| F5b | `test_quantization_rejects_quality_outside_1_to_100[101]`, `[150]` | FAILED | PASSED | **S5** (`465a076`) |
| F6 | `test_single_symbol_gets_a_non_empty_code` | FAILED | PASSED | **S11** – single symbol gets code `'0'` (`755f40e`) |

How the "Fixed by" column was established: the affected tests were run right after each of these commits.
- F1 still failed after S21 (`acb539f`) and passed after S17 (`451a6f0`), where the full suite gave 106 passed.
- F2/F3 passed right after S1 (`8375dbf`).
- F4 passed right after S2 (`76729d7`).
- F5a/F5b passed right after S5 (`465a076`).
- F6 passed right after S11 (`755f40e`).

The Q = 0 case passed before and after. Before, it raised `ZeroDivisionError`; it now raises `ValueError`.

Tests were changed in three commits after they were written. No assertion, expected value or tolerance was changed. You can check this with `git log 535eeb7..HEAD -- tests`.
- S21 (`acb539f`): `RLE` → `rle_encode` and `RLE_decoder` → `rle_decode` in the calls, plus one section comment listing those names.
- S21 (`27d413e`, prompt 6): `DCT` → `dct`, `inv_DCT` → `inverse_dct`, `RLE_frequencies` → `rle_frequencies` and `MiniJPEG` → `mini_jpeg` in the calls and the import. Comments and docstrings in the tests that named these methods were updated too: the module docstrings of `test_dct_quantization.py` and `test_minijpeg.py`, their section header comments, and one comment in `test_color_translator.py`.
- `091c453` (prompt 6): removed the unused `import pytest` from `tests/test_huffman.py`.

No test still fails.

## 7. Changes applied (commit list)

All commits are on branch `ai-review`, starting from `3038305` (the reviewed code). Each code commit applies one suggestion; its ID starts the message. S20 (formatter) is the last code commit. The suggestions were applied in dependency order, not by ID. For example, S26 (helper) came before S5 (validation in the helper), and S22 (main guards) came before the script changes.

### 7.1 Commits

| Commit | Message | Files |
|---|---|---|
| `505f49f` | Add AI_REVIEW.md skeleton with context and first prompt | `AI_REVIEW.md` |
| `1a5e4aa` | Add AI code review (S1-S29) and pre-filled decision table | `AI_REVIEW.md` |
| `feff6ac` | Add pytest unit tests for all classes and public methods | `AI_REVIEW.md`, `requirements.txt`, `tests/conftest.py`, `tests/test_color_translator.py`, `tests/test_dct_quantization.py`, `tests/test_dwt.py`, `tests/test_huffman.py`, `tests/test_minijpeg.py` |
| `535eeb7` | Record prompt 3 verbatim in AI_REVIEW.md | `AI_REVIEW.md` |
| `3655e47` | Add test run results and per-failure analysis (section 6) and prompt 4 | `AI_REVIEW.md` |
| `78ba756` | Record student decisions (section 4), verdicts (section 6) and prompt 5 | `AI_REVIEW.md` |
| `3289e2e` | S25: import scipy.fft explicitly | `first_seminar.py` |
| `77d663e` | S26: extract quality-factor table scaling into one helper | `first_seminar.py` |
| `465a076` | S5: raise ValueError for quality factors outside 1-100 | `first_seminar.py` |
| `8375dbf` | S1: rebuild inverse_zigzag from a precomputed index order with a length check | `first_seminar.py` |
| `76729d7` | S2: return an empty list from RLE for empty input | `first_seminar.py` |
| `de50ab8` | S3: validate RLE_decoder input (even length, integer counts) | `first_seminar.py` |
| `eb82e34` | S4: document that RLE is generic, not JPEG's (zero-run, value) + EOB | `first_seminar.py` |
| `755f40e` | S11: give a single Huffman symbol the code '0' and reject empty input | `first_seminar.py` |
| `d05f314` | S9: compute the DCT as C @ X @ C.T with a self-built DCT-II matrix | `first_seminar.py` |
| `1cdd7fc` | S10: pad MiniJPEG input to a multiple of 8 and check the DCT block shape | `exercise8.py`, `first_seminar.py` |
| `1a04baf` | S8: convert loaded images to RGB and check for 3 channels in colour methods | `exercise2.py`, `exercise3.py`, `first_seminar.py` |
| `acb539f` | S21: rename RLE/RLE_decoder to rle_encode/rle_decode in code, callers and tests | `exercise7.py`, `exercise8.py`, `first_seminar.py`, `tests/test_color_translator.py` |
| `f1231ec` | S22: add __main__ guards and real module docstrings to exercises 2-7 | `exercise2.py`, `exercise3.py`, `exercise4.py`, `exercise5.py`, `exercise6.py`, `exercise7.py` |
| `99d0494` | S14: Huffman-code the RLE output (value, count pairs) instead of the raw sequence | `exercise7.py` |
| `a9f9389` | S24: round and clip the printed reconstruction, drop empty f-strings and unused variable | `exercise6.py`, `exercise7.py` |
| `4f4e7e7` | S27: build image paths from Path(__file__) instead of the working directory | `exercise2.py`, `exercise3.py`, `exercise4.py`, `exercise8.py`, `exercise9.py` |
| `451a6f0` | S17: call FFmpeg with argument lists instead of shell=True f-strings | `exercise4.py`, `exercise8.py`, `exercise9.py`, `first_seminar.py` |
| `4401126` | S18: fail loudly when FFmpeg is missing or fails (check=True, require_ffmpeg) | `exercise4.py`, `exercise8.py`, `exercise9.py`, `first_seminar.py` |
| `1a4a603` | S19: write generated files to a git-ignored output/ folder | `.gitignore`, `exercise4.py`, `exercise8.py`, `exercise9.py` |
| `a14b2f8` | S29: stop tracking regenerable .yuv files; generate them in exercise3.py | `.gitignore`, `exercise3.py`, `images/amazonas_411.yuv`, `images/amazonas_420.yuv`, `images/amazonas_422.yuv`, `images/amazonas_444.yuv` |
| `88ef8d3` | S15: search compression_level so the JPEG2000 file matches the JPEG size | `exercise9.py` |
| `3070c43` | S16: crop the DWT reconstruction to the original shape for odd sizes | `exercise9.py` |
| `89380ad` | S28: pin dependency versions and document setup, FFmpeg version and how to run each exercise | `README.md`, `requirements.txt` |
| `2e48cc3` | S20: format source files with black and fix remaining PEP8 issues | `.flake8`, `exercise2.py`, `exercise3.py`, `exercise4.py`, `exercise5.py`, `exercise6.py`, `exercise7.py`, `exercise8.py`, `exercise9.py`, `first_seminar.py` |
| `17a47e0` | Add before/after test results (section 6) and commit list (section 7) | `AI_REVIEW.md` |
| `9ff25b8` | Record prompt 6 and corrected decisions for S19, S21, S24 | `AI_REVIEW.md` |
| `27d413e` | S21: remaining snake_case renames | `exercise6.py`, `exercise8.py`, `first_seminar.py`, `tests/test_color_translator.py`, `tests/test_dct_quantization.py`, `tests/test_minijpeg.py` |
| `091c453` | tests: remove unused import | `tests/test_huffman.py` |
| `1a0a01e` | Update section 6 "after" results and section 7 after prompt 6 | `AI_REVIEW.md` |
| `6a99800` | S7: rewrite round-trip comment (student) | `exercise2.py` |
| *(this commit)* | AI_REVIEW: S7 applied, N1 decision, critical reflection | `AI_REVIEW.md` |

### 7.2 Suggestions and where they were applied

| ID | Decision | Applied in | What was applied |
|---|---|---|---|
| S1 | ACCEPTED | `8375dbf` | `inverse_zigzag` fills the matrix through the index order `zigzag(arange(64))`. It checks for exactly 64 values (`ValueError` otherwise) and does not modify its input. |
| S2 | ACCEPTED | `76729d7` | `RLE([])` (now `rle_encode`) returns `[]`. |
| S3 | ACCEPTED | `de50ab8` | `RLE_decoder` (now `rle_decode`) raises `ValueError` on odd length and casts counts with `int()`. |
| S4 | PARTIALLY ACCEPTED | `eb82e34` | Comment only: generic RLE vs JPEG (zero-run, value) + EOB. Implementation unchanged. |
| S5 | ACCEPTED | `465a076` | `ValueError` for quality factors outside 1–100, inside the S26 helper. |
| S6 | REJECTED | – | – |
| S7 | ACCEPTED | `6a99800` (by the student) | The round-trip comment in `exercise2.py` was rewritten by the student and committed unchanged by the AI. |
| S8 | ACCEPTED | `1a04baf` | `.convert("RGB")` in `exercise2.py`/`exercise3.py`. `rgb_to_yuv`/`yuv_to_rgb` raise `ValueError` unless the image is H×W×3; RGBA is also rejected. |
| S9 | ACCEPTED | `d05f314` | `DCT()` = `C @ X @ C.T`, where `C` is built by `_dct_matrix()` from the DCT-II formula, with comments. Measured: about 0.002 ms per block (it was about 1.9 ms). |
| S10 | ACCEPTED | `1cdd7fc` | `MiniJPEG` pads with edge replication to a multiple of 8 and crops after decoding. `DCT()` raises `ValueError` for blocks that are not 8×8. |
| S11 | ACCEPTED | `755f40e` | A single symbol gets the code `'0'`. `build_huffman_tree([])` raises `ValueError`. |
| S12 | REJECTED | – | – |
| S13 | REJECTED | – | – |
| S14 | ACCEPTED | `99d0494` | `exercise7.py` Huffman-codes the RLE output. The symbols are the (value, count) pairs, and the docstring sentence describing the method was updated to match. |
| S15 | ACCEPTED | `88ef8d3` | `exercise9.py` bisects `compression_level` until the JPEG 2000 size is closest to the JPEG size. |
| S16 | PARTIALLY ACCEPTED | `3070c43` | `DWT.decode(..., shape=None)` crops to `shape` if given; `exercise9.py` passes `img.shape`. Names unchanged. |
| S17 | ACCEPTED | `451a6f0` | All FFmpeg calls use argument lists without `shell=True`. |
| S18 | ACCEPTED | `4401126` | New `require_ffmpeg()` in `first_seminar.py`, called by `resize` and by Ex. 3, 4, 8 and 9. `check=True` on every call, and `ffmpeg_metric` raises instead of returning `None`. |
| S19 | PARTIALLY ACCEPTED | `1a4a603` | Generated files go to `output/`, which is git-ignored. `exercise8.py` FFmpeg call gets `-loglevel error`. See note N2. |
| S20 | ACCEPTED | `2e48cc3` | black 26.10.1 on `first_seminar.py` and `exercise2.py`–`exercise9.py`. Trailing whitespace removed; long comment/docstring lines re-wrapped with the words unchanged. New `.flake8` (max-line-length 88, as black). flake8 on these files: **108** issues at `3038305` (default settings, 79 columns) → **0** with the project's `.flake8` (88 columns); 39 if checked against the default 79 columns, all of them E501. See note N6. |
| S21 | ACCEPTED (corrected in prompt 6) | `acb539f`, `27d413e` | `RLE` → `rle_encode` and `RLE_decoder` → `rle_decode` (`acb539f`). `DCT` → `dct`, `inv_DCT` → `inverse_dct`, `RLE_frequencies` → `rle_frequencies` and `MiniJPEG` → `mini_jpeg` (`27d413e`). Every caller and the tests were updated; the class structure was kept. The student's prose in the exercise files (e.g. "our MiniJPEG") is unchanged. |
| S22 | ACCEPTED | `f1231ec` | `exercise2.py`–`exercise7.py`: explanation moved to a real module docstring, script body under `if __name__ == "__main__":`. |
| S23 | REJECTED | – | – |
| S24 | ACCEPTED | `a9f9389` | `exercise6.py` prints `np.clip(np.round(...))` instead of `astype(int)`, and the two f-strings without placeholders are fixed. `exercise7.py` unused `rle_decoder` removed. |
| S25 | ACCEPTED | `3289e2e` | `import scipy.fft`. |
| S26 | ACCEPTED | `77d663e` | `_scaled_q_table()` helper used by `quantization` and `dequantize`; the useless `np.round` in `dequantize` removed. |
| S27 | PARTIALLY ACCEPTED | `4f4e7e7` | `IMAGES = Path(__file__).resolve().parent / "images"` in every script. Fixed crop in Ex. 9 kept. |
| S28 | ACCEPTED | `89380ad` | Versions pinned in `requirements.txt` (incl. `pytest==9.2.0`). README "Setup & run" section with Python 3.15.2, FFmpeg 9.0.2 (full build, libopenjpeg) and a table of how to run each exercise. |
| S29 | ACCEPTED | `a14b2f8` | The 4 `.yuv` files untracked (`git rm --cached`; still on disk locally). `exercise3.py` now generates them in `output/`; `images/*.yuv` and `.vs/` git-ignored. History not rewritten. |

### 7.3 Checks after the changes

- `python -m pytest -v`: 106 passed (section 6.4).
- Every exercise script (`exercise2.py`–`exercise9.py`) was run once after S20 with the non-interactive matplotlib backend, so no windows opened. All finished without errors.
- `exercise8.py` now runs in about 16 s; with the loop DCT it needed about 5 min.
- **S9 changed the Exercise 8 results very slightly.** The matrix DCT rounds floating-point values in a different order, so a few coefficients that were exactly on a .5 boundary now round the other way. Before → after: QF 90: 1,640,345 → 1,640,341 RLE pairs; QF 50: 762,641 → 762,644; QF 10: 300,790 → 300,791. All PSNR changes are under 0.001 dB (e.g. QF 90: 39.84560 → 39.84549 dB). The FFmpeg numbers are identical. The "Results" comment in `exercise8.py` was kept as it is (student's decision, prompt 6), so it shows the numbers from before the change.
- After prompt 6 (`091c453`): `python -m pytest -v` gives 106 passed; flake8 gives 0 issues in the source files and in `tests/`.

### 7.4 Notes from the AI (facts for the student to check; no decisions taken)

- **N1 – Changed numbers in Ex. 9.** (The Ex. 8 changes are documented in 7.3.)
  - *Ex. 9:* with S15, the JPEG 2000 file is now the same size as the JPEG (159,814 B at `compression_level` 11 vs 156,850 B). At that size it measured **lower** than JPEG: PSNR 29.25 vs 31.98 dB, SSIM 0.856 vs 0.929.
  - The conclusion text in `exercise9.py` ("If JPEG2000 wins…") and the README screenshot `images/image.png` were made with the old, half-size JPEG 2000 file.
  - FFmpeg's `libopenjpeg` encoder defaults to `-irreversible 0`, the reversible 5/3 wavelet; the 9/7 wavelet used for lossy JPEG 2000 is `-irreversible 1`. That setting can affect this comparison. Not changed, because it was not part of any suggestion. Student's decision: see 7.5.
- **N2 – Part of S19 not applied.** In line with the corrected decision (PARTIALLY ACCEPTED, prompt 6), the input file name is not added to the `resize` output names; only the `output/` folder part was applied.
- **N4 – `exercise8.py` still crops the Y channel to a multiple of 8 before calling `mini_jpeg`.** Since S10, the function would also work without the crop. Kept at the student's request (prompt 6), so the results stay comparable with the reported ones.
- **N5 – An existing FFmpeg warning in Ex. 4.** The nearest-neighbour command prints "does not contain an image sequence pattern … use the -update option". The file is still written correctly. `exercise9.py` avoids this warning with `-update 1`. Not changed, because no review suggestion covered it.
- **N6 – Tests not reformatted.** S20 (black) was applied to the source files only, because the tests must not be modified.
- **N7 – History.** The `.yuv` files and the old outputs are still in earlier commits, so `.git` stays the same size, as decided in S29.
- **N8 – Tools installed outside the project.** black 26.10.1 and flake8 7.5.0 were installed in a temporary virtual environment in the AI session's scratch folder, not in the project's `venv`. Only `pytest` was installed in the project `venv` (it is in `requirements.txt`).

### 7.5 Student decisions on the AI notes

N1: REJECTED — I keep FFmpeg's default JPEG2000 settings, because Exercise 9 asks to compare the codecs as FFmpeg provides them, and tuning the wavelet type is beyond the scope of the exercise. My conclusion paragraph answers why JPEG is still used everywhere (compatibility, hardware support, decoding cost), which does not depend on which codec wins at this particular size. Known limitation: my conclusion text and images/image.png were produced with the earlier comparison, where the JPEG2000 file was about half the JPEG size. After S15, at equal size (JPEG2000 159,814 B vs JPEG 156,850 B) with FFmpeg's default reversible 5/3 wavelet, JPEG2000 scores lower (PSNR 29.25 vs 31.98 dB, SSIM 0.856 vs 0.929). This is probably because the 5/3 wavelet is designed for lossless coding, while lossy JPEG2000 normally uses the 9/7 wavelet.

## 8. Critical reflection

The AI was most useful for edge cases. All six failing tests (F1-F6) were caused by my code, not by the AI's tests: an unquoted input path, an infinite loop and a hidden side effect in inverse_zigzag, a crash on empty RLE input, no validation of the quality factor, and an undecodable Huffman code for a single symbol. None of them affected the results of the exercises, which is exactly why I had not found them myself.

The AI was weakest at the context of the assignment. Several suggestions contradicted or ignored what the slides ask for: reporting real Huffman bits when the slides allow RLE symbols (S13), adding asserts to a demo script that the test suite already covers (S23), and bit-exact libjpeg tables that the exercise does not require (S6). Its diagnosis of the failures also needed checking: for F5b it called its own test wrong using a libjpeg argument that contradicts its own verdict on F5a, and for F2 it offered to document a side effect instead of fixing it. I rejected both.

Being critical also applied to my own side. Two of my first reasons (S21, S24) were wrong about the code, and they were only corrected after checking them against the actual files. The most important lesson came from S15: once the JPEG2000 comparison was made fair (equal file size), the result changed. That showed me that a benchmark is only meaningful if the conditions are controlled, and that accepting a 'small' methodological suggestion can change a conclusion.
