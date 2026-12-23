#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
workspace_dir="$(cd "$script_dir/../robot_ws" && pwd)"
setup_file="/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
if [[ ! -r "$setup_file" ]]; then
  printf 'ROS setup file not found: %s\n' "$setup_file" >&2
  exit 2
fi
set +u
source "$setup_file"
set -u
if ! command -v colcon >/dev/null 2>&1; then
  printf 'colcon is not installed.\n' >&2
  exit 2
fi
cd "$workspace_dir"
colcon build --symlink-install --event-handlers console_direct+
