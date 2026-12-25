"""Run from a Windows console: python scripts/live_lidar.py."""
import base64
import json
import os
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REMOTE = """
import json, math, rclpy
from sensor_msgs.msg import LaserScan
from rclpy.qos import qos_profile_sensor_data

def receive(s):
    mm = [round(v*1000) if math.isfinite(v) and s.range_min <= v <= s.range_max
          else None for v in s.ranges]
    print(json.dumps([s.header.stamp.sec*1000000000+s.header.stamp.nanosec,
                      s.header.frame_id,s.angle_min,s.angle_increment,mm]), flush=True)

rclpy.init()
node = rclpy.create_node('pns_windows_scope')
node.create_subscription(LaserScan, '/scan', receive, qos_profile_sensor_data)
rclpy.spin(node)
"""
latest = (0, None)
bridge_state = 'INITIALIZING'
bridge_error = ''


class Scope(BaseHTTPRequestHandler):
    """Serve the current scan snapshot and viewer page to a local browser."""

    def do_GET(self):
        """Return the scan JSON endpoint or the local viewer HTML."""
        if self.path == '/scan':
            when, packet = latest
            age_ms = round((time.monotonic()-when)*1000) if when else None
            data = json.dumps([age_ms, packet, bridge_state, bridge_error]).encode()
            mime = 'application/json'
        elif self.path == '/':
            data = Path(__file__).with_name('live_lidar.html').read_bytes()
            mime = 'text/html; charset=utf-8'
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        """Keep routine HTTP request logs out of the viewer console."""
        pass


def stream():
    """Maintain the SSH subscriber and reconnect when the Pi stream stops."""
    global latest, bridge_state, bridge_error
    encoded = base64.b64encode(REMOTE.encode()).decode()
    host = os.environ.get('PNS_AMR_HOST', 'mro-rasp-02')
    user = os.environ.get('PNS_AMR_USER', 'admin')
    container = os.environ.get('PNS_AMR_LIDAR_CONTAINER', 'amr-lidar-live')
    command = (f"sudo -n docker exec {container} bash -c 'source /opt/ros/jazzy/setup.bash && "
               f"echo {encoded} | base64 -d | python3 -u -'")
    args = ['ssh', '-4', '-T', '-o', 'StrictHostKeyChecking=yes', '-o', 'ServerAliveInterval=10',
            '-o', 'ServerAliveCountMax=3', f'{user}@{host}', command]
    retry_delay = 1.0
    previous = None
    while True:
        bridge_state = 'CONNECTING'
        bridge_error = ''
        try:
            with subprocess.Popen(args, stdout=subprocess.PIPE, text=True, encoding='utf-8') as ssh:
                for line in ssh.stdout:
                    if not line.startswith('['):
                        continue
                    packet = json.loads(line)
                    stamp = int(packet[0])
                    if stamp == previous:
                        continue
                    hz = 1e9/(stamp-previous) if previous and stamp > previous else 0
                    previous = stamp
                    packet[0] = str(stamp)
                    latest = (time.monotonic(), packet+[round(hz, 1)])
                    bridge_state = 'ONLINE'
                    retry_delay = 1.0
                exit_code = ssh.wait()
            bridge_error = f'SSH exited ({exit_code})'
        except (OSError, ValueError) as error:
            bridge_error = type(error).__name__
        bridge_state = 'RECOVERING'
        latest = (latest[0], latest[1])
        time.sleep(retry_delay)
        retry_delay = min(15.0, retry_delay * 2.0)


if __name__ == '__main__':
    port = int(os.environ.get('PNS_AMR_LIVE_PORT', '8766'))
    with ThreadingHTTPServer(('127.0.0.1', port), Scope) as server:
        threading.Thread(target=stream, daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
