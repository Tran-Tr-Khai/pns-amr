"""Launch the AMR Gazebo simulation, controllers, sensors, and diagnostics."""

import os
from pathlib import Path

from ament_index_python.packages import get_package_prefix, get_package_share_directory

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    EmitEvent,
    ExecuteProcess,
    RegisterEventHandler,
    SetEnvironmentVariable,
    TimerAction,
)
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import Command, LaunchConfiguration

from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    """Create the Gazebo and ROS nodes for the selected simulation profile."""
    description_share = Path(get_package_share_directory('amr_description'))
    bringup_share = Path(get_package_share_directory('amr_bringup'))
    simulation_share = Path(get_package_share_directory('amr_simulation'))
    control_share = Path(get_package_share_directory('amr_control'))
    diagnostics_share = Path(get_package_share_directory('amr_diagnostics'))

    xacro_file = description_share / 'urdf' / 'amr.urdf.xacro'
    controller_file = control_share / 'config' / 'controllers.yaml'
    world_file = simulation_share / 'worlds' / 'factory.sdf'
    bridge_file = bringup_share / 'config' / 'bridge.yaml'
    rviz_file = description_share / 'rviz' / 'simulation.rviz'
    diagnostics_file = diagnostics_share / 'config' / 'diagnostics.yaml'
    gz_control_library_dir = str(Path(get_package_prefix('gz_ros2_control')) / 'lib')
    gz_plugin_path = os.pathsep.join(
        path for path in (gz_control_library_dir, os.environ.get('GZ_SIM_SYSTEM_PLUGIN_PATH', '')) if path
    )

    robot_description = ParameterValue(
        Command(['xacro ', str(xacro_file), ' controller_config:=', str(controller_file)]),
        value_type=str,
    )

    gazebo_gui = ExecuteProcess(
        cmd=['gz', 'sim', '-r', '-v', '3', str(world_file)],
        output='screen',
        condition=IfCondition(LaunchConfiguration('gui')),
    )
    gazebo_headless = ExecuteProcess(
        cmd=['gz', 'sim', '-s', '-r', '-v', '3', str(world_file)],
        output='screen',
        condition=UnlessCondition(LaunchConfiguration('gui')),
    )

    joint_state_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'joint_state_broadcaster',
            '--controller-manager',
            '/controller_manager',
            '--controller-manager-timeout',
            '60',
        ],
        output='screen',
    )
    diff_drive_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'diff_drive_controller',
            '--controller-manager',
            '/controller_manager',
            '--controller-manager-timeout',
            '60',
            '--switch-timeout',
            '30',
        ],
        output='screen',
    )

    def stop_launch_after_gazebo_exit(event, _context):
        return [EmitEvent(event=Shutdown(reason=f'Gazebo exited with return code {event.returncode}'))]

    def check_drive_spawner(event, _context):
        if event.returncode != 0:
            reason = f'diff_drive_controller spawner failed with return code {event.returncode}'
            return [EmitEvent(event=Shutdown(reason=reason))]
        return []

    def spawn_drive_controller_after_broadcaster(event, _context):
        if event.returncode != 0:
            return [
                EmitEvent(
                    event=Shutdown(
                        reason=f'joint_state_broadcaster spawner failed with return code {event.returncode}'
                    )
                )
            ]
        return [TimerAction(period=1.0, actions=[diff_drive_spawner])]

    return LaunchDescription(
        [
            DeclareLaunchArgument('gui', default_value='true', description='Start Gazebo GUI'),
            DeclareLaunchArgument('rviz', default_value='true', description='Start RViz2'),
            SetEnvironmentVariable('GZ_SIM_SYSTEM_PLUGIN_PATH', gz_plugin_path),
            gazebo_gui,
            gazebo_headless,
            RegisterEventHandler(
                OnProcessExit(target_action=gazebo_gui, on_exit=stop_launch_after_gazebo_exit)
            ),
            RegisterEventHandler(
                OnProcessExit(target_action=gazebo_headless, on_exit=stop_launch_after_gazebo_exit)
            ),
            Node(
                package='robot_state_publisher',
                executable='robot_state_publisher',
                name='robot_state_publisher',
                parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
                output='screen',
            ),
            Node(
                package='ros_gz_bridge',
                executable='parameter_bridge',
                name='ros_gz_bridge',
                parameters=[{'config_file': str(bridge_file)}],
                output='screen',
            ),
            TimerAction(
                period=3.0,
                actions=[
                    Node(
                        package='ros_gz_sim',
                        executable='create',
                        name='spawn_pns_amr',
                        arguments=[
                            '-topic',
                            '/robot_description',
                            '-name',
                            'pns_amr',
                            '-x',
                            '0',
                            '-y',
                            '0',
                            '-z',
                            '0.0',
                        ],
                        output='screen',
                    )
                ],
            ),
            RegisterEventHandler(
                OnProcessExit(target_action=diff_drive_spawner, on_exit=check_drive_spawner)
            ),
            TimerAction(period=6.0, actions=[joint_state_spawner]),
            RegisterEventHandler(
                OnProcessExit(
                    target_action=joint_state_spawner,
                    on_exit=spawn_drive_controller_after_broadcaster,
                )
            ),
            Node(
                package='amr_diagnostics',
                executable='diagnostics_node',
                name='amr_diagnostics',
                parameters=[str(diagnostics_file), {'use_sim_time': True}],
                output='screen',
            ),
            Node(
                package='rviz2',
                executable='rviz2',
                name='rviz2',
                arguments=['-d', str(rviz_file)],
                parameters=[{'use_sim_time': True}],
                output='screen',
                condition=IfCondition(LaunchConfiguration('rviz')),
            ),
        ]
    )
