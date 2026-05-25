# Warehouse Robot ROS2 Package

This package provides a base for an autonomous mobile robot designed for warehouse automation. It includes:

- URDF model of the robot with frames for sensors (3D lidar, camera, ultrasonic, IMU, encoders)
- Launch file to start SLAM (using slam_toolbox) and Navigation2 (nav2)
- Configuration files for SLAM and Navigation2
- Odometry node that computes odometry from wheel joint states (encoders)
- A simple control node to send navigation goals

## Dependencies

This package is designed for ROS2 Jazzy Jalisco on Ubuntu 24.04.

### Required ROS2 Packages

You will need to install the following ROS2 packages:

```bash
sudo apt update
sudo apt install ros-jazzy-*
# Or install specific packages:
sudo apt install ros-jazzy-slam-toolbox
sudo apt install ros-jazzy-nav2-bringup
sudo apt install ros-jazzy-robot-state-publisher
sudo apt install ros-jazzy-joint-state-publisher
sudo apt install ros-jazzy-xacro
# And others as needed...
```

Alternatively, you can use `rosdep` to install dependencies:

```bash
rosdep install --from-paths src --ignore-src -r -y
```

## Building the Package

1. Create a ROS2 workspace if you haven't already:
   ```bash
   mkdir -p ~/warehouse_robot_ws/src
   cd ~/warehouse_robot_ws
   ```

2. Clone this package into the `src` directory:
   ```bash
   # Assuming you have the package in a tar or zip, or you can copy it manually
   # For example, if you have the package in a directory called warehouse_robot:
   cp -r /path/to/warehouse_robot ~/warehouse_robot_ws/src/
   ```

3. Build the workspace:
   ```bash
   colcon build
   ```

4. Source the setup file:
   ```bash
   source install/setup.bash
   ```

## Running the Robot

To launch the robot with SLAM and Navigation2:

```bash
ros2 launch warehouse_robot warehouse_robot.launch.py
```

This will:
   - Start the robot_state_publisher to publish the robot's TF based on the URDF.
   - Start SLAM Toolbox in online_async mode to build a map.
   - Start Navigation2 to enable autonomous navigation.

### Note on Sensors

This launch file does not start any sensor drivers. You will need to launch the appropriate drivers for your hardware (lidar, camera, ultrasonic, IMU) and ensure they publish to the expected topics and frames.

The URDF defines the following frames:
   - `base_link`: The base of the robot.
   - `laser_frame`: For the 3D lidar (ensure your lidar driver publishes to this frame or adjust the URDF).
   - `camera_frame`: For the camera.
   - `ultrasonic_front_left_frame` and `ultrasonic_front_right_frame`: For ultrasonic sensors.
   - `imu_frame`: For the IMU.

The odometry node subscribes to `/joint_states` (which should be published by the joint_state_publisher or your motor controllers) and publishes odometry on `/odom`.

### Using the Control Node

The `warehouse_robot_control` node can be used to send navigation goals. You can run it with:

```bash
ros2 run warehouse_robot warehouse_robot_control.py
```

By default, it will wait 5 seconds and then send a goal to (x=2.0, y=1.5, yaw=0.0) in the map frame.

You can modify the script to accept command-line arguments or integrate it with a mission planner.

## Customization

- **URDF**: Edit `urdf/warehouse_robot.urdf.xacro` to adjust the robot dimensions or add more sensors.
- **SLAM Parameters**: Edit `config/slam_params.yaml` to tune the SLAM algorithm.
- **Navigation2 Parameters**: Edit `config/nav2_params.yaml` to tune the navigation stack (e.g., speed, acceleration, robot footprint).
- **Launch File**: Edit `launch/warehouse_robot.launch.py` to change the default parameters or add more nodes.

## Next Steps

1. Connect your sensors and launch their drivers, ensuring they publish to the correct topics and frames.
2. Test the odometry by checking the `/odom` topic and the TF tree.
3. Build a map by driving the robot around (using teleop or the control node) with SLAM enabled.
4. Save the map and use it for navigation by providing the map file to the `map` argument in the launch file.
5. Implement obstacle avoidance using the ultrasonic sensors (you can create a node that subscribes to ultrasonic ranges and publishes to `cmd_vel` to avoid obstacles).

## License

TODO: Add license information.
