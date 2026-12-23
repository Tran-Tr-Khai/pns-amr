"""Headless ROS integration and motion checks. Talks only to the simulation graph."""

import math
import re
import subprocess
import sys
import time

from controller_manager_msgs.srv import ListControllers

from diagnostic_msgs.msg import DiagnosticArray

from geometry_msgs.msg import TwistStamped

from nav_msgs.msg import Odometry

import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile, ReliabilityPolicy
from rclpy.qos import qos_profile_sensor_data

from rosgraph_msgs.msg import Clock as ClockMessage

from sensor_msgs.msg import Imu, JointState, LaserScan

from tf2_ros import Buffer, TransformListener


class SimulationProbe(Node):
    """Collect simulation messages and issue timed motion commands."""

    def __init__(self):
        """Create subscribers, command publisher, and controller client."""
        super().__init__(
            'pns_amr_simulation_acceptance',
            parameter_overrides=[Parameter('use_sim_time', Parameter.Type.BOOL, True)],
        )
        self.seen = set()
        self.sim_time_seconds = None
        self.scan_count = 0
        self.latest_odom = None
        self.latest_joints = None
        self.latest_diagnostics = None
        clock_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(ClockMessage, '/clock', self._on_clock, clock_qos)
        self.create_subscription(LaserScan, '/scan', self._on_scan, qos_profile_sensor_data)
        self.create_subscription(Imu, '/imu/data', self._on_imu, qos_profile_sensor_data)
        self.create_subscription(JointState, '/joint_states', self._on_joints, 10)
        self.create_subscription(Odometry, '/diff_drive_controller/odom', self._on_odom, 10)
        self.create_subscription(DiagnosticArray, '/diagnostics', self._on_diagnostics, 10)
        self.publisher = self.create_publisher(TwistStamped, '/diff_drive_controller/cmd_vel', 10)
        self.controller_client = self.create_client(ListControllers, '/controller_manager/list_controllers')
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

    def _on_clock(self, message):
        self.sim_time_seconds = message.clock.sec + message.clock.nanosec * 1e-9
        self.seen.add('clock')

    def _on_scan(self, _message):
        self.scan_count += 1
        self.seen.add('scan')

    def _on_imu(self, _message):
        self.seen.add('imu')

    def _on_joints(self, message):
        self.latest_joints = message
        self.seen.add('joint_states')

    def _on_odom(self, message):
        self.latest_odom = message
        self.seen.add('odom')

    def _on_diagnostics(self, message):
        self.latest_diagnostics = message
        self.seen.add('diagnostics')

    def pump(self, duration):
        """Process ROS messages for a wall-clock duration."""
        deadline = time.monotonic() + duration
        while time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=min(0.05, max(0.0, deadline - time.monotonic())))

    def wait_for(self, predicate, timeout, label):
        """Wait for a condition while processing incoming ROS messages."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.05)
            if predicate():
                return
        raise AssertionError(f'Timed out waiting for {label}; seen={sorted(self.seen)}')

    def wait_for_sim_duration(self, duration, timeout=8.0):
        """Wait for simulation time to advance without publishing commands."""
        start = self.sim_time_seconds
        self.wait_for(
            lambda: self.sim_time_seconds is not None and self.sim_time_seconds - start >= duration,
            timeout,
            f'{duration:.2f} s of simulation time',
        )

    def controllers(self):
        """Return the current controller names and lifecycle states."""
        self.wait_for(self.controller_client.service_is_ready, 15.0, 'controller manager service')
        future = self.controller_client.call_async(ListControllers.Request())
        self.wait_for(future.done, 15.0, 'controller list response')
        return {item.name: item.state for item in future.result().controller}

    def command(self, linear_x, angular_z, duration):
        """Publish a TwistStamped command for a simulation-clock duration."""
        start_positions = (
            dict(zip(self.latest_joints.name, self.latest_joints.position))
            if self.latest_joints is not None
            else {}
        )
        start_sim_time = self.sim_time_seconds
        minimum_wall_duration = max(0.25, duration * 0.75)
        start_wall_time = time.monotonic()
        wall_deadline = time.monotonic() + max(10.0, duration * 10.0)
        while (
            self.sim_time_seconds - start_sim_time < duration
            or time.monotonic() - start_wall_time < minimum_wall_duration
        ):
            if time.monotonic() >= wall_deadline:
                raise AssertionError(
                    f'Simulation clock advanced less than {duration:.2f} s during command'
                )
            message = TwistStamped()
            # Odometry uses the controller's clock, so keep this stamp aligned with it.
            message.header.stamp = self.latest_odom.header.stamp
            message.header.frame_id = 'base_footprint'
            message.twist.linear.x = linear_x
            message.twist.angular.z = angular_z
            self.publisher.publish(message)
            rclpy.spin_once(self, timeout_sec=0.01)
        end_positions = (
            dict(zip(self.latest_joints.name, self.latest_joints.position))
            if self.latest_joints is not None
            else {}
        )
        self.last_command_joint_delta = {
            joint: end_positions.get(joint, 0.0) - start_positions.get(joint, 0.0)
            for joint in ('left_wheel_joint', 'right_wheel_joint')
        }

    def pose(self):
        """Return the latest odometry position and yaw."""
        if self.latest_odom is None:
            raise AssertionError('No odometry message received')
        pose = self.latest_odom.pose.pose
        yaw = math.atan2(
            2.0 * (pose.orientation.w * pose.orientation.z + pose.orientation.x * pose.orientation.y),
            1.0 - 2.0 * (pose.orientation.y * pose.orientation.y + pose.orientation.z * pose.orientation.z),
        )
        return pose.position.x, pose.position.y, yaw

    def gazebo_pose(self):
        """Read the simulated model pose independently of ROS odometry."""
        result = subprocess.run(
            ['gz', 'model', '-m', 'pns_amr', '-p'],
            check=True,
            capture_output=True,
            text=True,
            timeout=5.0,
        )
        # Catch up with the bridged clock after the blocking Gazebo CLI call.
        self.pump(0.25)
        match = re.search(
            r'Pose \[ XYZ \(m\) \] \[ RPY \(rad\) \]:\s*'
            r'\[\s*([-+\d.eE]+)\s+([-+\d.eE]+)\s+([-+\d.eE]+)\s*\]\s*'
            r'\[\s*([-+\d.eE]+)\s+([-+\d.eE]+)\s+([-+\d.eE]+)\s*\]',
            result.stdout,
        )
        if match is None:
            raise AssertionError(f'Could not parse Gazebo model pose: {result.stdout!r}')
        return tuple(float(value) for value in match.groups())


def angle_delta(start, end):
    """Return the shortest signed angular distance between two yaws."""
    return math.atan2(math.sin(end - start), math.cos(end - start))


def require(condition, message):
    """Print a passed check or raise an assertion with its description."""
    if not condition:
        raise AssertionError(message)
    print(f'PASS {message}')


def main():
    """Run sensor, controller, frame, motion, and timeout acceptance checks."""
    rclpy.init()
    probe = SimulationProbe()
    try:
        required_topics = {'clock', 'scan', 'imu', 'joint_states', 'odom', 'diagnostics'}
        probe.wait_for(
            lambda: required_topics <= probe.seen and probe.scan_count >= 10,
            45.0,
            'clock, sensor, joint, odom and diagnostics topics',
        )
        require(probe.latest_odom.header.frame_id == 'odom', 'odometry parent frame is odom')
        require(probe.latest_odom.child_frame_id == 'base_footprint', 'odometry child frame is base_footprint')
        require(probe.scan_count >= 10, 'simulated LiDAR publishes repeatedly')
        wheel_names = {'left_wheel_joint', 'right_wheel_joint'}
        require(wheel_names <= set(probe.latest_joints.name), 'both wheel joints publish feedback')

        controllers = probe.controllers()
        require(controllers.get('joint_state_broadcaster') == 'active', 'joint_state_broadcaster is active')
        require(controllers.get('diff_drive_controller') == 'active', 'diff_drive_controller is active')

        probe.wait_for(
            lambda: probe.tf_buffer.can_transform('odom', 'base_footprint', rclpy.time.Time()),
            10.0,
            'odom to base_footprint TF',
        )
        probe.wait_for(
            lambda: probe.tf_buffer.can_transform('base_link', 'laser_link', rclpy.time.Time()),
            10.0,
            'base_link to laser_link TF',
        )
        probe.wait_for(
            lambda: probe.tf_buffer.can_transform('base_link', 'imu_link', rclpy.time.Time()),
            10.0,
            'base_link to imu_link TF',
        )
        probe.pump(1.0)
        x0, y0, yaw0 = probe.pose()
        require(
            not probe.tf_buffer.can_transform('map', 'odom', rclpy.time.Time()),
            'no map to odom transform is published before localization exists',
        )
        starting_wheel_speed = max(abs(value) for value in probe.latest_joints.velocity)
        require(starting_wheel_speed < 0.15, 'simulated robot starts stationary without a command')
        probe.pump(0.8)
        idle_x, idle_y, idle_yaw = probe.pose()
        idle_distance = math.hypot(idle_x - x0, idle_y - y0)
        require(
            idle_distance < 0.03 and abs(angle_delta(yaw0, idle_yaw)) < 0.05,
            'robot remains stationary without a command',
        )
        gazebo_x0, gazebo_y0, _gazebo_z0, _roll0, _pitch0, gazebo_yaw0 = probe.gazebo_pose()
        probe.command(0.10, 0.0, 1.8)
        probe.command(0.0, 0.0, 0.7)
        x_forward_stopped, _, _ = probe.pose()
        forward_distance = x_forward_stopped - x0
        require(
            forward_distance > 0.04,
            f'positive linear command moves forward in +x (delta={forward_distance:.3f} m)',
        )
        gazebo_x1, gazebo_y1, _gazebo_z1, _roll1, _pitch1, _gazebo_yaw1 = probe.gazebo_pose()
        gazebo_forward_distance = (
            (gazebo_x1 - gazebo_x0) * math.cos(gazebo_yaw0)
            + (gazebo_y1 - gazebo_y0) * math.sin(gazebo_yaw0)
        )
        require(
            gazebo_forward_distance > 0.04,
            'Gazebo body moves forward with positive linear command '
            f'(delta={gazebo_forward_distance:.3f} m)',
        )
        probe.command(-0.10, 0.0, 1.8)
        probe.command(0.0, 0.0, 0.7)
        x_reverse_stopped, _, _ = probe.pose()
        reverse_distance = x_reverse_stopped - x_forward_stopped
        require(
            reverse_distance < -0.04,
            f'negative linear command moves backward (delta={reverse_distance:.3f} m)',
        )
        gazebo_x2, gazebo_y2, _gazebo_z2, _roll2, _pitch2, _gazebo_yaw2 = probe.gazebo_pose()
        gazebo_reverse_distance = (
            (gazebo_x2 - gazebo_x1) * math.cos(gazebo_yaw0)
            + (gazebo_y2 - gazebo_y1) * math.sin(gazebo_yaw0)
        )
        require(
            gazebo_reverse_distance < -0.04,
            'Gazebo body moves backward with negative linear command '
            f'(delta={gazebo_reverse_distance:.3f} m)',
        )
        _, _, yaw_before_left = probe.pose()
        _gazebo_x3, _gazebo_y3, _gazebo_z3, _roll3, _pitch3, gazebo_yaw_before_left = probe.gazebo_pose()

        probe.command(0.0, 0.60, 1.8)
        turn_delta = probe.last_command_joint_delta
        probe.command(0.0, 0.0, 1.2)
        _, _, yaw_left_stopped = probe.pose()
        left_rotation = angle_delta(yaw_before_left, yaw_left_stopped)
        require(
            left_rotation > 0.20,
            f'positive angular command rotates left (odom={left_rotation:.3f} rad, '
            f'wheels={turn_delta})',
        )
        _, _, yaw_before_right = probe.pose()
        _gazebo_x4, _gazebo_y4, _gazebo_z4, _roll4, _pitch4, gazebo_yaw_left = probe.gazebo_pose()
        gazebo_left_rotation = angle_delta(gazebo_yaw_before_left, gazebo_yaw_left)
        require(
            gazebo_left_rotation > 0.20,
            'Gazebo body rotates left with positive angular command '
            f'(delta={gazebo_left_rotation:.3f} rad)',
        )

        probe.command(0.0, -0.60, 1.8)
        turn_delta = probe.last_command_joint_delta
        probe.command(0.0, 0.0, 0.7)
        _, _, yaw_right_stopped = probe.pose()
        right_rotation = angle_delta(yaw_before_right, yaw_right_stopped)
        require(
            right_rotation < -0.20,
            f'negative angular command rotates right (odom={right_rotation:.3f} rad, '
            f'wheels={turn_delta})',
        )
        gazebo_x6, gazebo_y6, _gazebo_z6, _roll6, _pitch6, gazebo_yaw_right = probe.gazebo_pose()
        gazebo_right_rotation = angle_delta(gazebo_yaw_left, gazebo_yaw_right)
        require(
            gazebo_right_rotation < -0.20,
            'Gazebo body rotates right with negative angular command '
            f'(delta={gazebo_right_rotation:.3f} rad)',
        )

        probe.command(0.10, 0.0, 0.8)
        timeout_command_delta = probe.last_command_joint_delta
        require(
            min(abs(value) for value in timeout_command_delta.values()) > 0.10,
            f'timeout test confirms wheel movement first ({timeout_command_delta})',
        )
        timeout_gazebo_x1, timeout_gazebo_y1, _z1, _r1, _p1, _timeout_gazebo_yaw1 = probe.gazebo_pose()
        timeout_x1, timeout_y1, _timeout_yaw1 = probe.pose()
        timeout_motion = math.hypot(timeout_gazebo_x1 - gazebo_x6, timeout_gazebo_y1 - gazebo_y6)
        require(timeout_motion > 0.03, f'timeout test confirms body movement first ({timeout_motion:.3f} m)')
        probe.wait_for_sim_duration(1.2)
        probe.wait_for(
            lambda: probe.latest_joints is not None
            and max(
                abs(value)
                for name, value in zip(probe.latest_joints.name, probe.latest_joints.velocity)
                if name in {'left_wheel_joint', 'right_wheel_joint'}
            ) < 0.15,
            5.0,
            'wheel motion stops after command timeout',
        )
        wheel_velocities = dict(zip(probe.latest_joints.name, probe.latest_joints.velocity))
        final_wheel_speed = max(
            abs(wheel_velocities.get('left_wheel_joint', 99.0)),
            abs(wheel_velocities.get('right_wheel_joint', 99.0)),
        )
        require(
            final_wheel_speed < 0.15,
            f'wheel motion stops after command timeout (speed={final_wheel_speed:.3f} rad/s)',
        )
        rest_x, rest_y, rest_yaw = probe.pose()
        rest_gazebo_x, rest_gazebo_y, _rest_z, _rest_r, _rest_p, rest_gazebo_yaw = probe.gazebo_pose()
        odom_drift = math.hypot(rest_x - timeout_x1, rest_y - timeout_y1)
        gazebo_drift = math.hypot(rest_gazebo_x - timeout_gazebo_x1, rest_gazebo_y - timeout_gazebo_y1)
        require(
            odom_drift < 0.10,
            f'odometry braking distance after timeout is bounded (drift={odom_drift:.3f} m)',
        )
        require(
            gazebo_drift < 0.10,
            f'Gazebo braking distance after timeout is bounded (drift={gazebo_drift:.3f} m)',
        )
        probe.wait_for_sim_duration(0.5)
        settled_x, settled_y, settled_yaw = probe.pose()
        settled_gazebo_x, settled_gazebo_y, _sz, _sr, _sp, settled_gazebo_yaw = probe.gazebo_pose()
        odom_settle_drift = math.hypot(settled_x - rest_x, settled_y - rest_y)
        gazebo_settle_drift = math.hypot(
            settled_gazebo_x - rest_gazebo_x,
            settled_gazebo_y - rest_gazebo_y,
        )
        require(
            odom_settle_drift < 0.01 and abs(angle_delta(rest_yaw, settled_yaw)) < 0.02,
            f'odometry remains settled (drift={odom_settle_drift:.3f} m)',
        )
        require(
            gazebo_settle_drift < 0.01 and abs(angle_delta(rest_gazebo_yaw, settled_gazebo_yaw)) < 0.02,
            f'Gazebo body remains settled (drift={gazebo_settle_drift:.3f} m)',
        )
        print('All headless simulation acceptance checks passed.')
    except KeyboardInterrupt:
        return 130
    except Exception as error:
        if not rclpy.ok():
            print('Simulation check interrupted.', file=sys.stderr)
            return 143
        print(f'FAIL {type(error).__name__}: {error}', file=sys.stderr)
        return 1
    finally:
        try:
            probe.destroy_node()
        except KeyboardInterrupt:
            pass
        rclpy.try_shutdown()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
