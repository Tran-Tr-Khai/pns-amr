FROM ros:jazzy-ros-base

ENV DEBIAN_FRONTEND=noninteractive
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-colcon-common-extensions \
    python3-flake8 \
    python3-rosdep \
    python3-pytest \
    python3-vcstool \
    python3-yaml \
    liburdfdom-tools \
    ros-jazzy-ament-lint-auto \
    ros-jazzy-controller-manager-msgs \
    ros-jazzy-diagnostic-msgs \
    ros-jazzy-foxglove-bridge \
    ros-jazzy-gz-ros2-control \
    ros-jazzy-robot-state-publisher \
    ros-jazzy-ros-gz \
    ros-jazzy-ros2-control \
    ros-jazzy-ros2-controllers \
    ros-jazzy-rosbag2 \
    ros-jazzy-rviz2 \
    ros-jazzy-tf2-tools \
    ros-jazzy-xacro \
    && rm -rf /var/lib/apt/lists/*

RUN if [[ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]]; then rosdep init; fi

RUN mkdir -p /home/ros/.ros && chown -R 1000:1000 /home/ros
ENV HOME=/home/ros
ENV ROS_HOME=/home/ros/.ros

WORKDIR /workspace
CMD ["bash"]
