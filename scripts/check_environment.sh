#!/usr/bin/env bash
set -euo pipefail

failures=0
check_command() {
  local label="$1"
  local command_name="$2"
  if command -v "$command_name" >/dev/null 2>&1; then
    printf 'OK %-20s %s\n' "$label" "$(command -v "$command_name")"
  else
    printf 'MISSING %-16s %s\n' "$label" "$command_name"
    failures=$((failures + 1))
  fi
}

printf 'PNS-AMR environment check\n'
printf 'OS: '
if [[ -r /etc/os-release ]]; then . /etc/os-release; printf '%s %s\n' "${PRETTY_NAME:-unknown}" "${VERSION_ID:-}"; else printf 'unknown\n'; fi
printf 'Architecture: %s\n' "$(uname -m)"
printf 'CPU: %s\n' "$(awk -F: '/model name|Hardware/ {gsub(/^ +/, "", $2); print $2; exit}' /proc/cpuinfo 2>/dev/null || true)"
printf 'Memory: %s\n' "$(awk '/MemTotal/ {printf "%.2f GiB", $2/1048576}' /proc/meminfo 2>/dev/null || printf 'unknown')"

check_command python3 python3
check_command cmake cmake
check_command gcc gcc
check_command ros2 ros2
check_command colcon colcon
check_command gz gz

if [[ -n "${ROS_DISTRO:-}" ]]; then
  printf 'ROS_DISTRO: %s\n' "$ROS_DISTRO"
else
  printf 'MISSING ROS_DISTRO      source /opt/ros/jazzy/setup.bash first\n'
  failures=$((failures + 1))
fi
if [[ "${ROS_DISTRO:-}" != "jazzy" ]]; then
  printf 'ERROR expected ROS 2 Jazzy\n'
  failures=$((failures + 1))
fi
if command -v gz >/dev/null 2>&1; then gz sim --version || failures=$((failures + 1)); fi

if (( failures > 0 )); then
  printf 'Environment check failed: %d requirement(s) missing or invalid.\n' "$failures" >&2
  exit 1
fi
printf 'Environment check passed.\n'
