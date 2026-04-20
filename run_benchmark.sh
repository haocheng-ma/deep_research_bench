#!/bin/bash
# Benchmark runner for deep-research-skill.
# Usage:
#   bash run_benchmark.sh                 # both phases (default)
#   bash run_benchmark.sh --phase race    # RACE only
#   bash run_benchmark.sh --phase fact    # FACT only
#   bash run_benchmark.sh --phase both    # explicit both

set -euo pipefail

# --- Configuration ---
TARGET_MODEL="deep-research-skill"
RAW_DATA_DIR="data/test_data/raw_data"
OUTPUT_DIR="results"
N_TOTAL_PROCESS=10
QUERY_DATA_PATH="data/prompt_data/query.jsonl"
OUTPUT_LOG_FILE="output.log"

# Optional pass-throughs (uncomment to enable)
# LIMIT="--limit 2"
# SKIP_CLEANING="--skip_cleaning"
# ONLY_ZH="--only_zh"
# ONLY_EN="--only_en"
# FORCE="--force"

# --- Phase flag parsing ---
PHASE="both"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --phase)
      PHASE="$2"
      shift 2
      ;;
    *)
      echo "Unknown argument: $1" >&2
      echo "Usage: bash run_benchmark.sh [--phase race|fact|both]" >&2
      exit 2
      ;;
  esac
done

case "$PHASE" in
  race|fact|both) ;;
  *)
    echo "Invalid --phase value: $PHASE (expected race|fact|both)" >&2
    exit 2
    ;;
esac

# --- Log init ---
echo "Starting benchmark (phase=$PHASE, model=$TARGET_MODEL), log: $OUTPUT_LOG_FILE" > "$OUTPUT_LOG_FILE"

# --- Phase 1: RACE ---
if [[ "$PHASE" == "race" || "$PHASE" == "both" ]]; then
  echo "==== Phase 1: Running RACE Evaluation for $TARGET_MODEL ====" | tee -a "$OUTPUT_LOG_FILE"
  RACE_OUTPUT="$OUTPUT_DIR/race/$TARGET_MODEL"
  mkdir -p "$RACE_OUTPUT"

  PYTHON_CMD="python -u deepresearch_bench_race.py \"$TARGET_MODEL\" --raw_data_dir $RAW_DATA_DIR --max_workers $N_TOTAL_PROCESS --query_file $QUERY_DATA_PATH --output_dir $RACE_OUTPUT"
  [[ -n "${LIMIT:-}" ]]         && PYTHON_CMD="$PYTHON_CMD $LIMIT"
  [[ -n "${SKIP_CLEANING:-}" ]] && PYTHON_CMD="$PYTHON_CMD $SKIP_CLEANING"
  [[ -n "${ONLY_ZH:-}" ]]       && PYTHON_CMD="$PYTHON_CMD $ONLY_ZH"
  [[ -n "${ONLY_EN:-}" ]]       && PYTHON_CMD="$PYTHON_CMD $ONLY_EN"
  [[ -n "${FORCE:-}" ]]         && PYTHON_CMD="$PYTHON_CMD $FORCE"

  echo "Executing: $PYTHON_CMD" | tee -a "$OUTPUT_LOG_FILE"
  eval "$PYTHON_CMD" >> "$OUTPUT_LOG_FILE" 2>&1
  echo "==== RACE completed for $TARGET_MODEL ====" | tee -a "$OUTPUT_LOG_FILE"
fi

# --- Phase 2: FACT ---
if [[ "$PHASE" == "fact" || "$PHASE" == "both" ]]; then
  echo "==== Phase 2: Running FACT Evaluation for $TARGET_MODEL ====" | tee -a "$OUTPUT_LOG_FILE"
  CITATION_OUTPUT="$OUTPUT_DIR/fact/$TARGET_MODEL"
  RAW_DATA_PATH="$RAW_DATA_DIR/$TARGET_MODEL.jsonl"
  mkdir -p "$CITATION_OUTPUT"

  echo "Extracting citations" | tee -a "$OUTPUT_LOG_FILE"
  python -u -m utils.extract --raw_data_path "$RAW_DATA_PATH" --output_path "$CITATION_OUTPUT/extracted.jsonl" --query_data_path "$QUERY_DATA_PATH" --n_total_process "$N_TOTAL_PROCESS"

  echo "Deduplicating citations" | tee -a "$OUTPUT_LOG_FILE"
  python -u -m utils.deduplicate --raw_data_path "$CITATION_OUTPUT/extracted.jsonl" --output_path "$CITATION_OUTPUT/deduplicated.jsonl" --query_data_path "$QUERY_DATA_PATH" --n_total_process "$N_TOTAL_PROCESS"

  echo "Scraping webpages" | tee -a "$OUTPUT_LOG_FILE"
  python -u -m utils.scrape --raw_data_path "$CITATION_OUTPUT/deduplicated.jsonl" --output_path "$CITATION_OUTPUT/scraped.jsonl" --n_total_process "$N_TOTAL_PROCESS"

  echo "Validating citations" | tee -a "$OUTPUT_LOG_FILE"
  python -u -m utils.validate --raw_data_path "$CITATION_OUTPUT/scraped.jsonl" --output_path "$CITATION_OUTPUT/validated.jsonl" --query_data_path "$QUERY_DATA_PATH" --n_total_process "$N_TOTAL_PROCESS"

  echo "Collecting statistics" | tee -a "$OUTPUT_LOG_FILE"
  python -u -m utils.stat --input_path "$CITATION_OUTPUT/validated.jsonl" --output_path "$CITATION_OUTPUT/fact_result.txt"

  echo "==== FACT completed for $TARGET_MODEL ====" | tee -a "$OUTPUT_LOG_FILE"
fi

echo "Done (phase=$PHASE). Logs in $OUTPUT_LOG_FILE"
