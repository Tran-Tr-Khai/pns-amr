"""Launch the physical LiDAR driver with an explicit model and connection."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

from launch_ros.actions import Node


SUPPORTED_MODELS = {
    'a1', 'a2m7', 'a2m8', 'a2m12', 'a3', 'c1', 's1', 's2', 's2e', 's3', 't1'
}


def _launch_for_model(context):
    model = LaunchConfiguration('model').perform(context).strip().lower()
    serial_port = LaunchConfiguration('serial_port').perform(context).strip()
    if model not in SUPPORTED_MODELS:
        raise RuntimeError(
            'Set model to a verified SLAMTEC model: ' + ', '.join(sorted(SUPPORTED_MODELS))
        )
    if model == 's2e':
        udp_ip = LaunchConfiguration('udp_ip').perform(context).strip()
        udp_port = LaunchConfiguration('udp_port').perform(context).strip()
        if not udp_ip or not udp_port:
            raise RuntimeError('RPLIDAR S2E requires verified udp_ip and udp_port values')
    elif not serial_port:
        raise RuntimeError(
            'Set serial_port to a verified device path, preferably /dev/serial/by-id/...'
        )

    launch_dir = Path(get_package_share_directory('sllidar_ros2')) / 'launch'
    model_launch = launch_dir / f'sllidar_{model}_launch.py'
    if not model_launch.is_file():
        raise RuntimeError(f'Installed sllidar_ros2 does not provide {model_launch.name}')
    launch_arguments = {'frame_id': 'laser_link'}
    if model == 's2e':
        launch_arguments.update({'channel_type': 'udp', 'udp_ip': udp_ip, 'udp_port': udp_port})
    else:
        launch_arguments['serial_port'] = serial_port
    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(model_launch)),
            launch_arguments=launch_arguments.items(),
        ),
        Node(
            package='amr_diagnostics',
            executable='diagnostics_node',
            name='amr_diagnostics',
            parameters=[
                str(
                    Path(get_package_share_directory('amr_diagnostics'))
                    / 'config'
                    / 'diagnostics_lidar.yaml'
                ),
                {'use_sim_time': False},
            ],
            output='screen',
        ),
        Node(
            package='foxglove_bridge',
            executable='foxglove_bridge',
            name='foxglove_bridge',
            parameters=[
                {
                    'address': '127.0.0.1',
                    'port': 8765,
                    'capabilities': ['connectionGraph', 'assets'],
                    'topic_whitelist': ['^/(scan|diagnostics|tf|tf_static|rosout)$'],
                },
            ],
            output='screen',
            condition=IfCondition(LaunchConfiguration('foxglove_bridge')),
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            name='lidar_rviz',
            arguments=[
                '-d',
                str(
                    Path(get_package_share_directory('amr_description'))
                    / 'rviz'
                    / 'lidar.rviz'
                ),
            ],
            output='screen',
            condition=IfCondition(LaunchConfiguration('rviz')),
        ),
    ]


def generate_launch_description():
    """Declare LiDAR launch arguments and start the selected driver."""
    return LaunchDescription(
        [
            DeclareLaunchArgument('model', default_value='', description='Verified RPLIDAR model code'),
            DeclareLaunchArgument(
                'serial_port',
                default_value='',
                description='Verified /dev/serial/by-id device path',
            ),
            DeclareLaunchArgument(
                'udp_ip',
                default_value='',
                description='Verified UDP address for network RPLIDAR S2E',
            ),
            DeclareLaunchArgument(
                'udp_port',
                default_value='',
                description='Verified UDP port for network RPLIDAR S2E',
            ),
            DeclareLaunchArgument('rviz', default_value='true', description='Start RViz2'),
            DeclareLaunchArgument(
                'foxglove_bridge',
                default_value='false',
                description='Expose read-only ROS visualization on localhost:8765 for SSH forwarding',
            ),
            OpaqueFunction(function=_launch_for_model),
        ]
    )
