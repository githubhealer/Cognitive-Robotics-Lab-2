#!/usr/bin/env python3
import time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_srvs.srv import Trigger

class BeetleBotController(Node):
    def __init__(self):
        super().__init__('beetlebot_python_controller')

        # Publisher for robot movement
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel_nav', 10)

        # ARM service
        self.arm_client = self.create_client(Trigger, '/lyra/arm')

        # Wait for ARM service
        self.get_logger().info('Waiting for /lyra/arm service...')
        while not self.arm_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for ARM service...')
        self.get_logger().info('ARM service available.')

    def arm_robot(self):
        request = Trigger.Request()
        future = self.arm_client.call_async(request)
        rclpy.spin_until_future_complete(self, future)
        response = future.result()

        if response.success:
            self.get_logger().info('Robot ARMED successfully.')
            return True

        self.get_logger().error(f'ARM failed: {response.message}')
        return False

    def move(self, linear_x, angular_z, duration):
        msg = Twist()
        msg.linear.x = linear_x
        msg.linear.y = 0.0
        msg.linear.z = 0.0
        msg.angular.x = 0.0
        msg.angular.y = 0.0
        msg.angular.z = angular_z

        start_time = time.time()
        self.get_logger().info(
            f'Moving: linear={linear_x} m/s, angular={angular_z} rad/s'
        )

        # Publish continuously at approximately 10 Hz
        while time.time() - start_time < duration:
            self.cmd_pub.publish(msg)
            rclpy.spin_once(self, timeout_sec=0.05)
            time.sleep(0.05)

        self.stop()

    def stop(self):
        msg = Twist()

        # All velocities zero
        msg.linear.x = 0.0
        msg.linear.y = 0.0
        msg.linear.z = 0.0
        msg.angular.x = 0.0
        msg.angular.y = 0.0
        msg.angular.z = 0.0

        # Send several stop messages
        for _ in range(5):
            self.cmd_pub.publish(msg)
            rclpy.spin_once(self, timeout_sec=0.05)
            time.sleep(0.05)

        self.get_logger().info('STOP')

def main():
    rclpy.init()
    robot = BeetleBotController()

    try:
        # ARM
        if not robot.arm_robot():
            return

        time.sleep(1)

        robot.move(
            linear_x=0.2,
            angular_z=0.0,
            duration=20.0
        )

    except KeyboardInterrupt:
        robot.get_logger().warning('Keyboard interrupt - STOPPING ROBOT')
        robot.stop()

    finally:
        robot.stop()
        robot.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
