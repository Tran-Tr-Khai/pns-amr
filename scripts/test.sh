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
if [[ -r "$workspace_dir/install/setup.bash" ]]; then
  set +u
  source "$workspace_dir/install/setup.bash"
  set -u
else
  printf 'Workspace is not built. Run scripts/build.sh first.\n' >&2
  exit 2
fi
cd "$workspace_dir"
colcon test --event-handlers console_direct+
colcon test-result --verbose
