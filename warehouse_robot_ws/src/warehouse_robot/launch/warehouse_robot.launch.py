import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, Command
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    # Declare arguments
    declared_arguments = []
    declared_arguments.append(
        DeclareLaunchArgument(
            "use_sim_time",
            default_value="false",
            description="Use simulation (Gazebo) clock if true",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "slam_params_file",
            default_value=PathJoinSubstitution(
                [FindPackageShare("warehouse_robot"), "config", "slam_params.yaml"]
            ),
            description="Full path to the ROS2 parameters file to use for the slam_toolbox node",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "nav2_params_file",
            default_value=PathJoinSubstitution(
                [FindPackageShare("warehouse_robot"), "config", "nav2_params.yaml"]
            ),
            description="Full path to the ROS2 parameters file to use for navigation",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "map",
            default_value="",
            description="Full path to map yaml file to load",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "enable_yolo",
            default_value="false",
            description="Enable YOLO object detection",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "yolo_model_path",
            default_value="yolov8n.pt",
            description="Path to YOLO model file",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "yolo_confidence",
            default_value="0.5",
            description="Confidence threshold for YOLO detections",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "camera_topic",
            default_value="/camera/image_raw",
            description="Camera image topic for YOLO detection",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "start_robot_state_publisher",
            default_value="true",
            description="Whether to start the robot state publisher",
        )
    )

    # Set environment variables
    set_env_vars = SetEnvironmentVariable("RCUTILS_LOGGING_BUFFERED_STREAM", "1")

    # Get the launch configurations
    use_sim_time = LaunchConfiguration("use_sim_time")
    slam_params_file = LaunchConfiguration("slam_params_file")
    nav2_params_file = LaunchConfiguration("nav2_params_file")
    map_yaml_file = LaunchConfiguration("map")
    enable_yolo = LaunchConfiguration("enable_yolo")
    yolo_model_path = LaunchConfiguration("yolo_model_path")
    yolo_confidence = LaunchConfiguration("yolo_confidence")
    camera_topic = LaunchConfiguration("camera_topic")
    start_robot_state_publisher = LaunchConfiguration("start_robot_state_publisher")

    # Robot State Publisher (conditionally started)
    robot_state_publisher_node = Node(
        condition=IfCondition(start_robot_state_publisher),
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[
            {
                "use_sim_time": use_sim_time,
                "robot_description": Command([
                    "xacro ",
                    PathJoinSubstitution([
                        FindPackageShare("warehouse_robot"),
                        "urdf",
                        "warehouse_robot.urdf.xacro"
                    ])
                ])
            }
        ],
    )

    # SLAM Toolbox
    slam_toolbox = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare("slam_toolbox"),
                "launch",
                "online_async_launch.py"
            ])
        ),
        launch_arguments={
            "use_sim_time": use_sim_time,
            "slam_params_file": slam_params_file,
        }.items(),
    )

    # Navigation2
    nav2_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare("nav2_bringup"),
                "launch",
                "bringup_launch.py"
            ])
        ),
        launch_arguments={
            "use_sim_time": use_sim_time,
            "map": map_yaml_file,
            "params_file": nav2_params_file,
        }.items(),
    )

    # YOLO Detector (conditionally launched)
    yolo_detector_node = Node(
        condition=IfCondition(enable_yolo),
        package="warehouse_robot",
        executable="yolo_detector.py",
        name="yolo_detector",
        output="screen",
        parameters=[
            {
                "model_path": yolo_model_path,
                "confidence_threshold": yolo_confidence,
                "image_topic": camera_topic,
                "use_gpu": True,
            }
        ],
    )

    # Create the launch description and populate
    ld = LaunchDescription(declared_arguments)
    ld.add_action(set_env_vars)
    ld.add_action(robot_state_publisher_node)
    ld.add_action(slam_toolbox)
    ld.add_action(nav2_bringup)
    ld.add_action(yolo_detector_node)

    return ld