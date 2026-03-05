#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

RUN_SCRIPT="${SCRIPT_DIR}/run_daily_insight.sh"
TOPICS_FILE="${SKILL_ROOT}/config/topics.txt"
OUTPUT_ROOT="${SKILL_ROOT}/.output"
LOG_FILE="${OUTPUT_ROOT}/cron.log"
TIME_OF_DAY="08:30"
LOOKBACK_DAYS=1
MARKER="# openclaw-daily-tech-insight"
REMOVE_MODE=0

usage() {
  cat <<'EOF'
Usage:
  bash scripts/install_cron.sh [options]

Options:
  --time HH:MM           Daily run time (default: 08:30)
  --topics-file <path>   Topics config file (default: config/topics.txt)
  --output-root <path>   Output root path (default: .output)
  --days <int>           Lookback days (default: 1)
  --remove               Remove existing daily cron job
  -h, --help             Show help
EOF
}

validate_time() {
  local value="$1"
  if [[ ! "${value}" =~ ^([01][0-9]|2[0-3]):([0-5][0-9])$ ]]; then
    echo "Invalid time format: ${value} (expect HH:MM)" >&2
    exit 1
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --time)
      TIME_OF_DAY="$2"
      shift 2
      ;;
    --topics-file)
      TOPICS_FILE="$2"
      shift 2
      ;;
    --output-root)
      OUTPUT_ROOT="$2"
      LOG_FILE="${OUTPUT_ROOT}/cron.log"
      shift 2
      ;;
    --days)
      LOOKBACK_DAYS="$2"
      shift 2
      ;;
    --remove)
      REMOVE_MODE=1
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

mkdir -p "${OUTPUT_ROOT}"

CURRENT_CRON="$(crontab -l 2>/dev/null || true)"
FILTERED_CRON="$(printf '%s\n' "${CURRENT_CRON}" | sed "/${MARKER//\//\\/}/d")"

if [[ ${REMOVE_MODE} -eq 1 ]]; then
  printf '%s\n' "${FILTERED_CRON}" | crontab -
  echo "Removed daily insight cron job."
  exit 0
fi

validate_time "${TIME_OF_DAY}"

if [[ ! -f "${TOPICS_FILE}" ]]; then
  echo "Topics file does not exist: ${TOPICS_FILE}" >&2
  exit 1
fi

HOUR="${TIME_OF_DAY%:*}"
MINUTE="${TIME_OF_DAY#*:}"
CRON_CMD="${MINUTE} ${HOUR} * * * /usr/bin/env bash ${RUN_SCRIPT} --topics-file ${TOPICS_FILE} --output-root ${OUTPUT_ROOT} --days ${LOOKBACK_DAYS} >> ${LOG_FILE} 2>&1 ${MARKER}"

if [[ -n "${FILTERED_CRON}" ]]; then
  printf '%s\n%s\n' "${FILTERED_CRON}" "${CRON_CMD}" | crontab -
else
  printf '%s\n' "${CRON_CMD}" | crontab -
fi

echo "Installed daily insight cron job at ${TIME_OF_DAY}."
echo "Log file: ${LOG_FILE}"
