# Model Bench Kit

A small, dependency-free Python command-line tool for reproducible evaluation of short-form AI answers. Compare model outputs using the same dataset and explicit grading rules rather than mixing scores from unrelated experiments.

## Features

- Exact text, numeric tolerance, and abstention-control scoring.
- Offline evaluation of JSONL predictions or opt-in inference with a local Ollama server.
- Answerable-question accuracy counts wrong answers, abstentions, and execution errors in the denominator.
- Separate abstention-control accuracy, repeatability, and mean request latency.
- Raw attempt records, dataset SHA-256, and generation settings in a JSON report.
- No third-party Python packages, no telemetry, no API key required for offline mode.

## Quick start

Python 3.10+ is recommended. From the repository folder:

```sh
python bench.py examples/tasks.jsonl --predictions examples/predictions.jsonl --repeats 2 --output report.json
python -m unittest discover -s tests -v
```

On Windows, use `py` instead of `python` if needed. The example predictions are hand-written fixtures, **not measured model results**. The example reports 5/6 answerable attempts correct, 2/2 controls correct and 3/4 tasks with identical outputs across runs. Use a new output filename on subsequent runs.

### Local model evaluation (optional)

Install Ollama separately and start its local server. Use a model you already have installed, for example:

```sh
python bench.py examples/tasks.jsonl --ollama-model YOUR_MODEL_TAG --repeats 2 --output local-report.json
```

Only the question prompt is sent to the inference endpoint, not the reference answer. The default endpoint is localhost; do not change it to an untrusted server. Reports contain raw responses, so keep sensitive datasets and reports private. Repeats use the same seed and temperature zero; this does not guarantee deterministic inference on every backend.

## Dataset format

One JSON object per line, with unique `id`, `prompt`, and `kind`.

- `exact`: requires string `expected`, compared case-sensitively after trimming whitespace.
- `numeric`: requires finite `expected`, with optional nonnegative `abs_tol` and `rel_tol` (default zero). Answer must be a number without explanation or units.
- `abstain`: requires no reference answer; the expected response is exactly `ABSTAIN` after trimming whitespace. Use only for genuinely unanswerable tasks.

Offline predictions contain `id`, `run` (1-based; default 1), and string `answer`. Missing predictions count as execution errors. Duplicate and unexpected prediction keys are rejected.

## Interpretation and limitations

This is an early prototype, not a general reasoning judge or hallucination detector. It cannot establish correctness of explanations, mathematical proofs, equivalent free-form expressions, or citations. It does not assess calibration or certification labels. The included four tasks are a format demonstration, not a representative benchmark. Repeatability measures exact trimmed output agreement, not semantic agreement; a consistently wrong answer can still be repeatable. Model tags can change: record model digests, runtime version, hardware and system settings externally for strict comparisons. The Ollama path is optional and has not been tested against a live server in this release.

To compare models, use the same dataset, repeats, prompt format and controlled environment, then compare the JSON summaries and raw rows. Keep acceptance data separate from development data. Use original or appropriately licensed questions and verify their answer keys independently.

## Contributing

Issues and pull requests are welcome, particularly for additional deterministic graders, dataset validation and reporting. Please include a reproducible example and a test with changes. Do not submit private student data, secrets, or copyrighted datasets without authorization.

MIT license. No affiliation with any AI model provider.
