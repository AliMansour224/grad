#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSHistoryPolicy
from sensor_msgs.msg import JointState
from nav_msgs.msg import Odometry
from geometry_msgs.msg import TransformStamped, Quaternion
import tf2_ros
import math
import numpy as np

class OdometryNode(Node):
    def __init__(self):
        super().__init__('odometry_node')

        # Parameters
        self.declare_parameter('wheel_radius', 0.05)
        self.declare_parameter('track_width', 0.3)
        self.declare_parameter('base_frame_id', 'base_link')
        self.declare_parameter('odom_frame_id', 'odom')

        self.wheel_radius = self.get_parameter('wheel_radius').get_parameter_value().double_value
        self.track_width = self.get_parameter('track_width').get_parameter_value().double_value
        self.base_frame_id = self.get_parameter('base_frame_id').get_parameter_value().string_value
        self.odom_frame_id = self.get_parameter('odom_frame_id').get_parameter_value().string_value

        # State
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0
        self.left_wheel_pos = 0.0
        self.right_wheel_pos = 0.0
        self.left_wheel_vel = 0.0
        self.right_wheel_vel = 0.0
        self.last_time = self.get_clock().now()

        # QoS profile for reliable communication
        qos_profile = QoSProfile(
            reliability=QoSReliabilityPolicy.RELIABLE,
            history=QoSHistoryPolicy.KEEP_LAST,
            depth=10
        )

        # Subscribers
        self.joint_state_sub = self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_state_callback,
            qos_profile
        )

        # Publishers
        self.odom_pub = self.create_publisher(Odometry, '/odom', qos_profile)

        # TF broadcaster
        self.tf_broadcaster = tf2_ros.TransformBroadcaster(self)

        self.get_logger().info('Odometry node initialized')

    def joint_state_callback(self, msg):
        # Extract wheel joint states
        left_idx = -1
        right_idx = -1
        for i, name in enumerate(msg.name):
            if name == 'left_wheel_joint':
                left_idx = i
            elif name == 'right_wheel_joint':
                right_idx = i

        if left_idx == -1 or right_idx == -1:
            self.get_logger().warn('Could not find wheel joints in joint state')
            return

        # Get current wheel positions and velocities
        left_pos = msg.position[left_idx]
        right_pos = msg.position[right_idx]
        left_vel = msg.velocity[left_idx] if len(msg.velocity) > left_idx else 0.0
        right_vel = msg.velocity[right_idx] if len(msg.velocity) > right_idx else 0.0

        # Calculate delta time
        current_time = self.get_clock().now()
        dt = (current_time - self.last_time).nanoseconds / 1e9
        self.last_time = current_time

        if dt <= 0.0:
            return

        # Calculate wheel deltas
        d_left = left_pos - self.left_wheel_pos
        d_right = right_pos - self.right_wheel_pos

        # Calculate linear and angular displacement
        d_s = self.wheel_radius * (d_right + d_left) / 2.0
        d_theta = self.wheel_radius * (d_right - d_left) / self.track_width

        # Update pose
        self.x += d_s * math.cos(self.theta + d_theta / 2.0)
        self.y += d_s * math.sin(self.theta + d_theta / 2.0)
        self.theta += d_theta

        # Calculate velocities
        vx = self.wheel_radius * (right_vel + left_vel) / 2.0
        vth = self.wheel_radius * (right_vel - left_vel) / self.track_width

        # Publish odometry message
        odom = Odometry()
        odom.header.stamp = current_time.to_msg()
        odom.header.frame_id = self.odom_frame_id
        odom.child_frame_id = self.base_frame_id

        # Set position
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.position.z = 0.0
        odom.pose.pose.orientation = self.euler_to_quaternion(0, 0, self.theta)

        # Set velocity
        odom.twist.twist.linear.x = vx
        odom.twist.twist.linear.y = 0.0
        odom.twist.twist.angular.z = vth

        self.odom_pub.publish(odom)

        # Publish TF
        t = TransformStamped()
        t.header.stamp = current_time.to_msg()
        t.header.frame_id = self.odom_frame_id
        t.child_frame_id = self.base_frame_id
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y
        t.transform.translation.z = 0.0
        t.transform.rotation = self.euler_to_quaternion(0, 0, self.theta)

        self.tf_broadcaster.sendTransform(t)

        # Update wheel positions for next iteration
        self.left_wheel_pos = left_pos
        self.right_wheel_pos = right_pos

    def euler_to_quaternion(self, roll, pitch, yaw):
        qx = math.sin(roll/2) * math.cos(pitch/2) * math.cos(yaw/2) - math.cos(roll/2) * math.sin(pitch/2) * math.sin(yaw/2)
        qy = math.cos(roll/2) * math.sin(pitch/2) * math.cos(yaw/2) + math.sin(roll/2) * math.cos(pitch/2) * math.sin(yaw/2)
        qz = math.cos(roll/2) * math.cos(pitch/2) * math.sin(yaw/2) - math.sin(roll/2) * math.sin(pitch/2) * math.cos(yaw/2)
        qw = math.cos(roll/2) * math.cos(pitch/2) * math.cos(yaw/2) + math.sin(roll/2) * math.sin(pitch/2) * math.sin(yaw/2)
        return Quaternion(x=qx, y=qy, z=qz, w=qw)

def main(args=None):
    rclpy.init(args=args)
    node = OdometryNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()