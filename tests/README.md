# Test suite

- `robot_ws/src/amr_diagnostics/test/test_status.py`: pure diagnostic level helpers, run by `colcon test`.
- `simulation_acceptance.py`: headless ROS integration and motion test; use `scripts/test_simulation.sh` after `scripts/build.sh`.

To run the pure helper tests with Windows Python from the repository root, set `$env:PYTHONPATH='robot_ws/src/amr_diagnostics'` first. On Linux, use `PYTHONPATH=robot_ws/src/amr_diagnostics python3 -m unittest discover -s robot_ws/src/amr_diagnostics/test`.

The simulation acceptance script only starts `amr_bringup/simulation_headless.launch.py` and publishes `TwistStamped` to its simulated `diff_drive_controller`. It does not access a real motor interface. Test outcomes must be copied into `docs/sprint-01-report.md` from actual execution output.
