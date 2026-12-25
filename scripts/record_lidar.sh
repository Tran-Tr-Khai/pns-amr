#!/usr/bin/env bash
set -euo pipefail

set +u
source "/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
set -u

topic="${SLLIDAR_RECORD_TOPIC:-/scan}"
duration="${SLLIDAR_RECORD_DURATION_SEC:-1800}"
record_dir="${SLLIDAR_RECORD_DIR:-/workspace/recordings}"
if ! [[ "$duration" =~ ^[1-9][0-9]*$ ]]; then
  printf 'SLLIDAR_RECORD_DURATION_SEC must be a positive integer.\n' >&2
  exit 2
fi
if [[ "$topic" != /* || "$topic" == *[[:space:]]* ]]; then
  printf 'SLLIDAR_RECORD_TOPIC must be an absolute ROS topic name.\n' >&2
  exit 2
fi
mkdir -p "$record_dir"
lock_dir="$record_dir/.rosbag-record.lock"
if ! mkdir "$lock_dir" 2>/dev/null; then
  printf 'A LiDAR recorder already owns %s.\n' "$lock_dir" >&2
  exit 3
fi
cleanup() { rmdir "$lock_dir" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

name="lidar-$(date -u +%Y%m%dT%H%M%SZ)"
bag_dir="$record_dir/$name"
log_path="$record_dir/$name.log"
printf 'Recording %s to %s for %s seconds.\n' "$topic" "$bag_dir" "$duration"
set +e
timeout --signal=INT --kill-after=15s "${duration}s" ros2 bag record --storage mcap --output "$bag_dir" "$topic" >"$log_path" 2>&1
record_status=$?
set -e
cat "$log_path"
if [[ -f "$bag_dir/metadata.yaml" ]]; then
  ros2 bag info "$bag_dir"
else
  printf 'Recording ended without metadata.yaml; inspect %s.\n' "$log_path" >&2
  exit 4
fi
if [[ "$record_status" -ne 0 && "$record_status" -ne 124 ]]; then
  exit "$record_status"
fi
