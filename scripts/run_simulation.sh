#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source_file="/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
workspace_setup="$(cd "$script_dir/../robot_ws" && pwd)/install/setup.bash"
if [[ ! -r "$source_file" || ! -r "$workspace_setup" ]]; then
  printf 'ROS or workspace setup is missing. Build the workspace first.\n' >&2
  exit 2
fi
set +u
source "$source_file"
source "$workspace_setup"
set -u
mode="${1:-gui}"
case "$mode" in
  gui) exec ros2 launch amr_bringup simulation.launch.py gui:=true rviz:=true ;;
  headless) exec ros2 launch amr_bringup simulation_headless.launch.py ;;
  *) printf 'Usage: %s [gui|headless]\n' "$0" >&2; exit 2 ;;
esac
