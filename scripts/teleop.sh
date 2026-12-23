#!/usr/bin/env bash
set -eo pipefail
source "/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
set -u
exec python3 "$(dirname "$0")/teleop.py"
