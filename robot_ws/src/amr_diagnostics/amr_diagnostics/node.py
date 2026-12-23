"""Publish host and ROS resource health as diagnostic_msgs/DiagnosticArray."""

import glob
import shutil
import time
from collections import deque

from amr_diagnostics.status import (
    ERROR,
    OK,
    STALE,
    WARN,
    age_level,
    aggregate_level,
    upper_threshold_level,
)

from controller_manager_msgs.srv import ListControllers

from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue

import rclpy
from rclpy.clock import Clock
from rclpy.clock_type import ClockType
from rclpy.exceptions import ParameterUninitializedException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from rosgraph_msgs.msg import Clock as ClockMessage

from sensor_msgs.msg import Imu, JointState, LaserScan


def _read_cpu_ticks():
    try:
        with open('/proc/stat', encoding='ascii') as stat_file:
            fields = stat_file.readline().split()[1:]
        values = [int(value) for value in fields]
        return sum(values), sum(values[3:5])
    except (OSError, ValueError, IndexError):
        return None


def _read_memory_percent():
    total_kib = available_kib = None
    try:
        with open('/proc/meminfo', encoding='ascii') as meminfo:
            for line in meminfo:
                key, _, value = line.partition(':')
                if key == 'MemTotal':
                    total_kib = int(value.strip().split()[0])
                elif key == 'MemAvailable':
                    available_kib = int(value.strip().split()[0])
    except (OSError, ValueError, IndexError):
        return None
    if not total_kib or available_kib is None:
        return None
    return 100.0 * (total_kib - available_kib) / total_kib


def _read_cpu_temperature_c():
    for path in sorted(glob.glob('/sys/class/thermal/thermal_zone*/temp')):
        try:
            with open(path, encoding='ascii') as temperature_file:
                raw_value = float(temperature_file.read().strip())
            return raw_value / 1000.0 if raw_value > 1000 else raw_value
        except (OSError, ValueError):
            continue
    return None


class AmrDiagnostics(Node):
    """Publish host, ROS graph, controller, and sensor health."""

    def __init__(self):
        """Initialize diagnostic subscriptions, parameters, and publisher."""
        super().__init__('amr_diagnostics')
        self.declare_parameter('scan_topic', '/scan')
        self.declare_parameter('imu_topic', '/imu/data')
        self.declare_parameter('joint_states_topic', '/joint_states')
        self.declare_parameter('clock_topic', '/clock')
        self.declare_parameter('publish_period_sec', 1.0)
        self.declare_parameter('sensor_warn_after_sec', 0.5)
        self.declare_parameter('sensor_stale_after_sec', 2.0)
        self.declare_parameter('clock_stale_after_sec', 2.0)
        self.declare_parameter('cpu_warn_percent', 80.0)
        self.declare_parameter('cpu_error_percent', 95.0)
        self.declare_parameter('memory_warn_percent', 85.0)
        self.declare_parameter('memory_error_percent', 95.0)
        self.declare_parameter('disk_warn_percent', 85.0)
        self.declare_parameter('disk_error_percent', 95.0)
        self.declare_parameter('temperature_warn_c', 75.0)
        self.declare_parameter('temperature_error_c', 85.0)
        self.declare_parameter('scan_expected_hz', 10.0)
        self.declare_parameter('scan_min_frequency_ratio', 0.8)
        self.declare_parameter('simulation_clock_required', True)
        self.declare_parameter('required_sensors', ['lidar', 'imu', 'joint_states'])
        self.declare_parameter('profile_name', 'simulation')
        self.declare_parameter('expected_nodes', ['robot_state_publisher', 'controller_manager'])
        self.declare_parameter('controller_manager_service', '/controller_manager/list_controllers')
        self.declare_parameter('required_controllers', ['joint_state_broadcaster', 'diff_drive_controller'])
        self.declare_parameter('controller_query_timeout_sec', 2.0)

        self._scan_topic = self.get_parameter('scan_topic').value
        self._imu_topic = self.get_parameter('imu_topic').value
        self._joint_topic = self.get_parameter('joint_states_topic').value
        self._expected_nodes = list(self.get_parameter('expected_nodes').value)
        try:
            self._required_controllers = list(self.get_parameter('required_controllers').value)
        except ParameterUninitializedException:
            # ROS 2 cannot infer the type of an empty YAML array.
            self._required_controllers = []
        self._required_sensors = set(self.get_parameter('required_sensors').value)
        self._simulation_clock_required = bool(self.get_parameter('simulation_clock_required').value)
        self._sensor_warn = float(self.get_parameter('sensor_warn_after_sec').value)
        self._sensor_stale = float(self.get_parameter('sensor_stale_after_sec').value)
        self._clock_stale = float(self.get_parameter('clock_stale_after_sec').value)
        self._last_receipt = {'lidar': None, 'imu': None, 'joint_states': None, 'clock': None}
        self._last_header_ns = {'lidar': None, 'imu': None}
        self._scan_receipts = deque(maxlen=40)
        self._sim_time_ns = None
        self._controller_state = None
        self._controller_error = 'Waiting for controller manager service'
        self._controller_request_pending = False
        self._controller_future = None
        self._controller_request_started = None
        self._cpu_previous = _read_cpu_ticks()
        self._cpu_percent = None
        self._last_controller_query = 0.0
        self._controller_query_timeout = float(self.get_parameter('controller_query_timeout_sec').value)

        self.create_subscription(LaserScan, self._scan_topic, self._on_scan, qos_profile_sensor_data)
        self.create_subscription(Imu, self._imu_topic, self._on_imu, qos_profile_sensor_data)
        self.create_subscription(JointState, self._joint_topic, self._on_joint_states, 10)
        self.create_subscription(ClockMessage, self.get_parameter('clock_topic').value, self._on_clock, 10)
        self._publisher = self.create_publisher(DiagnosticArray, '/diagnostics', 10)
        service_name = self.get_parameter('controller_manager_service').value
        self._controller_client = self.create_client(ListControllers, service_name)
        self._wall_timer = self.create_timer(
            float(self.get_parameter('publish_period_sec').value),
            self._publish_diagnostics,
            clock=Clock(clock_type=ClockType.STEADY_TIME),
        )

    def _stamp_ns(self, stamp):
        return int(stamp.sec) * 1_000_000_000 + int(stamp.nanosec)

    def _on_scan(self, message):
        receipt = time.monotonic()
        self._last_receipt['lidar'] = receipt
        self._scan_receipts.append(receipt)
        self._last_header_ns['lidar'] = self._stamp_ns(message.header.stamp)

    def _on_imu(self, message):
        self._last_receipt['imu'] = time.monotonic()
        self._last_header_ns['imu'] = self._stamp_ns(message.header.stamp)

    def _on_joint_states(self, _message):
        self._last_receipt['joint_states'] = time.monotonic()

    def _on_clock(self, message):
        self._last_receipt['clock'] = time.monotonic()
        self._sim_time_ns = self._stamp_ns(message.clock)

    def _query_controllers(self):
        if not self._required_controllers:
            return
        now = time.monotonic()
        if (
            self._controller_request_pending
            and self._controller_request_started is not None
            and self._controller_future is not None
            and not self._controller_future.done()
            and now - self._controller_request_started >= self._controller_query_timeout
        ):
            self._controller_client.remove_pending_request(self._controller_future)
            self._controller_future = None
            self._controller_request_pending = False
            self._controller_request_started = None
            self._controller_state = None
            self._controller_error = 'Controller manager list_controllers request timed out'
        if now - self._last_controller_query < 5.0 or self._controller_request_pending:
            return
        self._last_controller_query = now
        if not self._controller_client.service_is_ready():
            self._controller_state = None
            self._controller_error = 'Controller manager list_controllers service is unavailable'
            return
        self._controller_request_pending = True
        self._controller_request_started = now
        self._controller_future = self._controller_client.call_async(ListControllers.Request())
        self._controller_future.add_done_callback(self._on_controller_response)

    def _on_controller_response(self, future):
        if future is not self._controller_future:
            return
        self._controller_request_pending = False
        self._controller_future = None
        self._controller_request_started = None
        try:
            response = future.result()
            self._controller_state = {controller.name: controller.state for controller in response.controller}
            self._controller_error = ''
        except Exception as error:  # Service failures must become diagnostics, not kill this node.
            self._controller_state = None
            self._controller_error = f'Controller query failed: {type(error).__name__}'

    def _cpu_usage(self):
        current = _read_cpu_ticks()
        previous = self._cpu_previous
        self._cpu_previous = current
        if current is None or previous is None:
            return None
        total_delta = current[0] - previous[0]
        idle_delta = current[1] - previous[1]
        if total_delta <= 0:
            return None
        self._cpu_percent = max(0.0, min(100.0, 100.0 * (total_delta - idle_delta) / total_delta))
        return self._cpu_percent

    def _status(self, name, level, message, values=None):
        item = DiagnosticStatus()
        item.name = name
        item.hardware_id = 'pns_amr'
        # ROS 2 maps the uint8 diagnostic level to a one-byte Python value.
        item.level = bytes((int(level),))
        item.message = message
        item.values = [KeyValue(key=str(key), value=str(value)) for key, value in (values or {}).items()]
        return item

    def _sensor_status(self, key, topic, now):
        last_receipt = self._last_receipt[key]
        age = None if last_receipt is None else now - last_receipt
        level = age_level(age, self._sensor_warn, self._sensor_stale)
        message = 'No messages received' if age is None else f'Last message age {age:.3f} s'
        values = {'topic': topic}
        if key in self._last_header_ns:
            stamp_ns = self._last_header_ns[key]
            values['header_stamp_ns'] = stamp_ns
            if self._sim_time_ns is not None and stamp_ns is not None:
                header_age = max(0.0, (self._sim_time_ns - stamp_ns) / 1_000_000_000.0)
                values['header_age_sec'] = f'{header_age:.3f}'
                if header_age > self._sensor_stale:
                    level = STALE
                    message = f'Sensor header stamp is stale by {header_age:.3f} s'
        if key == 'lidar':
            rate = self._scan_frequency_hz()
            expected = float(self.get_parameter('scan_expected_hz').value)
            ratio = float(self.get_parameter('scan_min_frequency_ratio').value)
            values['measured_frequency_hz'] = 'warming up' if rate is None else f'{rate:.2f}'
            values['expected_frequency_hz'] = 'disabled' if expected <= 0 else f'{expected:.2f}'
            if rate is not None and expected > 0 and rate < expected * ratio and level == OK:
                level = WARN
                message = f'LiDAR rate {rate:.2f} Hz is below configured minimum {expected * ratio:.2f} Hz'
        return self._status(key, level, message, values)

    def _scan_frequency_hz(self):
        if len(self._scan_receipts) < 2:
            return None
        elapsed = self._scan_receipts[-1] - self._scan_receipts[0]
        if elapsed <= 0:
            return None
        return (len(self._scan_receipts) - 1) / elapsed

    def _publish_diagnostics(self):
        now = time.monotonic()
        self._query_controllers()
        statuses = []

        cpu = self._cpu_usage()
        cpu_level = upper_threshold_level(
            cpu,
            float(self.get_parameter('cpu_warn_percent').value),
            float(self.get_parameter('cpu_error_percent').value),
        )
        cpu_values = {'usage_percent': 'unknown' if cpu is None else f'{cpu:.1f}'}
        cpu_message = 'CPU load' if cpu is not None else 'CPU counters unavailable'
        statuses.append(self._status('host/cpu', cpu_level, cpu_message, cpu_values))

        memory = _read_memory_percent()
        memory_warn = float(self.get_parameter('memory_warn_percent').value)
        memory_error = float(self.get_parameter('memory_error_percent').value)
        memory_level = upper_threshold_level(memory, memory_warn, memory_error)
        memory_values = {'used_percent': 'unknown' if memory is None else f'{memory:.1f}'}
        memory_message = 'Memory usage' if memory is not None else 'Memory counters unavailable'
        statuses.append(self._status('host/memory', memory_level, memory_message, memory_values))

        try:
            disk = shutil.disk_usage('/')
            disk_percent = 100.0 * disk.used / disk.total
            disk_warn = float(self.get_parameter('disk_warn_percent').value)
            disk_error = float(self.get_parameter('disk_error_percent').value)
            disk_level = upper_threshold_level(disk_percent, disk_warn, disk_error)
            disk_values = {'used_percent': f'{disk_percent:.1f}', 'free_bytes': disk.free}
            disk_message = 'Root filesystem usage'
        except OSError as error:
            disk_level = WARN
            disk_values = {'error': type(error).__name__}
            disk_message = 'Disk usage unavailable'
        statuses.append(self._status('host/disk', disk_level, disk_message, disk_values))

        temperature = _read_cpu_temperature_c()
        if temperature is not None:
            temperature_warn = float(self.get_parameter('temperature_warn_c').value)
            temperature_error = float(self.get_parameter('temperature_error_c').value)
            temperature_level = upper_threshold_level(temperature, temperature_warn, temperature_error)
            temperature_values = {'temperature_c': f'{temperature:.1f}'}
            statuses.append(
                self._status('host/cpu_temperature', temperature_level, 'CPU temperature', temperature_values)
            )

        sensor_topics = {
            'lidar': self._scan_topic,
            'imu': self._imu_topic,
        }
        for sensor_name in sorted(self._required_sensors & sensor_topics.keys()):
            statuses.append(self._sensor_status(sensor_name, sensor_topics[sensor_name], now))
        if 'joint_states' in self._required_sensors:
            joint_age = (
                None
                if self._last_receipt['joint_states'] is None
                else now - self._last_receipt['joint_states']
            )
            joint_level = age_level(joint_age, self._sensor_warn, self._sensor_stale)
            joint_message = (
                'No joint state received'
                if joint_age is None
                else f'Last message age {joint_age:.3f} s'
            )
            statuses.append(
                self._status('ros/joint_states', joint_level, joint_message, {'topic': self._joint_topic})
            )
        if self._simulation_clock_required:
            clock_age = (
                None
                if self._last_receipt['clock'] is None
                else now - self._last_receipt['clock']
            )
            clock_level = age_level(clock_age, self._sensor_warn, self._clock_stale)
            clock_message = (
                'No /clock received' if clock_age is None else f'Last clock age {clock_age:.3f} s'
            )
            statuses.append(
                self._status(
                    'ros/simulation_clock',
                    clock_level,
                    clock_message,
                    {'sim_time_ns': self._sim_time_ns or 'unknown'},
                )
            )

        graph_names = {name for name, _types in self.get_topic_names_and_types()}
        node_names = {name for name, _namespace in self.get_node_names_and_namespaces()}
        missing_nodes = [name for name in self._expected_nodes if name not in node_names]
        node_level = WARN if missing_nodes else OK
        node_message = (
            'Expected ROS nodes available'
            if not missing_nodes
            else 'Expected nodes not visible: ' + ', '.join(missing_nodes)
        )
        node_values = {
            'expected': ','.join(self._expected_nodes),
            'observed_node_count': len(node_names),
            'observed_topic_count': len(graph_names),
        }
        statuses.append(self._status('ros/node_health', node_level, node_message, node_values))

        if not self._required_controllers:
            controller_level = OK
            controller_message = 'No controllers required by this profile'
            controller_values = {'profile': self.get_parameter('profile_name').value}
        elif self._controller_state is None:
            controller_level = WARN
            controller_message = self._controller_error
            controller_values = {'required': ','.join(self._required_controllers)}
        else:
            inactive = [name for name in self._required_controllers if self._controller_state.get(name) != 'active']
            controller_level = ERROR if inactive else OK
            controller_message = (
                'Required controllers active'
                if not inactive
                else 'Controllers not active: ' + ', '.join(inactive)
            )
            controller_values = {
                name: self._controller_state.get(name, 'missing')
                for name in self._required_controllers
            }
        statuses.append(self._status('ros/controllers', controller_level, controller_message, controller_values))

        overall_level = aggregate_level([status.level[0] for status in statuses])
        statuses.append(self._status('pns_amr/overall', overall_level, 'Aggregated diagnostic level'))

        array = DiagnosticArray()
        array.header.stamp = self.get_clock().now().to_msg()
        array.status = statuses
        self._publisher.publish(array)


def main(args=None):
    """Run the diagnostics node until shutdown."""
    rclpy.init(args=args)
    node = AmrDiagnostics()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except RuntimeError as error:
        # rclpy can interrupt message conversion when SIGINT shuts down active subscriptions.
        shutdown_race = (
            not rclpy.ok()
            and 'Unable to convert call argument' in str(error)
        )
        if not shutdown_race:
            raise
    finally:
        try:
            node.destroy_node()
        except KeyboardInterrupt:
            pass
        rclpy.try_shutdown()
