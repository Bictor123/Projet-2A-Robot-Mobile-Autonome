#!/usr/bin/env python3
"""Affiche les vitesses publiées par la navigation sur /cmd_vel (lecture seule).

    python3 nav_monitor.py
    python3 nav_monitor.py --ros-args -p topic:=/cmd_vel_nav

Le type du topic (Twist ou TwistStamped) est détecté automatiquement.
"""


def format_twist(twist):
    return (f"linéaire: x={twist.linear.x:+.3f} y={twist.linear.y:+.3f} z={twist.linear.z:+.3f} m/s"
            f" | angulaire: x={twist.angular.x:+.3f} y={twist.angular.y:+.3f} z={twist.angular.z:+.3f} rad/s")


def main(args=None):
    import rclpy
    from geometry_msgs.msg import Twist, TwistStamped
    from rclpy.node import Node

    class NavMonitor(Node):
        def __init__(self):
            super().__init__("nav_monitor")
            self.declare_parameter("topic", "/cmd_vel")
            self.topic = self.get_parameter("topic").value
            self.sub = None
            self.try_subscribe()
            self.timer = self.create_timer(1.0, self.try_subscribe)

        def try_subscribe(self):
            """S'abonne dès que le topic existe, avec son vrai type."""
            if self.sub is not None:
                return
            types = dict(self.get_topic_names_and_types()).get(self.topic, [])
            if any(t.endswith("TwistStamped") for t in types):
                self.sub = self.create_subscription(
                    TwistStamped, self.topic, lambda m: self.show(m.twist), 10)
                kind = "TwistStamped"
            elif any(t.endswith("Twist") for t in types):
                self.sub = self.create_subscription(Twist, self.topic, self.show, 10)
                kind = "Twist"
            else:
                self.get_logger().info(f"En attente du topic {self.topic} ...",
                                       throttle_duration_sec=5.0)
                return
            self.get_logger().info(f"Écoute {self.topic} ({kind})")

        def show(self, twist):
            self.get_logger().info(format_twist(twist))

    rclpy.init(args=args)
    node = NavMonitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
