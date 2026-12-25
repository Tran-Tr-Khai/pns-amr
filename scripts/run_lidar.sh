#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${SLLIDAR_MODEL:-}" ]]; then
  printf 'Set SLLIDAR_MODEL after reading the physical label (for example a1 or s2).\n' >&2
  exit 2
fi
set +u
source "/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/../robot_ws" && pwd)/install/setup.bash"
set -u
rviz_mode=false
if [[ -n "${DISPLAY:-}" ]]; then rviz_mode=true; fi
if [[ "${SLLIDAR_MODEL,,}" == "s2e" ]]; then
  if [[ -z "${SLLIDAR_UDP_IP:-}" || -z "${SLLIDAR_UDP_PORT:-}" ]]; then
    printf 'Set SLLIDAR_UDP_IP and SLLIDAR_UDP_PORT to verified device values for S2E.\n' >&2
    exit 2
  fi
  exec ros2 launch amr_bringup lidar.launch.py "model:=${SLLIDAR_MODEL}" "udp_ip:=${SLLIDAR_UDP_IP}" "udp_port:=${SLLIDAR_UDP_PORT}" "rviz:=${rviz_mode}" "foxglove_bridge:=${SLLIDAR_FOXGLOVE_BRIDGE:-true}"
fi
lidar_port="${SLLIDAR_PORT:-/dev/sllidar}"
if [[ ! -e "$lidar_port" ]]; then
  printf 'LiDAR serial device does not exist: %s\n' "$lidar_port" >&2
  printf 'For Docker, configure compose.lidar.yaml with a verified /dev/serial/by-id host path.\n' >&2
  exit 2
fi
if [[ ! -r "$lidar_port" || ! -w "$lidar_port" ]]; then
  printf 'Current user lacks read/write access to %s; check its group/udev rule. No permission changes were made.\n' "$lidar_port" >&2
  exit 2
fi
exec ros2 launch amr_bringup lidar.launch.py "model:=${SLLIDAR_MODEL}" "serial_port:=${lidar_port}" "rviz:=${rviz_mode}" "foxglove_bridge:=${SLLIDAR_FOXGLOVE_BRIDGE:-true}"
