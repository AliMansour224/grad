# Building and Running the Warehouse Robot ROS2 Package

## Prerequisites

- Ubuntu 24.04
- ROS2 Jazzy Jalisco installed
  - Follow the installation guide: https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debians.html
  - Make sure to source the setup file: `source /opt/ros/jazzy/setup.bash`

## Steps

### 1. Create the Workspace (if not already done)

```bash
mkdir -p ~/warehouse_robot_ws/src
cd ~/warehouse_robot_ws
```

### 2. Copy the Package Source

Copy the `warehouse_robot` directory (the one we created) into the `src` folder:
```bash
# Assuming you have the package in a directory on your Windows machine that is accessible in WSL
# For example, if you are using WSL and the files are in /mnt/c/Users/lenovo/Desktop/mesh/warehouse_robot_ws/src/warehouse_robot:
cp -r /mnt/c/Users/lenovo/Desktop/mesh/warehouse_robot_ws/src/warehouse_robot ~/warehouse_robot_ws/src/
```

### 3. Install Dependencies

Use rosdep to install the required ROS2 packages:
```bash
cd ~/warehouse_robot_ws
rosdep install --from-paths src --ignore-src -r -y
```

Note: You may need to initialize rosdep first:
```bash
sudo rosdep init
rosdep update
```

### 4. Build the Workspace

```bash
colcon build
```

### 5. Source the Setup File

```bash
source install/setup.bash
```

### 6. Launch the Robot

To start the robot with SLAM and Navigation2:
```bash
ros2 launch warehouse_robot warehouse_robot.launch.py
```

This will:
   - Start the robot_state_publisher
   - Start SLAM Toolbox (online_async mode)
   - Start Navigation2

### 7. Using the Control Node (Optional)

In a separate terminal, source the setup file and run the control node:
```bash
source install/setup.bash
ros2 run warehouse_robot warehouse_robot_control.py
```

By default, it will send a goal to (x=2.0, y=1.5, yaw=0.0) after 5 seconds.

### 8. Visualizing in RViz2 (Optional)

You can open RViz2 to visualize the robot, map, and navigation:
```bash
rviz2
```
Then add the desired displays (Map, RobotModel, LaserScan, etc.) and set the fixed frame to `map` or `odom`.

## Next Steps

1. **Connect Your Sensors**: Launch the appropriate drivers for your lidar, camera, ultrasonic, IMU, and encoders. Ensure they publish to the topics and frames defined in the URDF.
   - The URDF expects:
     - Lidar on `/scan` (or adjust the SLAM parameters) and frame `laser_frame`
     - Camera on relevant topics (e.g., `/image_raw`) and frame `camera_frame`
     - Ultrasonic sensors publishing to topics like `/ultrasonic/front_left` and `/ultrasonic/front_right` (you may need to create a node to convert to ROS2 messages)
     - IMU publishing to `/imu` and frame `imu_frame`
     - Encoders: The joint_state_publisher should publish the wheel joint states to `/joint_states` (if you have motor controllers publishing joint states, you can use that instead).

2. **Build a Map**: Drive the robot around (using teleop_twist_joy or the control node) to build a map with SLAM. You can then save the map using the map_server.

3. **Navigate with a Saved Map**: Once you have a map, you can use it for navigation by specifying the map file in the launch file:
   ```bash
   ros2 launch warehouse_robot warehouse_robot.launch.py map:=/path/to/your/map.yaml
   ```

4. **Obstacle Avoidance**: Consider adding a node that subscribes to ultrasonic ranges and publishes velocity commands to avoid obstacles when they are too close.

5. **Customize Parameters**: Tune the SLAM and Navigation2 parameters in `config/slam_params.yaml` and `config/nav2_params.yaml` for your specific robot and environment.

## Troubleshooting

- If you encounter issues with missing dependencies, check the output of `rosdep install` and install any missing packages manually.
- If the robot does not move, check that the odometry is being published and that the navigation stack is receiving it.
- Check the TF tree with `ros2 run tf2_tools view_frames` and ensure all frames are connected.

## Note

This package provides a base. You will need to adapt it to your specific hardware and requirements.
