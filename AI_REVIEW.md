# AI Code Review (Exercise 10)

**AI tool and model:** Claude Code (Anthropic CLI), model Claude Opus 5.5 (`claude-opus-5-5`)  
**Commit reviewed:** `303830521701952f7033b365c4764e1dd00acbd6` (`main`); changes on branch `ai-review`  
**Date:** 2026-11-28

The accept/reject decisions, the test-failure verdicts and a draft of the reflection were discussed with a second AI assistant (Claude, chat) and then checked and edited by me.

## 1. Prompts used

<details><summary>Prompt 1: Setup: branch, inventory and AI_REVIEW.md skeleton</summary>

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

</details>

<details><summary>Prompt 2: Code review</summary>

```text
Do a thorough code review of the whole repository. Do NOT change any code. Check in particular:
- Correctness against the theory: BT.601 RGB<->YUV coefficients, offsets, rounding and clipping to [0,255]; zigzag order and its inverse; DCT-II/IDCT normalisation (orthonormal?) and level shift (-128); quantization with the standard JPEG luminance table and how the quality factor (1-100) scales it, including edge cases Q=1 and Q=100; RLE edge cases (empty input, all zeros, trailing zeros, a single value); DWT perfect reconstruction; PSNR computation (data type, MAX=255, identical images).
- FFmpeg calls via subprocess: argument lists vs shell=True, error handling (check=True / return codes), paths with spaces, overwriting files (-y), what happens if FFmpeg is not installed.
- Readability: comments, docstrings, naming, PEP8 (run flake8 or pycodestyle if available and report the counts).
- Structure and reproducibility: duplicated code, hardcoded paths, a missing requirements.txt, large binary files in the repo.

Write the output into section 3 of AI_REVIEW.md as a numbered list of suggestions (S1, S2, ...). For each one give: file and line, severity (bug / risk / style), what you found, why it matters, and the change you propose. Pre-fill the section 4 table with the IDs and suggestions, and put "TODO (student)" in the Accepted/Rejected and Why columns. Commit.
```

</details>

<details><summary>Prompt 3: Unit tests</summary>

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

</details>

<details><summary>Prompt 4: Run the tests and analyse the failures</summary>

```text
Run: python -m pytest -v
Paste the summary (passed/failed/skipped) into section 6 of AI_REVIEW.md, with the date and commit hash.
For EACH failing test, do NOT fix anything. Write:
- the test name and the assertion error,
- evidence for both hypotheses: (A) a bug in the student's code, or (B) a wrong test (wrong expected value, unrealistic tolerance, misread specification), or (C) the environment,
- which hypothesis you think is more likely, and why.
Leave a "Verdict (student): TODO" line under each failure. Commit.
```

</details>

<details><summary>Prompt 5: Student decisions, verdicts and applying the changes</summary>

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

</details>

<details><summary>Prompt 6: Corrected decisions, remaining renames, Exercise 9 investigation</summary>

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

</details>

<details><summary>Prompt 7: S7, N1 decision and reflection</summary>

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

</details>

<details><summary>Prompt 8: Condense AI_REVIEW.md</summary>

```text
AI_REVIEW.md is too long. Restructure it so it contains only what the assignment asks for: the prompts used, a suggestion → accepted/rejected → why table, and the test results with whose fault each failure was. Do NOT change any code, tests or exercise answers. Only edit AI_REVIEW.md.

Use exactly this structure:

# AI Code Review (Exercise 10)
Context: at most 3 lines (AI tool and model, commit hash reviewed, date), plus this sentence: "The accept/reject decisions, the test-failure verdicts and a draft of the reflection were discussed with a second AI assistant (Claude, chat) and then checked and edited by me."

## 1. Prompts used
Every prompt of this session, numbered and VERBATIM (including this one). Put each one inside <details><summary>Prompt N: short title</summary> ... </details> so the section stays compact.

## 2. Suggestions: accepted / rejected / why
One table: ID | Suggestion | Decision | Why.
- Shorten the "Suggestion" column to 15 words at most per row.
- Keep my "Why" reasons VERBATIM. Do not shorten or rephrase them.
- Add N1 (Exercise 9 wavelet) as the last row, with my reason verbatim.
- Drop the File/line column.

## 3. Tests (pytest)
- The command to run them, and one line per run: before → after (passed/failed/skipped).
- One table: Failure | Test | Whose fault | Why, with these rows VERBATIM:
  F1 | resize with spaces in path | Mine | The input path wasn't quoted; same bug as S17.
  F2 | inverse_zigzag modifies its input | Mine | Hidden side effect; I rejected the AI's option of documenting it instead of fixing it.
  F3 | inverse_zigzag with 65 values | Mine | Infinite loop; the timing evidence rules out the environment.
  F4 | RLE round trip on empty input | Mine | A general encoder must not crash on valid input.
  F5a | Q = -5 | Mine | A negative Q acting as the best quality is wrong under any convention.
  F5b | Q = 101, 150 | Mine (AI verdict rejected) | My S5 rule is to raise an error outside 1-100 and the test checks that; the AI's libjpeg argument contradicts its own F5a verdict.
  F6 | Huffman single symbol | Mine | Copied from GeeksforGeeks, but copied code is my responsibility.
- Add one line saying which suggestion fixed each failure, and that all tests pass after the changes (only if that is true, so run python -m pytest -v now to check).

## 4. Reflection
Replace the old section 8 with this text VERBATIM:
"All six failing tests were caused by my code, not by the AI's tests: the AI was very good at finding edge cases I had never tried. It was weakest at the context of the assignment. Several suggestions ignored what the slides ask for (S6, S13, S23), and two of its failure diagnoses (F2, F5b) were wrong, so I rejected them. Making the JPEG2000 comparison fair (S15) changed the result, which taught me that a benchmark is only meaningful if its conditions are controlled. I keep my original Exercise 9 conclusion and screenshot; they were made with the earlier half-size comparison (see N1)."

Remove everything else: the raw review output, the per-file test coverage table, the commit list and the long notes (the git history already shows the commits).

Final checks: all prompts are present and verbatim; no "TODO" is left anywhere; the Markdown tables and <details> blocks are valid; the test results match a fresh pytest run. Commit as "AI_REVIEW: condense to required content", then push the ai-review branch to GitHub (git push -u origin ai-review). Do NOT merge it into main.
```

</details>

## 2. Suggestions: accepted / rejected / why

| ID | Suggestion | Decision | Why |
|---|---|---|---|
| S1 | `inverse_zigzag` loops forever with more than 64 values and empties the caller's list. | ACCEPTED | This is a real bug: with more than 64 values the loop never ends, and it changes the caller's list as a side effect. A precomputed zigzag index order with a length check is simpler and always ends. |
| S2 | RLE crashes with `IndexError` on empty input. | ACCEPTED | An empty input is a valid edge case, and an encoder should return an empty list instead of crashing. |
| S3 | RLE decoder silently drops an odd trailing element and fails on float counts. | ACCEPTED | Silently dropping an odd trailing element hides corrupted data. Raising a ValueError on odd length and casting counts with int() makes the decoder robust. |
| S4 | RLE differs from JPEG's (zero-run, value) + EOB scheme; add it or document. | PARTIALLY ACCEPTED | Exercise 7 asks for generic RLE of a series of values, and Exercise 8 depends on its current interface, so I keep the implementation. I only add a comment explaining that real JPEG uses (zero-run, value) pairs plus an EOB symbol. |
| S5 | No quality-factor validation: Q=0 crashes, out-of-range Q acts like Q=100. | ACCEPTED | The slides define the quality factor as 1-100. Q=0 crashes with ZeroDivisionError and out-of-range values silently act like Q=100, so I raise a ValueError outside 1-100. |
| S6 | Q-table scaling differs slightly from libjpeg's integer formula. | REJECTED | The assignment does not require bit-exact libjpeg tables. The differences are rounding of individual table entries with a negligible effect on PSNR. Matching libjpeg would not make the Exercise 8 comparison fairer either, because FFmpeg's -q:v does not use the IJG 1-100 quality scale. |
| S7 | Round-trip comment: main cause is uint8 YUV storage and the studio range. | ACCEPTED | The AI is right: the main cause of the round-trip error is storing YUV as uint8 and the studio range (Y uses 220 levels instead of 256), which maps several RGB values to the same YUV value. Coefficient rounding is secondary. I rewrite the comment myself. |
| S8 | Colour methods assume H×W×3 images; convert to RGB and check the shape. | ACCEPTED | PNGs with an alpha channel or in grayscale would break the colour methods. Adding .convert("RGB") when loading and a shape check is cheap and prevents confusing errors. |
| S9 | Four-loop DCT is about 130× slower than SciPy; use `C @ X @ C.T`. | ACCEPTED | About 100 s per quality factor makes Exercise 8 impractical. C @ X @ C.T is still my own DCT, because I build the DCT matrix C myself from the DCT-II formula, so it keeps the "write it yourself" extra points. I keep the matrix construction commented so the formula stays visible. |
| S10 | DCT and MiniJPEG crash when the image size is not a multiple of 8. | ACCEPTED | Real images are not always multiples of 8. Padding by edge replication (as JPEG does) and cropping after decoding is the correct behaviour. |
| S11 | Huffman gives a single symbol an empty code; empty input crashes. | ACCEPTED | A block with only one symbol (for example all zeros) is common after quantization, and an empty code '' cannot be decoded. I give a single symbol the code '0' and handle empty input. |
| S12 | `psnr` of identical images returns inf with a RuntimeWarning; handle it explicitly. | REJECTED | An infinite PSNR for identical images is mathematically correct, and the RuntimeWarning is harmless. It never happens in Exercise 8 because the compression is lossy, so extra code adds nothing. |
| S13 | Sizes compared as RLE pairs vs FFmpeg bytes; measure real Huffman bits. | REJECTED | The slides explicitly allow reporting the compressed size as "RLE symbols or bytes", and Huffman is only a bonus. I state the units clearly in the report so the comparison with FFmpeg's bytes is not misread. |
| S14 | Exercise 7 Huffman-codes the raw sequence, not the RLE output. | ACCEPTED | The bonus asks for "Huffman coding of the RLE output". Coding the raw sequence does not follow the specification and makes the RLE step pointless in the bitstream. |
| S15 | JPEG2000 file is about half the JPEG size; tune `compression_level`. | ACCEPTED | Exercise 9 requires both files at the same size. Comparing a JPEG2000 that is half the size is a methodological error, so I tune compression_level until the sizes match. |
| S16 | DWT encode/decode do no compression; odd image sizes change the output shape. | PARTIALLY ACCEPTED | I keep the encode/decode names because they match the slide's wording ("encodes and decodes with the DWT") and the DCT class. The transform itself is what the exercise asks for, not compression. I accept cropping the reconstruction for odd sizes, since it must have the original shape. |
| S17 | FFmpeg called via `shell=True` f-strings; unquoted paths break with spaces. | ACCEPTED | Paths with spaces are common on Windows, and shell=True with f-strings breaks on them (and allows shell injection). Argument lists are the correct way to call FFmpeg from subprocess. |
| S18 | No `check=True` or FFmpeg check; `ffmpeg_metric` can silently return None. | ACCEPTED | Silent failures are dangerous: if FFmpeg fails, ffmpeg_metric returns None and the report would contain wrong results without any error. check=True and an explicit check that FFmpeg is installed make failures visible. |
| S19 | Generated files are written into `images/`; use a git-ignored `output/` folder. | PARTIALLY ACCEPTED | Inputs and generated outputs should be separate, and the slides warn against uploading large files, so regenerable outputs now go to a git-ignored output/ folder. I do not apply the part that adds the input file name to the resize output names, because it would break two existing tests and does not fix a bug. |
| S20 | 108 flake8 (PEP8) issues; run a formatter. | ACCEPTED | The slides say PEP8 is a plus. I apply the formatter in one separate commit at the end so the functional changes stay easy to review in the history. |
| S21 | Non-snake_case method and function names (`RLE`, `DCT`, `MiniJPEG`, …). | ACCEPTED | DCT and inv_DCT are methods and MiniJPEG is a function, not classes, so PEP8 requires snake_case for all of them. I rename DCT→dct, inv_DCT→inverse_dct, RLE→rle_encode, RLE_decoder→rle_decode, RLE_frequencies→rle_frequencies and MiniJPEG→mini_jpeg, and keep the current class structure. |
| S22 | No `__main__` guard in exercises 2–7; explanations are not real module docstrings. | ACCEPTED | Without a __main__ guard, importing a script runs it, including FFmpeg calls. Moving the explanations into real module docstrings is also cheap and correct. |
| S23 | `exercise5.py` never asserts the zigzag and inverse zigzag results. | REJECTED | exercise5.py is a demo script meant to print and show the result. Correctness checks belong in the pytest suite, which now covers zigzag and inverse_zigzag. |
| S24 | Printed block truncated with `astype(int)`; empty f-strings; unused variable. | ACCEPTED | The quantization already rounds. The astype(int) only affects the printed reconstructed block, but truncating there shows values up to 1 lower than the real reconstruction, so rounding makes the printout correct. The f-strings without placeholders and the unused variable are trivial clean-ups. |
| S25 | `import scipy` then `scipy.fft` relies on SciPy loading submodules on demand. | ACCEPTED | Importing scipy.fft explicitly is clearer and does not depend on the SciPy version loading submodules on demand. |
| S26 | Quality-factor scaling code is duplicated in `quantization` and `dequantize`. | ACCEPTED | Extracting the quality scaling into one helper removes duplicated code, and the S5 validation then lives in a single place. |
| S27 | Hard-coded relative `images/` paths and a fixed crop in Exercise 9. | PARTIALLY ACCEPTED | Paths relative to the working directory break when the scripts are run from another folder, so I build them from Path(__file__). I keep the fixed crop in Exercise 9 because it is deliberate: it zooms into the region where blocking and ringing are visible for the screenshots. |
| S28 | Unpinned requirements; FFmpeg version and run instructions not documented. | ACCEPTED | Reproducibility: anyone grading the repo must be able to run it. I pin the dependency versions and document the FFmpeg version and how to run each exercise in the README. |
| S29 | About 34 MB of binaries in the repo; `.yuv` files are regenerable; `.vs/` not ignored. | ACCEPTED | The slides ask not to upload large files. I remove the regenerable .yuv files from the repo and git-ignore them and .vs/. I do not rewrite the git history, because the history is part of the evaluation. |
| N1 | Exercise 9: FFmpeg's JPEG2000 defaults to the reversible 5/3 wavelet, not lossy 9/7. | REJECTED | I keep FFmpeg's default JPEG2000 settings, because Exercise 9 asks to compare the codecs as FFmpeg provides them, and tuning the wavelet type is beyond the scope of the exercise. My conclusion paragraph answers why JPEG is still used everywhere (compatibility, hardware support, decoding cost), which does not depend on which codec wins at this particular size. Known limitation: my conclusion text and images/image.png were produced with the earlier comparison, where the JPEG2000 file was about half the JPEG size. After S15, at equal size (JPEG2000 159,814 B vs JPEG 156,850 B) with FFmpeg's default reversible 5/3 wavelet, JPEG2000 scores lower (PSNR 29.25 vs 31.98 dB, SSIM 0.856 vs 0.929). This is probably because the 5/3 wavelet is designed for lossless coding, while lossy JPEG2000 normally uses the 9/7 wavelet." |

## 3. Tests (pytest)

Run from the repository root: `python -m pytest -v` (tests that need FFmpeg are skipped if it is not installed).

- Before the changes (commit `535eeb7`): 106 tests – 98 passed, 8 failed, 0 skipped.
- After the changes (commit `4f1c145`, fresh run): 106 tests – 106 passed, 0 failed, 0 skipped.

| Failure | Test | Whose fault | Why |
|---|---|---|---|
| F1 | resize with spaces in path | Mine | The input path wasn't quoted; same bug as S17. |
| F2 | inverse_zigzag modifies its input | Mine | Hidden side effect; I rejected the AI's option of documenting it instead of fixing it. |
| F3 | inverse_zigzag with 65 values | Mine | Infinite loop; the timing evidence rules out the environment. |
| F4 | RLE round trip on empty input | Mine | A general encoder must not crash on valid input. |
| F5a | Q = -5 | Mine | A negative Q acting as the best quality is wrong under any convention. |
| F5b | Q = 101, 150 | Mine (AI verdict rejected) | My S5 rule is to raise an error outside 1-100 and the test checks that; the AI's libjpeg argument contradicts its own F5a verdict. |
| F6 | Huffman single symbol | Mine | Copied from GeeksforGeeks, but copied code is my responsibility. |

Fixed by: F1 → S17, F2 and F3 → S1, F4 → S2, F5a and F5b → S5, F6 → S11. After these changes all 106 tests pass.

## 4. Reflection

All six failing tests were caused by my code, not by the AI's tests: the AI was very good at finding edge cases I had never tried. It was weakest at the context of the assignment. Several suggestions ignored what the slides ask for (S6, S13, S23), and two of its failure diagnoses (F2, F5b) were wrong, so I rejected them. Making the JPEG2000 comparison fair (S15) changed the result, which taught me that a benchmark is only meaningful if its conditions are controlled. I keep my original Exercise 9 conclusion and screenshot; they were made with the earlier half-size comparison (see N1).
