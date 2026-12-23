"""Headless ROS integration and motion checks. Talks only to the simulation graph."""

import math
import sys
import time

import rclpy
from controller_manager_msgs.srv import ListControllers
from diagnostic_msgs.msg import DiagnosticArray
from geometry_msgs.msg import TwistStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock as ClockMessage
from sensor_msgs.msg import Imu, JointState, LaserScan
from tf2_ros import Buffer, TransformListener


class SimulationProbe(Node):
    def __init__(self):
        super().__init__(
            "pns_amr_simulation_acceptance",
            parameter_overrides=[Parameter("use_sim_time", Parameter.Type.BOOL, True)],
        )
        self.seen = set()
        self.scan_count = 0
        self.latest_odom = None
        self.latest_joints = None
        self.latest_diagnostics = None
        self.create_subscription(ClockMessage, "/clock", self._on_clock, 10)
        self.create_subscription(LaserScan, "/scan", self._on_scan, qos_profile_sensor_data)
        self.create_subscription(Imu, "/imu/data", self._on_imu, qos_profile_sensor_data)
        self.create_subscription(JointState, "/joint_states", self._on_joints, 10)
        self.create_subscription(Odometry, "/diff_drive_controller/odom", self._on_odom, 10)
        self.create_subscription(DiagnosticArray, "/diagnostics", self._on_diagnostics, 10)
        self.publisher = self.create_publisher(TwistStamped, "/diff_drive_controller/cmd_vel", 10)
        self.controller_client = self.create_client(ListControllers, "/controller_manager/list_controllers")
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

    def _on_clock(self, _message):
        self.seen.add("clock")

    def _on_scan(self, _message):
        self.scan_count += 1
        self.seen.add("scan")

    def _on_imu(self, _message):
        self.seen.add("imu")

    def _on_joints(self, message):
        self.latest_joints = message
        self.seen.add("joint_states")

    def _on_odom(self, message):
        self.latest_odom = message
        self.seen.add("odom")

    def _on_diagnostics(self, message):
        self.latest_diagnostics = message
        self.seen.add("diagnostics")

    def pump(self, duration):
        deadline = time.monotonic() + duration
        while time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=min(0.05, max(0.0, deadline - time.monotonic())))

    def wait_for(self, predicate, timeout, label):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.05)
            if predicate():
                return
        raise AssertionError(f"Timed out waiting for {label}; seen={sorted(self.seen)}")

    def controllers(self):
        self.wait_for(self.controller_client.service_is_ready, 15.0, "controller manager service")
        future = self.controller_client.call_async(ListControllers.Request())
        self.wait_for(future.done, 15.0, "controller list response")
        return {item.name: item.state for item in future.result().controller}

    def command(self, linear_x, angular_z, duration):
        deadline = time.monotonic() + duration
        while time.monotonic() < deadline:
            message = TwistStamped()
            message.header.stamp = self.get_clock().now().to_msg()
            message.header.frame_id = "base_footprint"
            message.twist.linear.x = linear_x
            message.twist.angular.z = angular_z
            self.publisher.publish(message)
            rclpy.spin_once(self, timeout_sec=0.05)
            time.sleep(0.05)

    def pose(self):
        if self.latest_odom is None:
            raise AssertionError("No odometry message received")
        pose = self.latest_odom.pose.pose
        yaw = math.atan2(
            2.0 * (pose.orientation.w * pose.orientation.z + pose.orientation.x * pose.orientation.y),
            1.0 - 2.0 * (pose.orientation.y * pose.orientation.y + pose.orientation.z * pose.orientation.z),
        )
        return pose.position.x, pose.position.y, yaw


def angle_delta(start, end):
    return math.atan2(math.sin(end - start), math.cos(end - start))


def require(condition, message):
    if not condition:
        raise AssertionError(message)
    print(f"PASS {message}")


def main():
    rclpy.init()
    probe = SimulationProbe()
    try:
        required_topics = {"clock", "scan", "imu", "joint_states", "odom", "diagnostics"}
        probe.wait_for(
            lambda: required_topics <= probe.seen,
            45.0,
            "clock, sensor, joint, odom and diagnostics topics",
        )
        require(probe.latest_odom.header.frame_id == "odom", "odometry parent frame is odom")
        require(probe.latest_odom.child_frame_id == "base_footprint", "odometry child frame is base_footprint")
        require(probe.scan_count >= 10, "simulated LiDAR publishes repeatedly")
        wheel_names = {"left_wheel_joint", "right_wheel_joint"}
        require(wheel_names <= set(probe.latest_joints.name), "both wheel joints publish feedback")

        controllers = probe.controllers()
        require(controllers.get("joint_state_broadcaster") == "active", "joint_state_broadcaster is active")
        require(controllers.get("diff_drive_controller") == "active", "diff_drive_controller is active")

        probe.wait_for(
            lambda: probe.tf_buffer.can_transform("odom", "base_footprint", rclpy.time.Time()),
            10.0,
            "odom to base_footprint TF",
        )
        probe.wait_for(
            lambda: probe.tf_buffer.can_transform("base_link", "laser_link", rclpy.time.Time()),
            10.0,
            "base_link to laser_link TF",
        )
        probe.wait_for(
            lambda: probe.tf_buffer.can_transform("base_link", "imu_link", rclpy.time.Time()),
            10.0,
            "base_link to imu_link TF",
        )
        probe.pump(1.0)
        x0, y0, yaw0 = probe.pose()
        require(
            not probe.tf_buffer.can_transform("map", "odom", rclpy.time.Time()),
            "no map to odom transform is published before localization exists",
        )
        starting_wheel_speed = max(abs(value) for value in probe.latest_joints.velocity)
        require(starting_wheel_speed < 0.15, "simulated robot starts stationary without a command")
        probe.pump(0.8)
        idle_x, idle_y, idle_yaw = probe.pose()
        idle_distance = math.hypot(idle_x - x0, idle_y - y0)
        require(
            idle_distance < 0.03 and abs(angle_delta(yaw0, idle_yaw)) < 0.05,
            "robot remains stationary without a command",
        )
        probe.command(0.10, 0.0, 1.2)
        x1, _y1, yaw1 = probe.pose()
        require(x1 - x0 > 0.04, "positive linear command moves forward in +x")
        probe.command(0.0, 0.0, 0.7)

        probe.command(-0.10, 0.0, 1.2)
        x2, _, _ = probe.pose()
        require(x2 < x1 - 0.04, "negative linear command moves backward")
        probe.command(0.0, 0.0, 0.7)

        probe.command(0.0, 0.60, 1.2)
        _, _, yaw_left = probe.pose()
        require(angle_delta(yaw1, yaw_left) > 0.20, "positive angular command rotates left")
        probe.command(0.0, 0.0, 0.7)

        probe.command(0.0, -0.60, 1.2)
        _, _, yaw_right = probe.pose()
        require(angle_delta(yaw_left, yaw_right) < -0.20, "negative angular command rotates right")

        probe.command(0.10, 0.0, 0.8)
        probe.pump(1.2)
        wheel_velocities = dict(zip(probe.latest_joints.name, probe.latest_joints.velocity))
        final_wheel_speed = max(
            abs(wheel_velocities.get("left_wheel_joint", 99.0)),
            abs(wheel_velocities.get("right_wheel_joint", 99.0)),
        )
        require(final_wheel_speed < 0.15, "wheel motion stops after command timeout")
        print("All headless simulation acceptance checks passed.")
    except Exception as error:
        print(f"FAIL {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    finally:
        probe.destroy_node()
        rclpy.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
