
import argparse
import json
import math
import sys
import time

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.utilities import remove_ros_args


def load_points(path):
    with open(path, encoding="utf-8") as file:
        points = json.load(file)["points"]

    if not points:
        raise ValueError("points is empty")

    for point in points:
        if not point["name"] or not all(
            math.isfinite(point[key])
            for key in ("x", "y", "yaw_deg")
        ):
            raise ValueError(f"Invalid point: {point}")

    return points


def wait_result(node, future, timeout_sec):
    rclpy.spin_until_future_complete(
        node, future, timeout_sec=timeout_sec
    )
    if not future.done():
        raise TimeoutError("Action request timed out")
    return future.result()


def navigate(node, client, point):
    goal = NavigateToPose.Goal()
    goal.pose.header.frame_id = "map"
    goal.pose.header.stamp = node.get_clock().now().to_msg()

    goal.pose.pose.position.x = float(point["x"])
    goal.pose.pose.position.y = float(point["y"])

    half_yaw = math.radians(point["yaw_deg"]) / 2
    goal.pose.pose.orientation.z = math.sin(half_yaw)
    goal.pose.pose.orientation.w = math.cos(half_yaw)

    handle = wait_result(
        node, client.send_goal_async(goal), 10.0
    )

    if not handle.accepted:
        return "FAILED (goal rejected)"

    result_future = handle.get_result_async()

    try:
        status = wait_result(
            node, result_future, 240.0
        ).status

    except TimeoutError:
        node.get_logger().warn(
            "Navigation timed out. Requesting cancellation."
        )

        wait_result(
            node, handle.cancel_goal_async(), 5.0
        )

        status = wait_result(
            node, result_future, 10.0
        ).status

        if status == GoalStatus.STATUS_CANCELED:
            return "CANCELED (timeout)"

        return f"FAILED (timeout, terminal status {status})"

    if status == GoalStatus.STATUS_SUCCEEDED:
        return "SUCCEEDED"

    if status == GoalStatus.STATUS_CANCELED:
        return "CANCELED"

    if status == GoalStatus.STATUS_ABORTED:
        return "FAILED (aborted)"

    return f"FAILED (unexpected status {status})"


def main():
    parser = argparse.ArgumentParser(
        description="Run a Nav2 patrol in simulation."
    )
    parser.add_argument(
        "config",
        help="Path to the JSON file with patrol points"
    )
    args = parser.parse_args(remove_ros_args(sys.argv)[1:])

    try:
        points = load_points(args.config)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Invalid config: {exc}", file=sys.stderr)
        return 2

    rclpy.init()
    node = Node("training_patrol")
    client = ActionClient(
        node, NavigateToPose, "navigate_to_pose"
    )

    try:
        if not client.wait_for_server(timeout_sec=10.0):
            print("FAILED: NavigateToPose server unavailable", flush=True)
            return 1

        deadline = time.monotonic() + 5.0

        while node.get_clock().now().nanoseconds == 0:
            if time.monotonic() >= deadline:
                print("FAILED: no simulation clock", flush=True)
                return 1
            rclpy.spin_once(node, timeout_sec=0.2)

        print(f"Config: {args.config}", flush=True)

        for point in points:
            name = point["name"]
            print(f"{name} -> ({point['x']}, {point['y']})", flush=True)

            try:
                result = navigate(node, client, point)
            except TimeoutError as exc:
                result = f"FAILED ({exc})"

            print(f"{name}: {result}", flush=True)

            if result != "SUCCEEDED":
                print(f"Patrol stopped at {name}", flush=True)
                return 1

        print("All patrol points reached", flush=True)
        return 0

    finally:
        client.destroy()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    sys.exit(main())
