#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Range
from geometry_msgs.msg import Twist
import math

class UltrasonicAvoidance(Node):
    def __init__(self):
        super().__init__('ultrasonic_avoidance')

        # Parameters
        self.declare_parameter('safe_distance', 0.3)  # meters
        self.declare_parameter('slow_distance', 0.8)  # meters
        self.declare_parameter('max_linear_speed', 0.5)  # m/s
        self.declare_parameter('base_linear_speed', 0.3)  # m/s

        self.safe_distance = self.get_parameter('safe_distance').get_parameter_value().double_value
        self.slow_distance = self.get_parameter('slow_distance').get_parameter_value().double_value
        self.max_linear_speed = self.get_parameter('max_linear_speed').get_parameter_value().double_value
        self.base_linear_speed = self.get_parameter('base_linear_speed').get_parameter_value().double_value

        # State
        self.left_range = float('inf')
        self.right_range = float('inf')
        self.front_left_range = float('inf')
        self.front_right_range = float('inf')

        # Subscribers for ultrasonic sensors
        # Adjust topic names based on your actual ultrasonic sensor drivers
        self.ultrasonic_subs = []

        # Example topics - you'll need to adjust these to match your hardware
        ultrasonic_topics = [
            ('/ultrasonic/front_left', self.front_left_callback),
            ('/ultrasonic/front_right', self.front_right_callback),
            ('/ultrasonic/left', self.left_callback),
            ('/ultrasonic/right', self.right_callback),
        ]

        for topic, callback in ultrasonic_topics:
            sub = self.create_subscription(Range, topic, callback, 10)
            self.ultrasonic_subs.append(sub)

        # Publisher for cmd_vel (we'll modify the cmd_vel based on obstacles)
        # In a real implementation, you might want to use a middleware or modify the navigation cmd_vel
        # For simplicity, this example publishes directly to cmd_vel
        # A better approach would be to use ros2 nodelet or modify the nav2 cmd_vel
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel_raw', 10)

        # Subscribe to the navigation cmd_vel to modify it
        self.nav_cmd_vel_sub = self.create_subscription(
            Twist, '/cmd_vel_nav', self.nav_cmd_vel_callback, 10)

        # Timer for publishing modified cmd_vel
        self.timer = self.create_timer(0.1, self.timer_callback)

        self.last_nav_cmd_vel = Twist()
        self.has_received_nav_cmd = False

        self.get_logger().info('Ultrasonic avoidance node initialized')

    def front_left_callback(self, msg):
        self.front_left_range = msg.range

    def front_right_callback(self, msg):
        self.front_right_range = msg.range

    def left_callback(self, msg):
        self.left_range = msg.range

    def right_callback(self, msg):
        self.right_range = msg.range

    def nav_cmd_vel_callback(self, msg):
        self.last_nav_cmd_vel = msg
        self.has_received_nav_cmd = True

    def timer_callback(self):
        if not self.has_received_nav_cmd:
            # No navigation command yet, just publish zero
            twist = Twist()
            self.cmd_vel_pub.publish(twist)
            return

        # Start with the navigation command
        twist = Twist()
        twist.linear.x = self.last_nav_cmd_vel.linear.x
        twist.linear.y = self.last_nav_cmd_vel.linear.y
        twist.linear.z = self.last_nav_cmd_vel.linear.z
        twist.angular.x = self.last_nav_cmd_vel.angular.x
        twist.angular.y = self.last_nav_cmd_vel.angular.y
        twist.angular.z = self.last_nav_cmd_vel.angular.z

        # Apply ultrasonic obstacle avoidance
        # Simple strategy: if obstacle too close, reduce speed or stop
        min_front = min(self.front_left_range, self.front_right_range)
        min_side = min(self.left_range, self.right_range)

        # If front obstacle is too close, stop or go backward
        if min_front < self.safe_distance:
            self.get_logger().warn(f'Front obstacle too close: {min_front:.2f}m')
            twist.linear.x = 0.0  # Stop
            # Could also add backward movement or turning here
        elif min_front < self.slow_distance:
            # Slow down proportionally
            slow_factor = (min_front - self.safe_distance) / (self.slow_distance - self.safe_distance)
            slow_factor = max(0.0, min(1.0, slow_factor))
            twist.linear.x *= slow_factor
            self.get_logger().info(f'Slowing down due to front obstacle: {min_front:.2f}m, factor: {slow_factor:.2f}')

        # Optional: Add side obstacle avoidance for turning
        # This is more complex and would require modifying angular velocity based on side obstacles

        # Publish the modified command
        self.cmd_vel_pub.publish(twist)

    def get_range_str(self, range_val):
        if range_val == float('inf'):
            return "inf"
        else:
            return f"{range_val:.2f}"

def main(args=None):
    rclpy.init(args=args)
    ultrasonic_avoidance = UltrasonicAvoidance()
    rclpy.spin(ultrasonic_avoidance)
    ultrasonic_avoidance.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()