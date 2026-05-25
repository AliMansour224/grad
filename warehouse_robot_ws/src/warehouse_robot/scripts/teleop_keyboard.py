#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import sys
import termios
import tty

class TeleopKeyboard(Node):
    def __init__(self):
        super().__init__('teleop_keyboard')
        self.publisher_ = self.create_publisher(Twist, 'cmd_vel', 10)
        self.timer = self.create_timer(0.1, self.timer_callback)
        self.speed = 0.5
        self.turn = 1.0
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0
        self.th = 0.0
        self.status = 0
        self.get_logger().info("Teleop keyboard control started. Use WASD keys to move, Q/E to rotate, Space to stop.")
        self.print_instructions()

    def print_instructions(self):
        msg = """
Reading from the keyboard and Publishing to Twist!
---------------------------
Moving around:
   U    I    O
   J    K    L
   M    ,    .

For Holonomic mode (strafing), hold down the shift key:
---------------------------
   U    I    O
   J    K    L
   M    ,    .

t : up (+z)
b : down (-z)

anything else : stop

q/z : increase/decrease max speeds by 10%
w/x : increase/decrease only linear speed by 10%
e/c : increase/decrease only angular speed by 10%

CTRL-C to quit
"""
        self.get_logger().info(msg)

    def vels(self, speed, turn):
        return "currently:\tspeed %s\tturn %s " % (speed, turn)

    def timer_callback(self):
        key = self.get_key()
        if key == 'w':
            self.x = 1.0
            self.y = 0.0
            self.z = 0.0
            self.th = 0.0
        elif key == 'x':
            self.x = -1.0
            self.y = 0.0
            self.z = 0.0
            self.th = 0.0
        elif key == 'a':
            self.x = 0.0
            self.y = 0.0
            self.z = 0.0
            self.th = 1.0
        elif key == 'd':
            self.x = 0.0
            self.y = 0.0
            self.z = 0.0
            self.th = -1.0
        elif key == 'q':
            self.x = 0.0
            self.y = 1.0
            self.z = 0.0
            self.th = 0.0
        elif key == 'e':
            self.x = 0.0
            self.y = -1.0
            self.z = 0.0
            self.th = 0.0
        elif key == ' ' or key == 'k':
            self.x = 0.0
            self.y = 0.0
            self.z = 0.0
            self.th = 0.0
        elif key == 't':
            self.z = 1.0
        elif key == 'b':
            self.z = -1.0
        elif key == 'Q':
            self.x = 0.0
            self.y = 0.0
            self.z = 0.0
            self.th = 0.0
        elif key == '\x03':  # Ctrl-C
            self.get_logger().info("Shutting down teleop keyboard")
            rclpy.shutdown()
            return
        else:
            self.x = 0.0
            self.y = 0.0
            self.z = 0.0
            self.th = 0.0
            if (key == '\x03'):
                self.get_logger().info("Shutting down teleop keyboard")
                rclpy.shutdown()
                return

        twist = Twist()
        twist.linear.x = self.x * self.speed
        twist.linear.y = self.y * self.speed
        twist.linear.z = self.z * self.speed
        twist.angular.x = 0.0
        twist.angular.y = 0.0
        twist.angular.z = self.th * self.turn
        self.publisher_.publish(twist)

    def get_key(self):
        tty.setraw(sys.stdin.fileno())
        select.select([sys.stdin], [], [], 0)
        key = sys.stdin.read(1)
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
        return key

def main(args=None):
    global settings
    rclpy.init(args=args)
    settings = termios.tcgetattr(sys.stdin)
    teleop_keyboard = TeleopKeyboard()
    rclpy.spin(teleop_keyboard)
    teleop_keyboard.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()