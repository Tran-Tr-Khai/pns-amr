# Kiến trúc Sprint 01

## Biên giới thành phần

```mermaid
flowchart TB
  subgraph Simulation profile
    W[Gazebo Harmonic factory world]
    R[URDF/Xacro + gz_ros2_control]
    C[Controller Manager]
    D[diff_drive_controller]
    B[ros_gz_bridge]
    W --> R --> C --> D
    W --> B
  end
  subgraph ROS graph
    T[robot_state_publisher]
    J[joint_state_broadcaster]
    O[/odom and odom to base_footprint/]
    L[/scan and /imu/data]
    X[/diagnostics]
    T --> J
    D --> O
    B --> L
    L --> X
  end
  M[Future real-hardware interface: not implemented] -. later review .-> C
```

## Frame ownership

- `diff_drive_controller`: dynamic `odom -> base_footprint` transform and odometry, derived from simulated wheel position feedback.
- `robot_state_publisher`: `base_footprint -> base_link`, wheel transforms from `/joint_states`, and fixed LiDAR, IMU and camera transforms from robot description.
- `map`: reserved for future localization/SLAM. No publisher in Sprint 01.
- No static transform duplicates a robot-description joint.

REP-103 axes are used: x forward, y left and z up. The LiDAR and IMU sensor frame axes use the ROS convention. Wheel joints use an axis direction chosen so positive simulated joint command rolls forward in +x.

## ROS communication contract

| Name | Type | Publisher | Consumer | Frame/QoS and rate |
|---|---|---|---|---|
| `/scan` | `sensor_msgs/msg/LaserScan` | Gazebo sensor via `ros_gz_bridge`; physical profile via Slamtec driver | RViz2, diagnostics | `laser_link`; sensor best-effort; simulation configured 10 Hz |
| `/imu/data` | `sensor_msgs/msg/Imu` | Gazebo sensor via bridge | diagnostics, future estimator | `imu_link`; sensor best-effort; simulation configured 50 Hz |
| `/joint_states` | `sensor_msgs/msg/JointState` | `joint_state_broadcaster` | `robot_state_publisher`, diagnostics | wheel positions and velocities; 100 Hz controller manager |
| `/diff_drive_controller/cmd_vel` | `geometry_msgs/msg/TwistStamped` | simulation teleop/operator | `diff_drive_controller` | body x velocity and z angular velocity; timeout 0.5 s |
| `/diff_drive_controller/odom` | `nav_msgs/msg/Odometry` | `diff_drive_controller` | RViz2, diagnostics/future estimator | `odom -> base_footprint`; 50 Hz |
| `/diagnostics` | `diagnostic_msgs/msg/DiagnosticArray` | `amr_diagnostics` | operator/monitoring | 1 Hz wall timer; levels OK/WARN/ERROR/STALE |
| `/tf`, `/tf_static` | `tf2_msgs/msg/TFMessage` | controller and robot state publisher | RViz2, future ROS nodes | dynamic and fixed transforms have distinct owners |
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo via bridge | nodes using simulation time | simulation time |

Topic names are ROS parameters or standard controller names and can be remapped. Namespaces are supported by ROS 2; multi-robot behavior is not implemented or tested.

## Execution profiles

```text
SIMULATION: Gazebo -> gz_ros2_control -> wheel position/velocity feedback
            diff_drive_controller -> simulated joints and odometry

REAL HARDWARE: future reviewed hardware plugin -> verified MCU/driver/encoders
               not included; no hardware profile is loaded by Sprint 01
```

Controller radius and separation are marked simulation defaults. The robot URDF and controller configuration must be updated together when the geometry changes. Hardware values require physical measurement.
