"""Launch the AMR simulation without graphical windows."""

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution

from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    """Include the simulation launch with GUI and RViz disabled."""
    return LaunchDescription(
        [
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    PathJoinSubstitution([FindPackageShare('amr_bringup'), 'launch', 'simulation.launch.py'])
                ),
                launch_arguments={'gui': 'false', 'rviz': 'false'}.items(),
            )
        ]
    )
