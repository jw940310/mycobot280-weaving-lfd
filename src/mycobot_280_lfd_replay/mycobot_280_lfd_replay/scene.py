"""작업물을 MoveIt 계획 씬에 충돌 객체로 추가 (W5 07.31).

lfd_workpiece SDF는 Gazebo 물리용이라 MoveIt 계획 씬에는 없다. 그래서
avoid_collisions=True로 계획해도 자기충돌만 피하고 시편은 무시된다. 여기서
작업물(작업대+시편)을 CollisionObject로 씬에 넣어야 실제 충돌 회피가 된다.

형상·pose는 model.sdf를 옮긴 것(그쪽이 정본). seam_marker(두께 0.5mm)는
충돌 대상이 아니라 뺀다. 작업물 pose 기본값은 스키마 workpiece 메타와 일치
(g_base + 0.13,-0.06,0.05).

  ros2 run mycobot_280_lfd_replay add_workpiece_scene              # 추가
  ros2 run mycobot_280_lfd_replay add_workpiece_scene --ros-args -p remove:=true
"""
import sys

import rclpy
from moveit_msgs.msg import CollisionObject, PlanningScene
from moveit_msgs.srv import ApplyPlanningScene
from shape_msgs.msg import SolidPrimitive

OBJECT_ID = 'lfd_workpiece'
# model.sdf visual box들: (size(x,y,z), workpiece 프레임 pose(x,y,z))
BOXES = (
    ((0.22, 0.16, 0.04), (0.05, 0.0, -0.023)),    # bench(작업대)
    ((0.10, 0.06, 0.003), (0.04, 0.0, -0.0015)),  # specimen(시편)
)


def workpiece_collision_object(parent_frame, xyz, add=True):
    """작업물 CollisionObject. add=False면 REMOVE 연산."""
    obj = CollisionObject()
    obj.header.frame_id = parent_frame
    obj.id = OBJECT_ID
    obj.pose.position.x, obj.pose.position.y, obj.pose.position.z = (
        float(v) for v in xyz)
    obj.pose.orientation.w = 1.0
    if not add:
        obj.operation = CollisionObject.REMOVE
        return obj
    for size, pose in BOXES:
        prim = SolidPrimitive()
        prim.type = SolidPrimitive.BOX
        prim.dimensions = list(size)
        obj.primitives.append(prim)
        from geometry_msgs.msg import Pose
        p = Pose()
        p.position.x, p.position.y, p.position.z = pose
        p.orientation.w = 1.0
        obj.primitive_poses.append(p)
    obj.operation = CollisionObject.ADD
    return obj


def apply_workpiece(node, parent_frame='g_base', xyz=(0.13, -0.06, 0.05),
                    add=True, timeout=10.0):
    """작업물 충돌 객체를 /apply_planning_scene으로 씬에 반영. 성공 여부 반환."""
    cli = node.create_client(ApplyPlanningScene, '/apply_planning_scene')
    if not cli.wait_for_service(timeout_sec=timeout):
        node.get_logger().error('/apply_planning_scene 없음 — move_group 확인')
        return False
    scene = PlanningScene()
    scene.is_diff = True
    scene.world.collision_objects.append(
        workpiece_collision_object(parent_frame, xyz, add))
    req = ApplyPlanningScene.Request(scene=scene)
    fut = cli.call_async(req)
    rclpy.spin_until_future_complete(node, fut, timeout_sec=timeout)
    ok = fut.done() and fut.result() is not None and fut.result().success
    node.get_logger().info(
        f'작업물 충돌객체 {"추가" if add else "제거"} '
        f'{"성공" if ok else "실패"} (frame={parent_frame}, xyz={xyz})')
    return ok


def main(args=None):
    rclpy.init(args=args)
    node = rclpy.create_node('add_workpiece_scene')
    node.declare_parameter('parent_frame', 'g_base')
    node.declare_parameter('xyz', [0.13, -0.06, 0.05])
    node.declare_parameter('remove', False)
    parent = node.get_parameter('parent_frame').value
    xyz = node.get_parameter('xyz').value
    add = not node.get_parameter('remove').value
    try:
        ok = apply_workpiece(node, parent, tuple(xyz), add)
        return 0 if ok else 1
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    sys.exit(main())
