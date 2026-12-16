# Qwen 4 vs Qwen 3.6 on a MacBook: results in plain words

Run on 9 Dec 2026. The speed, load and quiz suite ran 15:59 to 16:23 EAT (24 minutes). The build, drawing and agent tests ran later the same day and are timed separately below. Every number below comes from the files in results/ and was produced by the scripts in this folder. Nothing is estimated.

**The machine:** Apple M5 Pro, 64 GB memory, macOS 26.6.2 (25G83).
**The software:** Python 3.12.13, MLX 0.32.5, mlx-lm 0.1.dev1008+g9e1accb77 (a pinned fork, jundot/mlx-lm commit 9e1accb, already installed on 5 Dec because released mlx-lm could not load Qwen 4), transformers 5.26.0.
**The models (both 4-bit; referred to by name, Qwen 3.6 and Qwen 4):**

| | Qwen 3.6 35B-A3B 4-bit | Qwen 4 35B-A3B 4-bit |
|---|---|---|
| Folder | ~/.lmstudio/models/lmstudio-community/Qwen3.6-35B-A3B-MLX-4bit | ~/.lmstudio/models/mlx-community/Qwen4-35B-A3B-4bit |
| Size on disk (decimal GB, 1 GB = 1,000,000,000 bytes; allocated disk usage from du) | 20.4 GB | 32.2 GB |
| config.json fingerprint (sha256, first 16) | a822a9e48b0aafbe | 437067504388d446 |

A "token" is a piece of a word. In English, 100 tokens is roughly 75 words.

## The short version

1. **Qwen 3.6 writes faster:** about 102 tokens per second against 63 for Qwen 4 (about 60% faster).
2. **Qwen 4 got every quiz question right (42 of 42).** Qwen 3.6 got 38 of 42. All 4 misses were coding questions where it kept thinking and never gave an answer.
3. **Qwen 4 finished the whole quiz in 2.2 minutes; Qwen 3.6 took 16.5 minutes**, because Qwen 3.6 thinks much longer before answering (a median of 906.5 tokens per question against 110.5).
4. **Qwen 4 needs more memory:** about 34 GB at peak against 21 GB.
5. **Qwen 4 is slower to load:** 5.5 seconds against 1.3 seconds.

## 1. Writing speed (charts/speed_writing.png)

How fast the model produces its answer, once it has started.

| | Short question (~100 tokens in) | Long document (~4,000 tokens in) |
|---|---|---|
| Qwen 3.6 | 101.7 tokens/s | 97.2 tokens/s |
| Qwen 4 | 63.4 tokens/s | 57.0 tokens/s |

In simple words: Qwen 3.6 types its reply faster, about 1.6 times as fast. Both slow down a little when they have a long document to keep in mind. Each figure is the median of 3 timed runs of 256 new tokens, after one warm-up run.

## 2. Reading speed (charts/speed_reading.png)

How fast the model reads your prompt before it starts answering.

| | Short question | Long document |
|---|---|---|
| Qwen 3.6 | 639 tokens/s | 3,068 tokens/s |
| Qwen 4 | 532 tokens/s | 1,377 tokens/s |

In simple words: on a long document Qwen 3.6 reads more than twice as fast. Both read long prompts faster per token than short ones because the chip works best on big batches.

## 3. Wait before the first generated token (charts/time_to_first_token.png)

The timer stops at the first generated token, which can be part of the model's thinking, not the first word of the answer.

| | Short question | Long document |
|---|---|---|
| Qwen 3.6 | 0.14 s | 1.30 s |
| Qwen 4 | 0.19 s | 2.90 s |

In simple words: for a normal question both feel instant. With a 4,000-token document pasted in, Qwen 4 makes you wait about 3 seconds before it starts, Qwen 3.6 about 1.3 seconds.

## 4. Memory (charts/memory.png)

| | Weights alone | Peak while running (long document) |
|---|---|---|
| Qwen 3.6 | 19.5 GB | 21.5 GB |
| Qwen 4 | 32.2 GB | 34.3 GB |

In simple words: Qwen 4 takes about half of this 64 GB Mac while it runs; Qwen 3.6 takes about a third. On a 32 GB Mac, Qwen 4 in this 4-bit version would not fit comfortably; Qwen 3.6 would. (Memory is MLX's own memory reading, in decimal GB, 1 GB = 10^9 bytes. It is MLX allocation, not total system RAM. The 32 GB Mac point is an inference from one workload; no 32 GB Mac was tested.)

## 5. Load time (charts/load_time.png)

| | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| Qwen 3.6 | 2.27 s | 1.25 s | 1.33 s | 1.33 s |
| Qwen 4 | 5.90 s | 5.51 s | 5.50 s | 5.51 s |

In simple words: both start quickly. These are "warm" loads (the model files had been read recently, so macOS had them cached). A first load after a restart will take longer for both.

## 6. Quality quiz (charts/quality_by_category.png)

42 questions written for this test, each checked automatically by a script, with thinking mode on for both models (their default).

| Category | Questions | Qwen 3.6 | Qwen 4 |
|---|---|---|---|
| Math word problems | 10 | 10 (100%) | 10 (100%) |
| Coding (code run against unit tests) | 8 | 4 (50%) | 8 (100%) |
| Following format instructions | 8 | 8 (100%) | 8 (100%) |
| Short summaries with key facts | 4 | 4 (100%) | 4 (100%) |
| Kenyan and general knowledge | 12 | 12 (100%) | 12 (100%) |
| **Total** | **42** | **38 (90.5%)** | **42 (100%)** |

In simple words: on everything except coding, the two models tied with perfect scores, so this quiz is too easy to separate them there. The difference is in coding. Qwen 3.6's four coding misses were not wrong code: it wrote correct-looking code inside its thinking, then kept second-guessing itself ("I will output this. Wait, ...") until it hit the 8,192-token limit and never gave a final answer. Under the rules (same limit for both, only the final answer counts), those count as wrong. Qwen 4 answered every coding question in a few hundred tokens.

## 7. How long each model thinks (charts/quiz_time.png, charts/tokens_per_answer.png)

| | Median tokens written per question (thinking included) | Time for all 42 questions |
|---|---|---|
| Qwen 3.6 | 906.5 | 16.5 minutes |
| Qwen 4 | 110.5 | 2.2 minutes |

Median tokens by category, Qwen 3.6 vs Qwen 4: math 1,030 vs 168; coding 5,311 vs 265; instructions 660 vs 58; summaries 1,356 vs 164; knowledge 187 vs 19.

In simple words: Qwen 3.6 types faster, but it writes about 8 times more before it answers, so on this quiz Qwen 4 gives you the answer much sooner. On other tests Qwen 4 was slower (every drawing, the to-do build and the single agent tasks).

## 8. Speed vs quality (charts/speed_vs_quality.png)

Qwen 3.6 sits further right (faster typing, 102 tokens/s) and lower (90% correct). Qwen 4 sits higher (100% correct) but further left (63 tokens/s). Neither wins both. Because Qwen 4 thinks so much less, it is still the quicker of the two at getting to a finished answer on this quiz.

## How the test was done

- Same script, prompts and settings for both models. Temperature 0 (the model always picks its most likely next token), so results repeated in the checks that were run (see determinism_check). That does not prove every prompt, machine or runtime repeats exactly, and identical output does not mean identical timing. Speed: 1 warm-up plus 3 timed runs per prompt, median reported. Quality: one run, because temperature 0 is deterministic; a repeat of one question per category gave identical text for both models (determinism_check in the JSON).
- Thinking: both models' chat templates open a think block. Only the text after the model closes its thinking is scored. If a model does not close its thinking within 8,192 tokens, the answer is empty and scored wrong. Same rule for both.
- Code answers were run against unit tests in a separate Python process with a 10-second timeout.
- One model in memory at a time, each in its own process. LM Studio had no model loaded.
- Answer keys and scoring were checked by selftest.py (reference answers pass, wrong answers fail, math answers recomputed independently) and by an independent reviewer (Codex, model gpt-6.1-sol, read-only, two passes). The reviewer found checker weaknesses that were fixed; all saved outputs were then re-scored with the fixed checkers (rescore.py) and no score changed.

## Limits to keep in mind

- 42 questions is a small quiz. On most categories both models scored 100%, so the quiz does not show which is smarter outside coding.
- The summary check looks for key facts, not writing quality.
- Speeds move a little with what else the Mac is doing. In one earlier single test run (not part of these results) Qwen 4 read the long document at about 2,036 tokens/s, so treat reading speed as approximate. The three timed Qwen 4 short-prompt runs read at 538, 532 and 268 tokens/s; the median (532) is reported.
- The Qwen 4 runtime is an unreleased mlx-lm fork, so Qwen 4 speed may improve once official support lands.
- Both are 4-bit versions. The Qwen 4 files are larger (32.2 GB vs 20.4 GB) even though both are 4-bit versions. See "Blog facts" below for the reason.

## Files

- results/summary.json, results/results.csv: headline numbers.
- results/qwen3.6-35b-a3b-4bit.json, results/qwen4-35b-a3b-4bit.json: every run, every raw model output.
- results/*.items.csv: pass or fail per question. results/*.load.jsonl: load runs.
- charts/*.png: the charts named above.

## Blog facts

Added 9 Dec 2026, after the main results. All figures below were recomputed from the saved files in results/ or measured on the Mac.

### 1. Tokens per answer: chart and text now agree on 906.5 and 110.5

- There are 42 quiz questions, an even number, so the median is the average of the two middle values (the 21st and 22nd when sorted).
- Qwen 3.6: the two middle values are 892 and 921 tokens, so the median is (892 + 921) / 2 = **906.5**.
- Qwen 4: the two middle values are 81 and 140 tokens, so the median is (81 + 140) / 2 = **110.5**.
- Why the chart showed 906 and 110: the chart drew the label with no decimals, which rounds a value ending in .5 to the nearest even number. RESULTS.md had rounded .5 up, giving 907 and 111. Neither rounded number is the exact median.
- Fix: charts.py now labels this chart with one decimal, so charts/tokens_per_answer.png shows **906.5** and **110.5**, and the two places in RESULTS.md that said 907 and 111 now say 906.5 and 110.5.
- Same rounding quirk in the per-category medians in section 7: the exact values are math 1,029.5 vs 168; coding 5,310.5 vs 265; instructions 660 vs 58; summaries 1,356 vs 163.5; knowledge 186.5 vs 19 (Qwen 3.6 vs Qwen 4). Section 7 shows them rounded.

### 2. How much of Qwen 3.6's quiz time went to the 4 coding questions that hit the limit

| Question | Tokens written | Time |
|---|---|---|
| code01 | 8,192 (limit) | 149.11 s (2.49 min) |
| code03 | 8,192 (limit) | 125.64 s (2.09 min) |
| code05 | 8,192 (limit) | 128.25 s (2.14 min) |
| code08 | 8,192 (limit) | 126.96 s (2.12 min) |
| **4 together** | | **529.96 s (8.83 min)** |

The whole quiz took Qwen 3.6 987.46 s (16.46 min, shown as 16.5). So these 4 questions used **53.7%** of Qwen 3.6's quiz time. In simple words: more than half of its quiz time went to 4 coding questions it never finished answering.

### 3. Where the models come from, and why Qwen 4's files are bigger

| | Qwen 3.6 | Qwen 4 |
|---|---|---|
| Hugging Face repo | lmstudio-community/Qwen3.6-35B-A3B-MLX-4bit | mlx-community/Qwen4-35B-A3B-4bit |
| URL | https://huggingface.co/lmstudio-community/Qwen3.6-35B-A3B-MLX-4bit | https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit |
| Base model named in the README | Qwen/Qwen3.6-35B-A3B | Qwen/Qwen4-35B-A3B |
| Exact size of all files | 20,429,177,161 bytes | 32,179,121,784 bytes |
| Size in GB (1 GB = 1,000,000,000 bytes) | 20.43 GB | 32.18 GB |

- Both pages loaded when checked, and each page title matches its repo ID.
- The Qwen 4 folder also holds a small download cache (.cache) of 6,024 bytes, included above.
- Note on units: all memory and disk figures in this file now use decimal GB (1 GB = 1,000,000,000 bytes). Earlier versions gave the disk size as 19.0 and 30.0 and the weights as 18.2 and 29.9, which were GiB numbers labelled GB.

Why Qwen 4 is bigger (one line): Qwen 4 carries an extra n-gram lookup table (its "PLE" per-layer embedding) that Qwen 3.6 does not have: 11.53 GB of the files and 20.5 billion extra parameters, while the rest of each model is almost the same size (20.62 GB vs 20.40 GB).

Sources (OBSERVED on the Mac):
- Weight files: Qwen 4 has tensors named model.layers.1.ple.ple_embedding.ngram_embedding.* (for example shape [10,000,019, 16] stored as 4-bit). Qwen 3.6 has none.
- Qwen 4 config.json, text_config: ple_layer_ids [2], ple_embed_dim 2048, ngram_size 3, ngram_vocab_size_base 10000000, split_ngram_parts 128. Qwen 3.6's config has no PLE fields.
- Counting the weights in the files: Qwen 3.6 has 35.13 billion parameters; Qwen 4 has 55.96 billion (35.46 billion plus 20.5 billion in the n-gram table). The Qwen 4 Hugging Face page lists "56B params".
- Quantization is not the cause: both configs say bits 4, group_size 64, mode affine. Qwen 3.6 even keeps 80 small router layers at 8 bits, and its vision part is the same size in both (0.89 GB, bf16).

### 4. How long the full benchmark run took

- results/run_log.txt: start 2026-12-09 15:59:36 EAT, end 2026-12-09 16:23:29 EAT.
- That is **1,433 seconds = 23 minutes 53 seconds**, which rounds to **24 minutes**. It did not take 25 minutes.
- Per model, from the timestamps inside each result file: Qwen 3.6 15:59:46 to 16:19:25 (1,179 s), Qwen 4 16:20:09 to 16:23:28 (199 s). The gaps are the three load-time runs and the 20-second pause between models.

## Build test

Added 9 Dec 2026. Each model was given the same 3 prompts, one per small project, and had to write the whole project. Same settings for both models: temperature 0, thinking on (the default), 16,384 token limit. Each project was generated 3 times. The generated code was run exactly as the model produced it (same extraction rule for both: the last fenced code block in the answer after the thinking) and graded by hidden tests in a temporary folder with timeouts. Nothing in the model output was fixed by hand.

Projects and hidden tests:
- **To-do web app** (one HTML file: add, complete, delete, saved in localStorage): 11 checks in headless Chromium with Playwright.
- **M-Pesa SMS parser** (Python function returning transaction code, amount, party, date, balance): 15 pytest cases with made-up SMS covering sent, received, paybill/till and withdraw messages.
- **Notes REST API** (FastAPI, create, list, read, update, delete): 13 pytest cases using the in-process test client.

Test tools were installed, with Ian's OK, into a separate venv inside this folder (qwen-bench/.venv-build) with Playwright's headless Chromium in qwen-bench/.pw-browsers.

### Results (median of 3 runs; best of 3 in brackets)

| Project | Model | Hidden tests passed | Time including thinking | Tokens written (thinking included) | Lines of code |
|---|---|---|---|---|---|
| To-do web app | Qwen 3.6 | 11/11 (best 11/11) | 25.5 s (best 19.3 s) | 1,630 | 192 |
| To-do web app | Qwen 4 | 11/11 (best 11/11) | 67.1 s (best 66.2 s) | 1,652 | 208 |
| M-Pesa SMS parser | Qwen 3.6 | 7/15 (best 7/15) | 182.9 s (best 182.0 s) | 11,556 | 18 |
| M-Pesa SMS parser | Qwen 4 | 0/15 (best 0/15) | 298.5 s (best 268.8 s) | 16,384 (limit) | 0 |
| Notes REST API | Qwen 3.6 | 13/13 (best 13/13) | 96.0 s (best 94.5 s) | 6,097 | 40 |
| Notes REST API | Qwen 4 | 13/13 (best 13/13) | 81.7 s (best 79.5 s) | 4,263 | 77 |

Charts: charts/build_tests_passed.png and charts/build_time.png.

### In simple words

- **To-do web app: tie on quality, Qwen 3.6 faster.** Both built an app that passed all 11 checks. Qwen 3.6 finished in about 25 seconds, Qwen 4 in about 67 seconds.
- **Notes REST API: tie on quality, Qwen 4 faster.** Both passed all 13 tests. Qwen 4 finished in about 82 seconds, Qwen 3.6 in about 96 seconds, and wrote fewer tokens.
- **M-Pesa SMS parser: neither built a working parser.** Qwen 3.6 produced a parser, but it passed only 7 of 15 cases. It failed on both withdraw messages (in one, the "party" came out as "Ksh1,000.00"), on the lowercase "ksh" message, and on some sent, received and paybill messages. Qwen 4 never finished its thinking: in all 3 runs it hit the 16,384-token limit without closing its thinking, so there was no final answer to test (0/15). Its raw output does contain draft parser code inside the thinking, but under the same rule used for the quiz, only the final answer after the thinking counts.
- **Repeats:** at temperature 0 all 3 runs of each project gave identical code (or identical raw output) for both models, so the median and best-of-3 scores are the same.

### Things that affect the timing

- The Mac went into low-power sleep (battery at 1%) at 17:14:39 EAT and woke at 18:20:29 EAT (from the Mac's power log, saved in results/evidence/pmset-sleep-log.txt), during Qwen 4's first M-Pesa run, which was saved at 18:22:30 EAT. That run is recorded as 577.0 s, about twice Qwen 4's other two M-Pesa runs (268.8 s and 298.5 s). The median is the middle of the three values, so here it is the 298.5 s run. Whether the sleep is inside that 577.0 s is not known (HYPOTHESIS).
- The earlier interrupted run with the first M-Pesa prompt (no sample messages) is kept separately in results/builds_pilot_no_examples/ and is not part of these results.

### Files

- results/builds/<model>/<project>/run<n>/: raw.txt (full output), answer.txt (after thinking), code file, meta.json (tokens, time), check.json (each hidden test).
- results/builds/build_summary.json and results/builds/build_results.csv: the table above.
- build_gen.py (generation), build_check.py (grading), build_charts.py (charts), build/ (prompts and hidden tests; build/build_gen.py and build/build_check.py are the same files as in the folder root).
- build/prompts.json is the one prompt file used for both models (sha256 7b388fd8575c5245f0ea5a34e4a74f37e52403ca357d3618c596375473553521). Its M-Pesa prompt includes one sample message for each of the 4 message types.

## SVG test

Both models were asked to draw 8 pictures as SVG code. Same settings as the build test: temperature 0, thinking on, 16,384-token limit per answer, only the text after the closing think tag is used, models run one at a time. One run per prompt (see "Determinism" below). Nothing was fixed by hand: the SVG is whatever the model wrote, extracted by one rule for both models.

### Prompts, rubric and hashes (OBSERVED)
- The 8 prompts were written down in `svg/prompts.json` and the 0 to 3 rubric in `svg/rubric.json` BEFORE any model ran.
- sha256 of `svg/prompts.json`: `59f5431f68098cffea61b35f672b2c75e4d86e0003d41f24e405c0ccbe05a057`
- sha256 of `svg/rubric.json`: `f35bbf3298beeaca071bfe4cb8e6e3d7e539a7c9bf70bd4851f3731b02498299`
- sha256 (first 16 characters) of each prompt text: icon d5b7f7aac55a5f3a, kenya_flag 063ce158af7c8318, pelican_bike d2df76b389d1fd19, bar_chart 8c1a8d9df466dc98, matatu 36de96e7437b7c62, badge 432e8ac55766de32, analog_clock 4fb24515e90dc5bd, savanna_scene c3836337d0db1b52.
- Every prompt ends with the same sentence: one self-contained SVG, no external images, fonts or scripts, with a viewBox, code only. So "has a viewBox" is also a check that the model followed the instruction.
- Rubric: 0 = no usable drawing, 1 = recognisable attempt with several required items missing or wrong, 2 = mostly right with one or two misses or crude, 3 = every required item present and clean. Each prompt also has its own checklist (for example the flag: black, red, green stripes in that order, thin white stripes between them, red shield with a black and white pattern, two crossed spears).

### How the SVG was extracted, rendered and checked (OBSERVED)
- Extraction rule, same for both: the last fenced code block that contains an svg tag; otherwise the last svg element found in the answer; otherwise nothing. If the model ran out of tokens while still thinking, there is no answer and no drawing.
- Rendering: headless Chromium from Playwright in `.venv-build` (the SVG is shown as an image, so scripts and network are off). cairosvg is not installed and was not used. A drawing that is not valid XML or does not render is recorded as a failure and not repaired.
- Objective checks per drawing: valid XML, renders, has a viewBox, time and tokens (including thinking), file size, whether the token limit was hit. Results are in `results/svg/svg_summary.csv` and `.json`.

### Results
| Prompt | Model | Valid XML | Renders | Has viewBox | Time | Tokens | Hit 16,384 limit | Blind score (0 to 3) |
|---|---|---|---|---|---|---|---|---|
| Simple icon (house) | Qwen 3.6 | yes | yes | yes | 11 s | 932 | no | 3 |
| Simple icon (house) | Qwen 4 | yes | yes | yes | 14 s | 598 | no | 3 |
| Kenyan flag | Qwen 3.6 | yes | yes | yes | 161 s | 14,747 | no | 2 |
| Kenyan flag | Qwen 4 | no | no | no | 324 s | 16,384 | yes | 0 |
| Pelican on a bicycle | Qwen 3.6 | yes | yes | yes | 58 s | 3,974 | no | 3 |
| Pelican on a bicycle | Qwen 4 | yes | yes | yes | 68 s | 3,446 | no | 3 |
| Bar chart | Qwen 3.6 | yes | yes | yes | 41 s | 2,737 | no | 3 |
| Bar chart | Qwen 4 | yes | yes | yes | 63 s | 3,170 | no | 3 |
| Matatu | Qwen 3.6 | no | no | no | 108 s | 7,742 | no | 0 |
| Matatu | Qwen 4 | no | no | no | 346 s | 16,384 | yes | 0 |
| Logo badge with text | Qwen 3.6 | yes | yes | yes | 40 s | 2,882 | no | 2 |
| Logo badge with text | Qwen 4 | yes | yes | yes | 115 s | 5,325 | no | 3 |
| Analog clock at 3:45 | Qwen 3.6 | yes | yes | yes | 79 s | 5,569 | no | 1 |
| Analog clock at 3:45 | Qwen 4 | yes | yes | yes | 110 s | 5,170 | no | 3 |
| Detailed savanna scene | Qwen 3.6 | yes | yes | yes | 135 s | 9,753 | no | 2 |
| Detailed savanna scene | Qwen 4 | yes | yes | yes | 159 s | 7,514 | no | 3 |

Charts: `charts/svg_scores.png` (score per prompt), `charts/svg_time.png` (seconds), `charts/svg_tokens.png` (tokens). Side-by-side grids: `charts/svg_<prompt>.png` (one per prompt) and `charts/svg_overview.png` (all 8).

Totals (OBSERVED, from the table):
- Qwen 3.6: 16 of 24 points. 7 of 8 drawings valid and rendered. 0 token-limit hits. 631 s and 48,336 tokens for all 8.
- Qwen 4: 18 of 24 points. 6 of 8 drawings valid and rendered. 2 token-limit hits (flag and matatu: it was still thinking at 16,384 tokens, so no drawing at all). 1,200 s and 57,991 tokens for all 8.
- On the 6 prompts where both models produced a drawing: Qwen 3.6 scored 14 of 18 in 363 s and 25,847 tokens; Qwen 4 scored 18 of 18 in 529 s and 25,223 tokens. Qwen 4 took about 1.5 times as long on those six, with a similar number of tokens, so its speed per token was lower.

### What went wrong, in plain words (OBSERVED)
- Qwen 4 never produced a Kenyan flag or a matatu. It kept thinking until the 16,384 limit (324 s and 346 s) and stopped with no answer. When it did finish, its drawings scored 3 out of 3 every time.
- Qwen 3.6 produced a matatu, but the SVG is not valid XML (a duplicate attribute on line 8, column 58), so the browser refused to draw it. It is recorded as a failure and was not repaired.
- Qwen 3.6's other misses, as the blind judge described them: the flag has thick white stripes and a shield without red; the clock shows the wrong time (minute hand at 12 instead of 9); the badge text "Est. 2026" is not readable and the top lettering overlaps; the savanna sun is mostly hidden and the hills are not three clear layers.

### Determinism (OBSERVED)
At temperature 0 the same prompt gave the same text. I spot-checked one prompt, the icon, by running it a second time in the same session for each model: the full raw output and the extracted SVG were identical (same hash) for both Qwen 3.6 (932 tokens) and Qwen 4 (598 tokens). The other 7 prompts were run once and were not repeated, so for them identical reruns are expected but were not checked.

### Blind scoring (OBSERVED process, scores are the reviewer's)
- Reviewer: Codex (`codex exec -m gpt-6.1-sol -s read-only`). Codex was not near its limit, so no Sonnet fallback was needed.
- Blind setup: for each prompt, the two PNG renders were copied to a temporary folder as A and B, with the order randomised per prompt (random seed not fixed). A failed drawing was shown as a grey picture saying no drawing was produced. The judge saw only the two images, the brief, the checklist and the 0 to 3 scale. Model names were never given.
- The key (which label was which model) and the raw replies are kept outside the suite when scoring ran; the key is included here as `svg_blind_key/svg_key.json`. They were read only after all 8 prompts were scored.
- I did not set or change any score. The scores in the table are the judge's, mapped back through the key; the judge's one-line reason for each is in `results/svg/blind_scores.json`. I looked at the pictures myself and found nothing that contradicts the scores, but this is one judge and one run per prompt.
- Limits: 8 prompts and one run each is a small sample; one model-based judge can be wrong on borderline 2 versus 3 calls (HYPOTHESIS). The failed drawings count as 0, which is the main reason Qwen 4's total is not far above Qwen 3.6's.

### Files
- `svg/prompts.json`, `svg/rubric.json`: prompts and rubric.
- `svg_gen.py` (generation), `svg_render.py` (checks and PNG render, runs with `.venv-build`), `svg_post.py` (grids, blind scoring, summary and charts).
- `results/svg/<model>/<prompt>/`: `raw.txt`, `answer.txt`, `drawing.svg`, `render.png`, `meta.json`, `check.json`. `results/svg_rerun/` holds the icon rerun. `results/svg_gen.out` is the generation log (start 18:51:19, end 19:22:48 EAT).

## Agent test

Two parts, both using the models' own chat templates with tool support, run one model at a time with the build test's settings: temperature 0, thinking on, 16,384-token limit per turn, only the text after the closing think tag is used. One run per task (temperature 0 is deterministic, see the determinism note under the SVG test; I did not re-run the agent tasks to prove it, HYPOTHESIS for this part). The whole agent run took about 11 minutes on the Mac (start 19:30:55, end 19:42:09 EAT, both models, including loading).

### How it works (OBSERVED)
- Tool format: both models' own templates support tools, and I checked both render the same format (the tools listed in the system message, calls written as `<tool_call><function=name><parameter=arg>value</parameter></function></tool_call>`, results returned as tool messages). So no fixed fallback format was needed. One parser and one schema validator are used for both models. No new installs: the harness is standard-library Python.
- 9 tools with real JSON schemas: calculator, mpesa_transactions, mpesa_balance, calendar_list, book_slot, get_exchange_rate, list_files, read_file, write_file. Backends are simulated and deterministic (made-up M-Pesa ledger of 16 rows, a fixed calendar, a fixed rate table). Files live in a temp folder per task with path escapes refused.
- A tool call is "invalid" if the tool is unknown, an argument is missing, unknown, the wrong type, not in the allowed list, not a real date or time, repeated, or the call block cannot be parsed. An invalid call gets an error message back and the model can try again.
- A task ends when the model answers without a tool call, hits 10 turns, hits the token limit while thinking, or repeats the same call with the same result 3 times (counted as a loop).
- Part A: 9 single-agent tasks (calculator, ledger queries, calendar lookup and booking, file read and write, currency conversion, a missing file to recover from, a booking conflict to work around). A task passes only if the end state and the final answer are correct (checked by code, not by a model) and the tools the prompt asked for were really used.
- Part B: a planner, worker and reviewer, all played by the same model, on 3 tasks. The planner (no tools) writes a JSON plan, the worker runs the plan with tools and answers in JSON, the reviewer (no tools) reads the log and answers approve or revise, with one revision round allowed. Three handoffs are checked per round: plan is valid JSON, worker answer is valid JSON, reviewer verdict is valid JSON. "Correct end state" is the code check. "Strict success" also needs valid handoffs and a reviewer approval.

### Hashes (OBSERVED)
- sha256 of `agent_tasks.py` (tasks and checkers, written before the run): `0f1746acd5ea74afe5ca2a42179b386ce4e6acb67c6c3cb887d76d84f2666b07`
- `agent_lib.py` (tools, backends, parser, loop): `bf0e6126a1b61afe0b37c1cf107cdcd8dea78d928bd80ab0db8d80c856af584f`
- `agent_run.py` (runner and workflow): `555f6093789d6ae656659300b6987a8caab5ffa2762bd01d23ef80119d543777`
- `agent_selftest.py` (34 checks of the checkers, parser, validator and a scripted fake-model run, all pass): `8e90adcf281d10a596c36337ac62ea0f6d94144d3f58f24bd6ecd47557498d77`
- Every result file carries the harness fingerprint `ad66ffd2bd947f09` (one value across all 24 files, so nothing was mixed from another version).
- First 16 characters of the sha256 of each task prompt: calc_percent fba5fddcb355690c, calc_margin bcaebec6906f84fc, mpesa_sent_total 201f029db765ee44, calendar_first_hour 84b42441660853a4, file_category_total 8f680814088f325a, fx_airtime c1c086709935bc92, missing_file_recover 2d0951f89626aae5, book_with_conflict e3b54afe9af5afc4, ledger_whole_range 8d57bf05052e30aa, wf_region_totals ea2c6dd9b81794d7, wf_income_review 171a82509ca37209, wf_invoice_kes e4e00a4a38fe90f2.

### Results, part A: single tasks (OBSERVED)
| Task | Model | Passed | Turns | Tool calls | Invalid calls | Tokens | Time |
|---|---|---|---|---|---|---|---|
| calc_percent | Qwen 3.6 | yes | 2 | 1 | 0 | 250 | 4.0 s |
| calc_percent | Qwen 4 | yes | 2 | 1 | 0 | 146 | 8.4 s |
| calc_margin | Qwen 3.6 | yes | 3 | 2 | 0 | 1,105 | 12.1 s |
| calc_margin | Qwen 4 | yes | 3 | 4 | 0 | 379 | 8.9 s |
| mpesa_sent_total | Qwen 3.6 | yes | 2 | 1 | 0 | 587 | 6.7 s |
| mpesa_sent_total | Qwen 4 | yes | 3 | 2 | 0 | 442 | 10.4 s |
| calendar_first_hour | Qwen 3.6 | yes | 3 | 2 | 0 | 629 | 7.6 s |
| calendar_first_hour | Qwen 4 | yes | 3 | 2 | 0 | 502 | 11.1 s |
| file_category_total | Qwen 3.6 | yes | 4 | 3 | 0 | 619 | 8.0 s |
| file_category_total | Qwen 4 | yes | 4 | 3 | 0 | 420 | 10.5 s |
| fx_airtime | Qwen 3.6 | yes | 4 | 3 | 0 | 463 | 6.8 s |
| fx_airtime | Qwen 4 | yes | 3 | 4 | 0 | 550 | 11.9 s |
| missing_file_recover | Qwen 3.6 | yes | 3 | 2 | 0 | 248 | 4.0 s |
| missing_file_recover | Qwen 4 | yes | 3 | 2 | 0 | 178 | 5.3 s |
| book_with_conflict | Qwen 3.6 | yes | 3 | 2 | 0 | 608 | 7.6 s |
| book_with_conflict | Qwen 4 | yes | 3 | 2 | 0 | 282 | 7.2 s |
| ledger_whole_range | Qwen 3.6 | yes | 2 | 1 | 0 | 605 | 7.1 s |
| ledger_whole_range | Qwen 4 | yes | 2 | 1 | 0 | 413 | 8.6 s |

- Qwen 3.6: 9 of 9 passed, 26 turns, 17 tool calls, 0 invalid calls, 0 loops, 5,114 tokens, 64 s in total (median 7.1 s per task).
- Qwen 4: 9 of 9 passed, 26 turns, 21 tool calls, 0 invalid calls, 0 loops, 3,312 tokens, 82 s in total (median 8.9 s per task).
- Both models called the tools correctly every time, recovered from the missing file, and worked around the booking conflict. Qwen 4 made more calculator calls (it split sums into small steps, for example adding up the sent amounts with the calculator instead of in its head) and used fewer tokens in total.

### Results, part B: planner, worker, reviewer (OBSERVED)
| Workflow | Model | Correct end state | Strict success | Handoffs OK | Model turns | Revisions | Tokens | Time | Notes |
|---|---|---|---|---|---|---|---|---|---|
| wf_region_totals | Qwen 3.6 | yes | no | 2 of 3 | 5 | 0 | 17,464 | 254 s | planner hit the token limit, empty plan |
| wf_region_totals | Qwen 4 | yes | yes | 3 of 3 | 9 | 0 | 1,612 | 36 s | - |
| wf_income_review | Qwen 3.6 | yes | no | 2 of 3 | 7 | 0 | 3,070 | 46 s | worker answered in plain text, not the JSON form |
| wf_income_review | Qwen 4 | yes | yes | 3 of 3 | 5 | 0 | 1,767 | 38 s | - |
| wf_invoice_kes | Qwen 3.6 | yes | yes | 3 of 3 | 8 | 0 | 6,224 | 89 s | - |
| wf_invoice_kes | Qwen 4 | yes | yes | 3 of 3 | 9 | 0 | 1,240 | 32 s | - |


- Qwen 3.6: all 3 workflows ended in the correct state, but only 1 was strict success. Handoffs OK: 7 of 9. Two handoffs failed: on the region totals task the planner thought until the 16,384 limit and gave no plan (the worker still did the job from the task text alone), and on the income task the worker finished the job but answered in plain text instead of the JSON form the reviewer was promised.
- Qwen 4: 3 of 3 correct and 3 of 3 strict, 9 of 9 handoffs OK.
- Neither model needed a revision, looped, made an invalid call or derailed. The reviewer approved all 6 runs, and all 6 end states were correct, so there was nothing to catch. This does not show that the reviewer can detect errors.
- Totals: Qwen 3.6 389 s and 26,758 tokens (254 s of it was the whole region-totals workflow; the runaway planner turn itself took 237 s); Qwen 4 106 s and 4,619 tokens.

### What this does and does not show
- OBSERVED: on these 12 tasks both models handle native tool calling cleanly, with no invalid calls. The only separating results are in the workflow: Qwen 3.6 had one planner that never finished thinking and one worker that broke the JSON answer format.
- HYPOTHESIS: the tasks are too easy to separate the models on single-agent tool use (both are at 9 of 9), so this is a ceiling effect. Harder tasks (more tools, ambiguous requests, errors mid-way, longer plans) would be needed to see real differences. With one run per task, the workflow gap (1 versus 3 strict successes) rests on 3 tasks and should not be over-read.
- Known limits of the checkers: they look at the end state and whether the required numbers or times appear in the answer. They do not read the meaning of a sentence, so a wrong claim that also contains the right number would pass. A stored note string for the margin task still says "20.7 to 20.74"; the code accepts 20.68 to 20.78 (label only, no effect on results).

### Review of the harness (OBSERVED)
- Codex (read-only, `gpt-6.1-sol`) reviewed the harness twice before the run: `review/codex_agent_review.txt` (10 findings) and `review/codex_agent_review2.txt` (after fixes). All expected answers in the checkers were recomputed and found correct. I fixed everything it raised in the first round and the second-round items listed (full tool results to the reviewer, truncated output never counts as an answer, stricter number and time matching, unparsed text inside a call rejected, reviewer feedback field required, required tools must be used, resume fingerprint). I did not run a third review of the final code; the self-test (34 checks) passed instead.

### Chart and files
- `charts/agent_test.png`: tasks completed per group and total time, same palette.
- `agent_lib.py`, `agent_tasks.py`, `agent_run.py`, `agent_selftest.py`, `agent_summary.py`; `results/agent/<model>/{single,workflow}/<task>.json` (full transcripts, raw output, sandbox end state), `results/agent/agent_summary.json`, `results/agent_run.out` (log).
