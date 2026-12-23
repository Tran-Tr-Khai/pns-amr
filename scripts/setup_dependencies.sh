#!/usr/bin/env bash
set -euo pipefail

workspace_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../robot_ws" && pwd)"
setup_file="/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
if [[ ! -r "$setup_file" ]]; then
  printf 'ROS setup file not found: %s\n' "$setup_file" >&2
  exit 2
fi
if ! command -v rosdep >/dev/null 2>&1; then
  printf 'rosdep is missing. Use the project Docker image or install it in the approved ROS environment.\n' >&2
  exit 2
fi
if ! command -v vcs >/dev/null 2>&1; then
  printf 'vcstool is missing; cannot import the pinned LiDAR driver.\n' >&2
  exit 2
fi

# In the project container this command runs as root. On a host, rosdep may request apt permissions.
set +u
source "$setup_file"
set -u
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ ! -d "$workspace_dir/src/sllidar_ros2" ]]; then
  vcs import --input "$repo_root/third_party/ros2.repos" "$workspace_dir/src"
fi
rosdep_cache="${ROS_HOME:-${HOME:-/tmp}/.ros}/rosdep/sources.cache"
if [[ ! -d "$rosdep_cache" ]]; then
  rosdep update
fi
rosdep install --from-paths "$workspace_dir/src" --ignore-src --rosdistro "$ROS_DISTRO" -r -y
