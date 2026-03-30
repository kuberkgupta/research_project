# CLAUDE.md

## Project Overview

This is a **Veterinary Radiology AI Classification Research Project** that uses OpenAI's GPT-4o-mini to automate radiological condition classification for animals. The script reads veterinary radiology reports (findings and conclusions) from Excel spreadsheets, sends them to the LLM for Normal/Abnormal classification, and generates confusion matrices against manually-scored ground truth data.

### Supported Classifications

| Animal  | Body Region | Conditions Count |
|---------|-------------|-----------------|
| Canine  | Thorax      | 21 conditions (pneumonia, cardiomegaly, pleural effusion, etc.) |
| Canine  | Abdomen     | 10 conditions (gastritis, ascites, pancreatitis, etc.) |
| Feline  | Thorax      | 21 conditions (similar to canine with Fe_Alveolar instead of vhs_v2) |

## Repository Structure

```
research_project/
├── Research_Project.py              # Main script (LLM calls + confusion matrix)
├── Canine_Thorax_Prompt.txt         # Prompt template for canine thorax classification
├── Canine_Abdomen_Prompt.txt        # Prompt template for canine abdomen classification
├── Feline_Thorax_Prompt.txt         # Prompt template for feline thorax classification
├── Canine_Thorax_Kuber_LLM.xlsx     # Canine thorax input data (findings/conclusions)
├── Canine_Thorax_Kuber_Scoring.xlsx # Canine thorax ground truth (manual scores)
├── canine_Abdomen_Kuber_LLM.xlsx    # Canine abdomen input data
├── canine_Abdomen_Kuber_Scoring.xlsx# Canine abdomen ground truth
├── feline_thorax_Kuber_Scoring_LLM.xlsx  # Feline thorax input data
├── feline_thorax_Kuber_Scoring.xlsx      # Feline thorax ground truth
└── CLAUDE.md                        # This file
```

## How the Script Works

1. **Read input data** — Loads an Excel file containing radiologist findings and conclusions per case
2. **Build prompt** — Reads the appropriate prompt template (`.txt` file) and appends findings/conclusions
3. **LLM classification** — Sends each case to `gpt-4o-mini` (temperature=0, max_tokens=200) for Normal/Abnormal classification
4. **Parse output** — LLM returns pipe-delimited format: `condition|Normal|condition|Abnormal|...`
5. **Save LLM results** — Writes classified output to an Excel file
6. **Confusion matrix** — Merges LLM predictions with manually-scored ground truth, computes TP/TN/FP/FN, sensitivity, and specificity per condition
7. **Export metrics** — Saves confusion matrix results to Excel

## Dependencies

- `pandas` — DataFrame operations and Excel I/O
- `numpy` — Numerical operations
- `torch` — Imported but currently unused
- `openai` — OpenAI API client (GPT-4o-mini)
- `scikit-learn` — `confusion_matrix` from `sklearn.metrics`
- `tqdm` — Progress bars (imported but not actively used in loop)
- `openpyxl` — Excel engine (implicit dependency of pandas)

**No `requirements.txt` or `pyproject.toml` exists yet.** Install manually:
```bash
pip install pandas numpy torch openai scikit-learn tqdm openpyxl
```

## Configuration

- **API Key**: Stored in an external JSON config file (e.g., `chatgpt_config.json`). The key is read via `config.get("discover")`.
- **File Paths**: Currently hardcoded as Windows absolute paths in `Research_Project.py` (lines 21–26). These must be updated for your environment before running.

## Running the Script

```bash
python Research_Project.py
```

**Prerequisites:**
1. Update the six file path variables at the top of `Research_Project.py` (lines 21–26) to match your local environment
2. Ensure your OpenAI API key JSON file exists at the specified path
3. Input Excel files must contain columns: `CaseID`, `Findings (original radiologist report)`, `Conclusions (original radiologist report)`

## Key Conventions

### Code Style
- Python single-file script (no package structure)
- Only one helper function (`read_config()`); rest is imperative top-level code
- Variable naming is mixed: mostly `snake_case` with some `PascalCase` (e.g., `System_Prompt`, `Confusion_matrix_df`, `Prompt`)
- File path variables use `snake_case`

### LLM Output Format
The LLM returns a pipe-delimited string with alternating condition names and classifications:
```
condition_1|Normal|condition_2|Abnormal|condition_3|Normal|...
```
Parsed by splitting on `|` and indexing at `i * 2 + 1` for each condition.

### Data Flow
```
Input Excel → LLM Classification → Output Excel → Merge with Ground Truth → Confusion Matrix Excel
```

### Prompt Templates
- Each `.txt` file defines classification rules, condition lists, and output format examples
- Prompts enforce: no explanations, strict Normal/Abnormal output, pipe-delimited format
- The `diseased_lungs` condition has a special rule: marked Abnormal if any lung condition is Abnormal

## What's Not Yet Set Up

- No `requirements.txt` or `pyproject.toml`
- No tests or test framework
- No linting/formatting configuration
- No CI/CD pipeline
- No `.gitignore` (Excel outputs and API key files should be excluded)
- File paths are hardcoded (not configurable via CLI args or env vars)
- No logging (uses `print()` for LLM output verification)

## Guidelines for AI Assistants

- **Do not commit API keys or credentials** — the `chatgpt_config.json` file should never be checked in
- **Preserve the pipe-delimited output format** — downstream parsing depends on exact `condition|classification` alternating structure
- **Keep prompt templates in sync** — if conditions are added/removed in Excel files, update the corresponding `.txt` prompt template and vice versa
- **Test with small datasets first** — each row triggers an API call; large datasets incur cost and time
- **Be cautious with Excel files** — they contain research data; do not overwrite input/scoring files
- **Respect the condition ordering** — LLM output must match the order specified in the prompt template for correct confusion matrix alignment
