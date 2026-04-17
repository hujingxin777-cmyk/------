#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"

ENV_FILE="demo/code/.env"
RUNNER="python3 demo/code/run_experiment.py"
OUTPUT_BASE="demo/code/outputs"
ARCHIVE_BASE="demo/data/supplements"

mkdir -p "$ARCHIVE_BASE"

run_family() {
  local family="$1"
  local label="$2"
  local archive_dir="$ARCHIVE_BASE/$family"
  local extra_flags=("${@:3}")

  echo ""
  echo "========================================"
  echo "开始运行: $label ($family)"
  echo "轮次设置: repeats=20"
  echo "输出目录: $archive_dir"
  echo "========================================"

  rm -rf "$archive_dir"
  mkdir -p "$archive_dir"/{results,figures,export_bundle,plan,logs}

  $RUNNER --env-file "$ENV_FILE" --family "$family" --repeats 20 "${extra_flags[@]}" all \
    | tee "$archive_dir/logs/run.log"

  if [ -d "$OUTPUT_BASE/results" ]; then
    cp -f "$OUTPUT_BASE"/results/* "$archive_dir/results/" 2>/dev/null || true
  fi
  if [ -d "$OUTPUT_BASE/figures" ]; then
    cp -f "$OUTPUT_BASE"/figures/* "$archive_dir/figures/" 2>/dev/null || true
  fi
  if [ -d "$OUTPUT_BASE/export_bundle" ]; then
    cp -f "$OUTPUT_BASE"/export_bundle/* "$archive_dir/export_bundle/" 2>/dev/null || true
  fi
  if [ -d "$OUTPUT_BASE/plan" ]; then
    cp -f "$OUTPUT_BASE"/plan/* "$archive_dir/plan/" 2>/dev/null || true
  fi

  echo "已归档: $archive_dir"
}

run_family "persona_supplement" "A实验：个性异质性" --enable-persona
run_family "atmosphere_supplement" "B实验：聊天氛围" --enable-atmosphere
run_family "combined_supplement" "混合实验：个性 × 聊天气氛" --enable-persona --enable-atmosphere --enable-combined

echo ""
echo "全部补充实验已完成。"
