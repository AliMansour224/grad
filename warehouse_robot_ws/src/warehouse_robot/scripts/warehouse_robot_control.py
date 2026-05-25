#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, PoseWithCovarianceStamped, PoseStamped
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
import math

class WarehouseRobotControl(Node):
    def __init__(self):
        super().__init__('warehouse_robot_control')

        # Initialize action client for navigation
        self._action_client = ActionClient(self, NavigateToPose, 'navigate_to_pose')

        # Publisher for manual control (if needed)
        self.cmd_vel_pub = self.create_publisher(Twist, 'cmd_vel', 10)

        # Subscriber for initial pose (for AMCL)
        self.initial_pose_sub = self.create_subscription(
            PoseWithCovarianceStamped,
            'initialpose',
            self.initial_pose_callback,
            10
        )

        # Timer for checking navigation completion
        self.timer = self.create_timer(1.0, self.check_navigation_status)

        self.get_logger().info('Warehouse Robot Control Node Initialized')
        self.current_goal_handle = None
        self.nav_complete = False

    def initial_pose_callback(self, msg):
        self.get_logger().info('Received initial pose')

    def send_goal(self, x, y, yaw=0.0):
        """Send a navigation goal to the robot"""
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose.header.frame_id = 'map'
        goal_msg.pose.header.stamp = self.get_clock().now().to_msg()

        # Set position
        goal_msg.pose.pose.position.x = float(x)
        goal_msg.pose.pose.position.y = float(y)
        goal_msg.pose.pose.position.z = 0.0

        # Set orientation (yaw only)
        goal_msg.pose.pose.orientation.z = math.sin(yaw / 2.0)
        goal_msg.pose.pose.orientation.w = math.cos(yaw / 2.0)

        self.get_logger().info(f'Sending goal: x={x}, y={y}, yaw={yaw}')

        # Wait for action server
        self._action_client.wait_for_server()

        # Send goal
        self._send_goal_future = self._action_client.send_goal_async(
            goal_msg,
            feedback_callback=self.feedback_callback
        )

        self._send_goal_future.add_done_callback(self.goal_response_callback)

    def goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().info('Goal rejected :(')
            return

        self.get_logger().info('Goal accepted :)')
        self.current_goal_handle = goal_handle

        self._get_result_future = goal_handle.get_result_async()
        self._get_result_future.add_done_callback(self.get_result_callback)

    def feedback_callback(self, feedback_msg):
        feedback = feedback_msg.feedback
        # Optional: log distance remaining
        # self.get_logger().info(f'Distance remaining: {feedback.distance_remaining:.2f} m')

    def get_result_callback(self, future):
        result = future.result().result
        self.get_logger().info('Navigation result received')
        self.nav_complete = True
        self.current_goal_handle = None

    def check_navigation_status(self):
        if self.nav_complete and self.current_goal_handle is None:
            self.get_logger().info('Navigation completed')
            self.nav_complete = False
        elif self.current_goal_handle is not None:
            # Check if goal is still active
            pass

    def cancel_goal(self):
        if self.current_goal_handle is not None:
            self.get_logger().info('Cancelling current goal')
            self.current_goal_handle.cancel_goal_async()

def main(args=None):
    rclpy.init(args=args)
    warehouse_robot_control = WarehouseRobotControl()

    # Example: Send robot to a goal after a delay
    # In a real scenario, this would come from a mission planner or user input
    timer = warehouse_robot_control.create_timer(
        5.0,  # Wait 5 seconds for system to initialize
        lambda: warehouse_robot_control.send_goal(2.0, 1.5, 0.0)
    )

    rclpy.spin(warehouse_robot_control)
    warehouse_robot_control.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()