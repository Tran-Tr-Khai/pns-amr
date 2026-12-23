"""Drive the simulated AMR with terminal keys and display odometry."""

import os
import select
import sys
import termios
import time
import tty

from geometry_msgs.msg import TwistStamped

from nav_msgs.msg import Odometry

import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data

KEYS = {'i': (1, 0), ',': (-1, 0), 'j': (0, 1), 'l': (0, -1),
        'u': (1, 1), 'o': (1, -1), 'm': (-1, -1), '.': (-1, 1),
        '\x1b[A': (1, 0), '\x1b[B': (-1, 0), '\x1b[D': (0, 1), '\x1b[C': (0, -1)}


def main():
    """Only forward fresh commands while simulation time advances."""
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    rclpy.init()
    node = Node('amr_keyboard', parameter_overrides=[Parameter('use_sim_time', value=True)])
    pub = node.create_publisher(TwistStamped, '/diff_drive_controller/cmd_vel', 10)
    pose = 'chờ odom'

    def update(msg):
        nonlocal pose
        pos = msg.pose.pose.position
        pose = f'x={pos.x:.2f} y={pos.y:.2f} m  quay={msg.twist.twist.angular.z:.2f} rad/s'

    node.create_subscription(Odometry, '/diff_drive_controller/odom', update, qos_profile_sensor_data)
    clock = changed = expiry = display = 0
    speed, turn = 0.2, 0.5
    moving = False
    print('Giữ ↑ ↓ ← → hoặc i , j l | Space/k dừng | q/z đổi tốc độ | Ctrl+C thoát')
    try:
        tty.setcbreak(fd)
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.01)
            now = time.monotonic()
            stamp = node.get_clock().now()
            if stamp.nanoseconds != clock:
                changed, clock = now, stamp.nanoseconds
            state = 'Sẵn sàng'
            if not clock or now - changed > 0.5:
                state = 'PAUSE / thiếu clock - bấm Play trong Gazebo'
            elif not pub.get_subscription_count():
                state = 'Chờ controller'
            key = ''
            if select.select([fd], [], [], 0.01)[0]:
                key = os.read(fd, 64).decode(errors='ignore')
                key = key[-3:] if key[-3:] in KEYS else key[-1:]
                if key in ('q', 'z'):
                    factor = 1.1 if key == 'q' else 0.9
                    speed, turn = min(0.30, speed * factor), min(0.80, turn * factor)
                expiry = now + 0.35 if key in KEYS else 0
                x, z = KEYS.get(key, (0, 0))
            if state != 'Sẵn sàng':
                expiry = 0
            active = now < expiry
            if active or moving:
                msg = TwistStamped()
                msg.header.stamp = stamp.to_msg()
                msg.header.frame_id = 'base_footprint'
                if active:
                    msg.twist.linear.x, msg.twist.angular.z = x * speed, z * turn
                    state = f'Gửi v={x * speed:.2f} w={z * turn:.2f}'
                pub.publish(msg)
            moving = active
            if now >= display or key:
                print(f'\r\033[K{state} | {pose}', end='', flush=True)
                display = now + 0.15
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)
        node.destroy_node()
        rclpy.try_shutdown()
        print()


if __name__ == '__main__':
    main()
