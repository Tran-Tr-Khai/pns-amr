#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
set +u
source "/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
source "$repo_root/robot_ws/install/setup.bash"
set -u

log_path=$(mktemp "${TMPDIR:-/tmp}/pns-amr-simulation-XXXXXXXX.log")
printf 'Simulation launch log: %s\n' "$log_path"
test_ros_log_dir=$(mktemp -d "${TMPDIR:-/tmp}/pns-amr-ros-log-XXXXXXXX")
test_domain_id=$((100 + $$ % 100))
test_partition="pns-amr-test-${BASHPID}-${RANDOM}"
# Bash background jobs inherit ignored SIGINT. Give launch its own process
# group so children remain reachable even if the launch process exits first.
setsid env --default-signal=INT ROS_LOG_DIR="$test_ros_log_dir" \
  ROS_DOMAIN_ID="$test_domain_id" GZ_PARTITION="$test_partition" \
  ros2 launch amr_bringup simulation_headless.launch.py >"$log_path" 2>&1 &
simulation_pid=$!
cleanup() {
  trap '' INT TERM
  local sig attempt
  for sig in INT TERM KILL; do
    kill -s "$sig" -- "-$simulation_pid" 2>/dev/null || break
    for attempt in {1..50}; do
      kill -0 -- "-$simulation_pid" 2>/dev/null || break 2
      sleep 0.1
    done
  done
  wait "$simulation_pid" 2>/dev/null || true
  rm -rf "$test_ros_log_dir"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

ROS_LOG_DIR="$test_ros_log_dir" ROS_DOMAIN_ID="$test_domain_id" GZ_PARTITION="$test_partition" \
  python3 "$repo_root/tests/simulation_acceptance.py"
