import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, ExecuteProcess, RegisterEventHandler
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare

def get_gazebo_env():
    env = os.environ.copy()
    for key in [
        'XDG_DATA_DIRS',
        'GIO_MODULE_DIR',
        'GTK_PATH',
        'GTK_EXE_PREFIX',
        'LOCPATH',
        'GDK_BACKEND_VSCODE_SNAP_ORIG',
        'GIO_MODULE_DIR_VSCODE_SNAP_ORIG',
        'GTK_PATH_VSCODE_SNAP_ORIG',
        'LOCPATH_VSCODE_SNAP_ORIG',
        'XDG_CONFIG_DIRS_VSCODE_SNAP_ORIG',
        'XDG_DATA_DIRS_VSCODE_SNAP_ORIG',
        'VSCODE_GIT_ASKPASS_MAIN',
        'VSCODE_GIT_ASKPASS_NODE',
    ]:
        env.pop(key, None)
    return env


def generate_launch_description():
    # Declare arguments
    declared_arguments = []
    declared_arguments.append(
        DeclareLaunchArgument(
            "world",
            default_value=PathJoinSubstitution(
                [FindPackageShare("warehouse_robot_simulation"), "worlds", "empty_warehouse.world"]
            ),
            description="Full path to world model file to load",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "use_sim_time",
            default_value="true",
            description="Use simulation (Gazebo) clock if true",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "gui",
            default_value="true",
            description="Set to 'false' to run headless.",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "start_rviz",
            default_value="false",
            description="Start RViz2 automatically with this launch file.",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "enable_slam",
            default_value="false",
            description="Enable SLAM Toolbox for mapping",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "enable_nav2",
            default_value="false",
            description="Enable Navigation2",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "map_yaml_file",
            default_value="",
            description="Full path to map yaml file to load for navigation",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "enable_yolo",
            default_value="false",
            description="Enable YOLO object detection",
        )
    )

    # Get the launch configurations
    world = LaunchConfiguration("world")
    use_sim_time = LaunchConfiguration("use_sim_time")
    gui = LaunchConfiguration("gui")
    start_rviz = LaunchConfiguration("start_rviz")
    enable_slam = LaunchConfiguration("enable_slam")
    enable_nav2 = LaunchConfiguration("enable_nav2")
    map_yaml_file = LaunchConfiguration("map_yaml_file")
    enable_yolo = LaunchConfiguration("enable_yolo")

    # Get URDF via xacro
    robot_description_content = Command([
        FindExecutable(name="xacro"),
        " ",
        PathJoinSubstitution([
            FindPackageShare("warehouse_robot_simulation"),
            "urdf",
            "warehouse_robot.gazebo.xacro"
        ])
    ])
    robot_description = {
        "robot_description": ParameterValue(
            robot_description_content,
            value_type=str,
        )
    }

    # Robot State Publisher
    robot_state_publisher_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="both",
        parameters=[robot_description,
                    {"use_sim_time": use_sim_time}],
    )

    # Joint State Broadcaster
    joint_state_broadcaster_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_state_broadcaster",
                   "--controller-manager", "/controller_manager"],
    )

    # Diff Drive Controller
    diff_drive_controller_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["diff_drive_controller",
                   "--controller-manager", "/controller_manager"],
    )

    # Delay start of joint_state_broadcaster after robot_state_publisher
    delay_joint_state_broadcaster_after_robot_state_publisher = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=robot_state_publisher_node,
            on_exit=[joint_state_broadcaster_spawner],
        )
    )

    # Delay start of diff_drive_controller after joint_state_broadcaster
    delay_diff_drive_controller_after_joint_state_broadcaster = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=joint_state_broadcaster_spawner,
            on_exit=[diff_drive_controller_spawner],
        )
    )

    # Gazebo
    gazebo = ExecuteProcess(
        cmd=[FindExecutable(name='gz'), 'sim', '-v', '4', '-r', world],  # Using Gazebo Ignition (gz sim) for ROS2
        output='screen',
        condition=IfCondition(gui),
        env=get_gazebo_env(),
    )

    gazebo_headless = ExecuteProcess(
        cmd=[FindExecutable(name='gz'), 'sim', '-v', '4', '-r', world, '--headless-rendering'],
        output='screen',
        condition=UnlessCondition(gui),
        env=get_gazebo_env(),
    )

    # Spawn the robot in Gazebo
    spawn_entity = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-name', 'warehouse_robot',
                   '-string', robot_description_content,
                   '-x', '0.0',
                   '-y', '0.0',
                   '-z', '0.1'],
        output='screen',
    )

    # SLAM Toolbox (conditionally launched)
    slam_toolbox = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare("slam_toolbox"),
                "launch",
                "online_async_launch.py"
            ])
        ),
        condition=IfCondition(enable_slam),
        launch_arguments={
            "use_sim_time": use_sim_time,
            "slam_params_file": PathJoinSubstitution([
                FindPackageShare("warehouse_robot"),
                "config",
                "slam_params.yaml"
            ]),
        }.items(),
    )

    # Navigation2 (conditionally launched)
    nav2_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare("nav2_bringup"),
                "launch",
                "bringup_launch.py"
            ])
        ),
        condition=IfCondition(enable_nav2),
        launch_arguments={
            "use_sim_time": use_sim_time,
            "map": map_yaml_file,
            "params_file": PathJoinSubstitution([
                FindPackageShare("warehouse_robot"),
                "config",
                "nav2_params.yaml"
            ]),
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
                "model_path": "yolov8n.pt",
                "confidence_threshold": 0.5,
                "image_topic": "/camera/image_raw",
                "use_gpu": True,
            }
        ],
    )

    # RViz
    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="log",
        arguments=["-d", PathJoinSubstitution(
            [FindPackageShare("warehouse_robot_simulation"), "rviz", "warehouse_robot.rviz"])]
        if (os.path.exists(os.path.join(
            os.path.dirname(__file__), "..", "rviz", "warehouse_robot.rviz"))) else [],
        condition=IfCondition(start_rviz),
    )

    # Create the launch description and populate
    nodes = [
        gazebo,
        robot_state_publisher_node,
        spawn_entity,
        delay_joint_state_broadcaster_after_robot_state_publisher,
        delay_diff_drive_controller_after_joint_state_broadcaster,
        slam_toolbox,
        nav2_bringup,
        yolo_detector_node,
        rviz_node,
    ]

    return LaunchDescription(declared_arguments + nodes)