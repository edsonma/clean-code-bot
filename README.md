# Clean Code Bot

A CLI tool that analyses source code for **SOLID principle** violations and
produces an optimised version using **Chain of Thought (COT)** prompting against
the [Groq Cloud](https://console.groq.com/) API.

## Project Structure

```
clean-code-bot/
├── app/
│   ├── __init__.py
│   ├── cli.py                        # Click CLI commands
│   ├── clients/
│   │   ├── __init__.py
│   │   └── groq_client.py            # Groq API wrapper
│   ├── prompts/
│   │   ├── __init__.py
│   │   └── solid_cot.py              # COT prompt template
│   └── services/
│       ├── __init__.py
│       ├── code_optimizer.py          # Orchestration
│       ├── input_sanitizer.py         # Prompt injection defense
│       ├── output_writer.py           # Timestamped file output
│       └── response_parser.py         # LLM response parsing
├── config/
│   ├── __init__.py
│   └── settings.py                    # Centralised configuration
├── examples/                          # Per-file output folders
│   ├── billable_processor/            #   Ruby sample run
│   └── order_processing/              #   Python sample run
├── tests/                             # pytest suite
├── .env.example
├── main.py                            # Entry point
└── requirements.txt
```

## Prerequisites

- Python 3.10+
- A free [Groq Cloud](https://console.groq.com/) account and API key

## Setup

```bash
# 1. Clone the repo
git clone <repo-url> && cd clean-code-bot

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate   # macOS / Linux
# venv\Scripts\activate    # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure your API key
cp .env.example .env
# Edit .env and replace the placeholder with your real key
```

## Running the App

Make sure the virtual environment is activated and your `.env` file is
configured before running any command:

```bash
source venv/bin/activate   # macOS / Linux
# venv\Scripts\activate    # Windows
```

### Global options

```
python main.py [OPTIONS] COMMAND [ARGS]
```


| Option      | Description                       |
| ----------- | --------------------------------- |
| `--version` | Print the app version and exit.   |
| `--help`    | Show the top-level help and exit. |


### The `optimize` command

```
python main.py optimize [OPTIONS] FILE
```

`FILE` *(required)* — path to the source code file you want to analyse. It
must exist on disk and can be written in any language (Python, JavaScript,
Java, Go, etc.).

#### Options


| Flag / Option  | Short | Type   | Default                                         | Description                                                                                        |
| -------------- | ----- | ------ | ----------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| `--output DIR` | `-o`  | dir    | `examples/<stem>/`                              | Custom destination folder for results. Parent directories are created automatically.               |
| `--model TEXT` | `-m`  | string | `llama-3.3-70b-versatile` (or `GROQ_MODEL` env) | Groq model identifier to use for this run.                                                         |
| `--verbose`    | `-v`  | flag   | off                                             | Print the full step-by-step Chain of Thought analysis to the console in addition to writing files. |
| `--help`       |       |        |                                                 | Show the `optimize` command help and exit.                                                         |


#### Usage examples

```bash
# 1. Basic — output goes to examples/order_processing/
python main.py optimize examples/order_processing/order_processing.py

# 2. Custom output folder
python main.py optimize src/app.py --output out/app
python main.py optimize src/app.py -o out/app   # short form

# 3. Choose a different Groq model for this run
python main.py optimize app.py --model llama-3.1-8b-instant

# 4. Verbose mode — see the full COT reasoning in your terminal
python main.py optimize examples/order_processing/order_processing.py --verbose

# 5. Combine multiple options
python main.py optimize src/handler.py -o output/handler -m llama-3.3-70b-versatile --verbose

# 6. View help
python main.py --help
python main.py optimize --help
```

### Output folder structure

Each processed file gets its own folder.  Output files are **timestamped**
so successive runs accumulate without overwriting previous results:

```
examples/<stem>/
├── <stem>.<ext>                           # original source (copied once)
├── <stem>-solid_20260410_231822.<ext>     # optimised code (run 1)
├── ANALYSIS_20260410_231822.md            # SOLID report   (run 1)
├── <stem>-solid_20260410_234500.<ext>     # optimised code (run 2)
└── ANALYSIS_20260410_234500.md            # SOLID report   (run 2)
```


| Input                 | Output folder                | Example output files                                                       |
| --------------------- | ---------------------------- | -------------------------------------------------------------------------- |
| `order_processing.py` | `examples/order_processing/` | `order_processing-solid_20260410_231822.py`, `ANALYSIS_20260410_231822.md` |
| `src/app.js`          | `examples/app/`              | `app-solid_20260410_232015.js`, `ANALYSIS_20260410_232015.md`              |


When `--output` is provided, it replaces the default `examples/<stem>/` folder.
Missing parent directories are created automatically.

### What is inside `ANALYSIS.md`?

The analysis report documents every SOLID principle with:

- **Offending code** — the exact snippet that violates the principle.
- **Why it violates** — a clear explanation of the issue.
- **Suggestion** — a concrete refactoring to fix it.
- **Docstring change** — the new or updated docstring showing what the
refactored part now does and which SOLID principle drove the design.

## How It Works

1. The CLI reads the input source file.
2. A **Chain of Thought** prompt template walks the LLM through each SOLID
  principle one at a time (SRP, OCP, LSP, ISP, DIP).
3. For each principle, the LLM documents every violation it finds with:
  the offending code snippet, an explanation, a refactoring suggestion, and
   the docstring change that describes the fix.
4. The prompt is sent to **Groq Cloud** (default model:
  `llama-3.3-70b-versatile`).
5. Three artefacts are written into the output folder:
  - The original source file (copied for reference).
  - The refactored `-solid` file with full docstrings.
  - An `ANALYSIS.md` report with all violations and suggestions.
6. With `--verbose`, the full step-by-step analysis is also printed to the
  console inside a highlighted panel.

## Examples

The `examples/order_processing/` folder contains a ready-made sample run:

```
examples/order_processing/
├── order_processing.py                         # before — monolithic class
├── order_processing-solid_20260410_232412.py   # after — SOLID-compliant refactoring
└── ANALYSIS_20260410_232412.md                 # full SOLID analysis report
```

- **Before:** `order_processing.py` — a single class that handles validation,
pricing, persistence, and notifications.
- **After:** `order_processing-solid.py` — the same logic refactored into
focused, composable classes with dependency injection.
- **Report:** `ANALYSIS.md` — documents each violation, why it offends a
principle, a suggestion, and the docstring change.

You can regenerate the entire folder at any time:

```bash
python main.py optimize examples/order_processing/order_processing.py
```

## Environment Variables

These can be set in your `.env` file (see `.env.example`) or exported in your
shell. CLI flags (`--model`) take precedence over environment variables.


| Variable       | Required | Default                   | Description                                        |
| -------------- | -------- | ------------------------- | -------------------------------------------------- |
| `GROQ_API_KEY` | Yes      | —                         | Your Groq Cloud API key (starts with `gsk_`).      |
| `GROQ_MODEL`   | No       | `llama-3.3-70b-versatile` | Default model when `--model` is not passed.        |
| `MAX_TOKENS`   | No       | `4096`                    | Maximum number of tokens in the LLM response.      |
| `TEMPERATURE`  | No       | `0.2`                     | Sampling temperature (lower = more deterministic). |


## License

[GNU General Public License v3](LICENSE)