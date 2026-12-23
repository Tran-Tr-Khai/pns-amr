from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    RegisterEventHandler,
    TimerAction,
)
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessExit
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    description_share = Path(get_package_share_directory("amr_description"))
    bringup_share = Path(get_package_share_directory("amr_bringup"))
    simulation_share = Path(get_package_share_directory("amr_simulation"))
    control_share = Path(get_package_share_directory("amr_control"))
    diagnostics_share = Path(get_package_share_directory("amr_diagnostics"))

    xacro_file = description_share / "urdf" / "amr.urdf.xacro"
    controller_file = control_share / "config" / "controllers.yaml"
    world_file = simulation_share / "worlds" / "factory.sdf"
    bridge_file = bringup_share / "config" / "bridge.yaml"
    rviz_file = description_share / "rviz" / "simulation.rviz"
    diagnostics_file = diagnostics_share / "config" / "diagnostics.yaml"

    robot_description = ParameterValue(
        Command(["xacro ", str(xacro_file), " controller_config:=", str(controller_file)]),
        value_type=str,
    )

    gazebo_gui = ExecuteProcess(
        cmd=["gz", "sim", "-r", "-v", "3", str(world_file)],
        output="screen",
        condition=IfCondition(LaunchConfiguration("gui")),
    )
    gazebo_headless = ExecuteProcess(
        cmd=["gz", "sim", "-s", "-r", "-v", "3", str(world_file)],
        output="screen",
        condition=UnlessCondition(LaunchConfiguration("gui")),
    )

    joint_state_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_state_broadcaster",
            "--controller-manager",
            "/controller_manager",
            "--controller-manager-timeout",
            "60",
        ],
        output="screen",
    )
    diff_drive_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "diff_drive_controller",
            "--controller-manager",
            "/controller_manager",
            "--controller-manager-timeout",
            "60",
            "--switch-timeout",
            "30",
        ],
        output="screen",
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument("gui", default_value="true", description="Start Gazebo GUI"),
            DeclareLaunchArgument("rviz", default_value="true", description="Start RViz2"),
            gazebo_gui,
            gazebo_headless,
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                name="robot_state_publisher",
                parameters=[{"robot_description": robot_description, "use_sim_time": True}],
                output="screen",
            ),
            Node(
                package="ros_gz_bridge",
                executable="parameter_bridge",
                name="ros_gz_bridge",
                parameters=[{"config_file": str(bridge_file)}],
                output="screen",
            ),
            TimerAction(
                period=3.0,
                actions=[
                    Node(
                        package="ros_gz_sim",
                        executable="create",
                        name="spawn_pns_amr",
                        arguments=[
                            "-topic",
                            "/robot_description",
                            "-name",
                            "pns_amr",
                            "-x",
                            "0",
                            "-y",
                            "0",
                            "-z",
                            "0.0",
                        ],
                        output="screen",
                    )
                ],
            ),
            TimerAction(period=6.0, actions=[joint_state_spawner]),
            RegisterEventHandler(
                OnProcessExit(
                    target_action=joint_state_spawner,
                    on_exit=[TimerAction(period=1.0, actions=[diff_drive_spawner])],
                )
            ),
            Node(
                package="amr_diagnostics",
                executable="diagnostics_node",
                name="amr_diagnostics",
                parameters=[str(diagnostics_file), {"use_sim_time": True}],
                output="screen",
            ),
            Node(
                package="rviz2",
                executable="rviz2",
                name="rviz2",
                arguments=["-d", str(rviz_file)],
                parameters=[{"use_sim_time": True}],
                output="screen",
                condition=IfCondition(LaunchConfiguration("rviz")),
            ),
        ]
    )
