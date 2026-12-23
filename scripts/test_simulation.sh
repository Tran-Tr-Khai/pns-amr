#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
source "$repo_root/robot_ws/install/setup.bash"

log_path="${TMPDIR:-/tmp}/pns-amr-simulation-$(date +%Y%m%d-%H%M%S).log"
ros2 launch amr_bringup simulation_headless.launch.py >"$log_path" 2>&1 &
simulation_pid=$!
cleanup() {
  if kill -0 "$simulation_pid" 2>/dev/null; then
    kill -INT "$simulation_pid" 2>/dev/null || true
    for _ in {1..20}; do
      if ! kill -0 "$simulation_pid" 2>/dev/null; then break; fi
      sleep 1
    done
    if kill -0 "$simulation_pid" 2>/dev/null; then kill -TERM "$simulation_pid" 2>/dev/null || true; fi
  fi
  wait "$simulation_pid" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

python3 "$repo_root/tests/simulation_acceptance.py"
printf 'Simulation launch log: %s\n' "$log_path"
