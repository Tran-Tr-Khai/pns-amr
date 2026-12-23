from setuptools import find_packages, setup

package_name = "amr_diagnostics"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (
            "share/" + package_name + "/config",
            ["config/diagnostics.yaml", "config/diagnostics_lidar.yaml"],
        ),
    ],
    install_requires=["setuptools"],
    tests_require=["pytest"],
    test_suite="test.test_status",
    zip_safe=True,
    maintainer="PNS-AMR Engineering",
    maintainer_email="robotics@example.invalid",
    description="Configurable ROS and host diagnostics for PNS-AMR.",
    license="Apache-2.0",
    entry_points={"console_scripts": ["diagnostics_node = amr_diagnostics.node:main"]},
)
