#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

for script in scripts/*.sh; do bash -n "$script"; done
python3 -m compileall -q scripts robot_ws/src/amr_bringup robot_ws/src/amr_diagnostics tests
python3 -m py_compile scripts/teleop.py scripts/live_lidar.py scripts/build_static_map_from_mcap.py
python3 - <<'PY'
from pathlib import Path
import xml.etree.ElementTree as ET
import yaml

root = Path.cwd()
for pattern in ("**/package.xml", "**/*.xacro", "**/*.sdf"):
    for path in root.glob(pattern):
        ET.parse(path)
for pattern in ("**/*.yaml", "**/*.yml", "**/*.rviz", "**/*.repos"):
    for path in root.glob(pattern):
        if ".git" not in path.parts and "build" not in path.parts and "install" not in path.parts:
            with path.open(encoding="utf-8") as stream:
                yaml.safe_load(stream)
print("XML and YAML syntax checks passed.")
PY
python3 -m flake8 --max-line-length=120 scripts/teleop.py scripts/live_lidar.py scripts/build_static_map_from_mcap.py robot_ws/src/amr_bringup/launch robot_ws/src/amr_diagnostics/amr_diagnostics robot_ws/src/amr_diagnostics/test tests

source_file="/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
overlay="$repo_root/robot_ws/install/setup.bash"
if [[ -r "$source_file" && -r "$overlay" ]]; then
  set +u
  source "$source_file"
  source "$overlay"
  set -u
  temporary_urdf="${TMPDIR:-/tmp}/pns-amr-expanded.urdf"
  xacro "$repo_root/robot_ws/src/amr_description/urdf/amr.urdf.xacro" \
    "controller_config:=$repo_root/robot_ws/src/amr_control/config/controllers.yaml" > "$temporary_urdf"
  check_urdf "$temporary_urdf"
  rm -f "$temporary_urdf"
else
  printf 'SKIP Xacro/URDF expansion: build the Jazzy workspace first.\n'
fi
