# External dependencies

ROS packages are resolved through rosdep and the ROS 2 Jazzy Ubuntu repository. The official Slamtec driver is imported at a fixed upstream commit using `third_party/ros2.repos`; no vendor source is copied into this repository.

```bash
vcs import --input third_party/ros2.repos robot_ws/src
```

The pinned upstream commit is `34300099fadfc772965962dec837bf436706188f` on the official `Slamtec/sllidar_ros2` repository. Update it only after reviewing supported model launch files and ROS compatibility.
