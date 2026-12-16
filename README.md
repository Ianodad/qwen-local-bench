# qwen-local-bench

A local benchmark that compares two open models, **Qwen 4 35B-A3B (4-bit)** and **Qwen 3.6 35B-A3B (4-bit)** (MLX versions), on one MacBook. It runs four tests: a 42-question quiz with speed and memory measurements, three small build projects, 8 SVG drawings and an agent test with tool use.

Blog post: "Qwen 4 35B-A3B vs Qwen 3.6 35B-A3B (4-bit) on My MacBook: Four Tests, and No Model Won Them All". [BLOG LINK, pending publication]

## What was tested

| Test | What it does | Scripts |
|---|---|---|
| Speed, load and quiz | Load time, reading and writing speed, time to first generated token, MLX memory, and 42 auto-checked questions in 5 categories (math, coding, format-following, summaries, Kenyan and general knowledge) | `bench.py`, `run_all.sh`, `aggregate.py`, `items.py`, `selftest.py`, `rescore.py`, `charts.py` |
| Builds | Each model writes a to-do web app, a notes REST API and an M-Pesa SMS parser, 3 runs each. Hidden tests grade the code exactly as written | `build_gen.py`, `build_check.py`, `build_charts.py`, prompts and tests in `build/` |
| Drawings | Each model draws 8 pictures as SVG code, one run per prompt. A blind judge (Codex, model names hidden) scored each drawing from 0 to 3 | `svg_gen.py`, `svg_render.py`, `svg_post.py`, prompts and rubric in `svg/` |
| Agent | 9 single tasks where the model uses tools, and 3 planner, worker and reviewer workflows | `agent_run.py`, `agent_lib.py`, `agent_tasks.py`, `agent_selftest.py`, `agent_summary.py` |

Settings: temperature 0 and thinking on (the default for both models). Token limits count thinking and the final answer together: 8,192 for the quiz, 16,384 per answer for builds and drawings, and 16,384 per turn for the agent test.

Models, by their Hugging Face IDs:

- Qwen 3.6 35B-A3B (4-bit): [lmstudio-community/Qwen3.6-35B-A3B-MLX-4bit](https://huggingface.co/lmstudio-community/Qwen3.6-35B-A3B-MLX-4bit)
- Qwen 4 35B-A3B (4-bit): [mlx-community/Qwen4-35B-A3B-4bit](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit)

The model weights are not included. Download them yourself.

## Hardware and software

- Apple M5 Pro MacBook, 64 GB memory, macOS 26.6.2
- Python 3.12.13, MLX 0.32.5, transformers 5.26.0
- mlx-lm 0.1.dev1008+g9e1accb77, a pinned fork (jundot/mlx-lm, commit 9e1accb), because the released mlx-lm could not load Qwen 4 35B-A3B (4-bit)
- Run on 9 Dec 2026

The recorded model fingerprints are in `results/summary.json` (`sha256_config.json` and `sha256_model.safetensors.index.json`). The exact Hugging Face revision that was downloaded was not recorded.

## Headline results

| Test | Qwen 3.6 35B-A3B (4-bit) | Qwen 4 35B-A3B (4-bit) |
|---|---|---|
| Writing speed, short question | about 102 tokens/s | about 63 tokens/s |
| Quiz score | 38 of 42 | 42 of 42 |
| Quiz time | 16.5 minutes | 2.2 minutes |
| Builds: to-do app / notes API | 11 of 11 / 13 of 13 | 11 of 11 / 13 of 13 |
| Builds: M-Pesa SMS parser | 7 of 15 | no answer (hit the token limit) |
| Drawings, blind judge score | 16 of 24 | 18 of 24 (no drawing for 2 of 8) |
| Agent: single tasks | 9 of 9 | 9 of 9 |
| Agent: workflows, correct result | 3 of 3 | 3 of 3 |
| Agent: workflows, strict (handoffs in the right form) | 1 of 3 | 3 of 3 |
| MLX memory, weights alone / peak | 19.5 GB / 21.5 GB | 32.2 GB / 34.3 GB |
| Load time, median | 1.3 s | 5.5 s |

No model won every test. Memory and disk figures use decimal GB (1 GB = 1,000,000,000 bytes). The full write-up is in [RESULTS.md](RESULTS.md), and the charts are in `charts/`.

Limits worth knowing:

- The samples are small: 42 quiz questions, 3 build projects, 8 drawings and 3 workflows.
- Some quiz and agent checkers look for key facts, numbers or end states, not the full meaning of an answer.
- The clock drawing prompt used in this run said the hour hand is "a quarter of the way between 3 and 4", which contradicts 3:45. `svg/prompts.as-run.json` is the prompt as it was run. `svg/prompts.json` has the corrected wording for future runs. Scores were not changed.
- Qwen 4 35B-A3B (4-bit)'s first M-Pesa build run overlapped a period when the Mac was asleep. Its recorded time is kept as recorded.

## How to run

1. Install the pinned mlx-lm fork, for example with uv:

       uv tool install "mlx-lm @ git+https://github.com/jundot/mlx-lm@9e1accb"

2. Download both models into `~/.lmstudio/models/` (or edit the paths in `run_all.sh`).
3. Make sure LM Studio has no model loaded.

Speed, load and quiz, from the repo folder:

    ~/.local/share/uv/tools/mlx-lm/bin/python selftest.py    # checks the answer keys and scoring
    ./run_all.sh                                              # both models, about 24 minutes on the M5 Pro
    ~/.local/share/uv/tools/mlx-lm/bin/python aggregate.py   # results/summary.json and per-question files
    python3 charts.py                                         # charts, needs matplotlib

Set `PY=/path/to/python` to use another Python. `QB_LONG_RECORDS` changes the long prompt length.

Builds, drawings and agent test, for each model:

    PY=~/.local/share/uv/tools/mlx-lm/bin/python
    "$PY" build_gen.py --model <model folder> --name <model name>
    .venv-build/bin/python build_check.py
    python3 build_charts.py
    "$PY" svg_gen.py --model <model folder> --name <model name>
    .venv-build/bin/python svg_render.py
    python3 svg_post.py grids
    python3 svg_post.py summary
    "$PY" agent_selftest.py
    "$PY" agent_run.py --model <model folder> --name <model name>
    python3 agent_summary.py

The build checks and the drawing renderer use a separate environment, `.venv-build`, with Playwright and Chromium plus pytest and FastAPI (the notes API tests use its TestClient). Set `PLAYWRIGHT_BROWSERS_PATH` to the folder where Playwright keeps Chromium. `python3 svg_post.py blind` re-runs the blind judging and needs the Codex CLI (set `CODEX_BIN` if it is not on your PATH).

Use the root `build_gen.py` and `build_check.py`. They read the prompts and tests in `build/`.

To re-score the saved quiz outputs after a checker change, without loading a model:

    python3 rescore.py

## Files

- `results/`: raw JSON for every run, including every raw model output, plus logs and summaries.
- `charts/`: PNG charts.
- `svg_blind_key/`: the A/B to model mapping used for the blind drawing scores.
- `RESULTS.md`: the results explained in plain words.

## Licence

MIT. See [LICENSE](LICENSE).
