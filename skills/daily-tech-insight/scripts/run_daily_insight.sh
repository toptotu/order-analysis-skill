#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

TOPICS_FILE="${SKILL_ROOT}/config/topics.txt"
OUTPUT_ROOT="${SKILL_ROOT}/.output"
LOOKBACK_DAYS=1
MAX_NEWS=10
MAX_PAPERS=5
GENERATE_REPORT=1

usage() {
  cat <<'EOF'
Usage:
  bash scripts/run_daily_insight.sh [options]

Options:
  --topics-file <path>   Topics config file (default: config/topics.txt)
  --output-root <path>   Output root directory (default: .output)
  --days <int>           Lookback days (default: 1)
  --max-news <int>       Max news per source/topic (default: 10)
  --max-papers <int>     Max papers per topic (default: 5)
  --skip-report          Only collect raw data, skip markdown generation
  -h, --help             Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --topics-file)
      TOPICS_FILE="$2"
      shift 2
      ;;
    --output-root)
      OUTPUT_ROOT="$2"
      shift 2
      ;;
    --days)
      LOOKBACK_DAYS="$2"
      shift 2
      ;;
    --max-news)
      MAX_NEWS="$2"
      shift 2
      ;;
    --max-papers)
      MAX_PAPERS="$2"
      shift 2
      ;;
    --skip-report)
      GENERATE_REPORT=0
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ ! -f "${TOPICS_FILE}" ]]; then
  echo "Topics file does not exist: ${TOPICS_FILE}" >&2
  exit 1
fi

mkdir -p "${OUTPUT_ROOT}"
RUN_ID="$(date +%Y%m%d-%H%M%S)"
OUTPUT_DIR="${OUTPUT_ROOT}/${RUN_ID}"
mkdir -p "${OUTPUT_DIR}"

RAW_JSON="${OUTPUT_DIR}/insight_raw.json"
META_JSON="${OUTPUT_DIR}/run_meta.json"
REPORT_MD="${OUTPUT_DIR}/daily_insight_report.md"
BRIEF_MD="${OUTPUT_DIR}/executive_brief.md"
TREND_LOG="${OUTPUT_ROOT}/trend_log.md"

python3 "${SCRIPT_DIR}/fetch_tech_insights.py" \
  --topics-file "${TOPICS_FILE}" \
  --output "${RAW_JSON}" \
  --days "${LOOKBACK_DAYS}" \
  --max-news "${MAX_NEWS}" \
  --max-papers "${MAX_PAPERS}"

if [[ "${GENERATE_REPORT}" -eq 1 ]]; then
  python3 "${SCRIPT_DIR}/generate_insight_report.py" \
    --input "${RAW_JSON}" \
    --report "${REPORT_MD}" \
    --brief "${BRIEF_MD}" \
    --trend-log "${TREND_LOG}"
fi

cat > "${META_JSON}" <<EOF
{
  "run_id": "${RUN_ID}",
  "generated_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "topics_file": "${TOPICS_FILE}",
  "lookback_days": ${LOOKBACK_DAYS},
  "max_news": ${MAX_NEWS},
  "max_papers": ${MAX_PAPERS},
  "raw_json": "${RAW_JSON}",
  "report_generated": ${GENERATE_REPORT},
  "daily_report_md": "${REPORT_MD}",
  "executive_brief_md": "${BRIEF_MD}",
  "trend_log_md": "${TREND_LOG}"
}
EOF

echo "${OUTPUT_DIR}"
