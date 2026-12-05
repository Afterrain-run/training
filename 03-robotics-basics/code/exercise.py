"""基础作业完成前两个函数，进阶作业完成第三个函数。距离 m，角度 rad。"""
import math
from robotics_demo import rotate2d


def optical_to_link(point_optical):
    """理想共原点安装：光学 X右Y下Z前 → link X前Y左Z上。"""
    x, y, z = point_optical
    return z, -x, -y


def aim_angles(point_reference):
    """输入固定瞄准参考系中的三维点，返回 (yaw, elevation)，均为 rad。"""
    x, y, z = point_reference
    if not all(math.isfinite(value) for value in (x, y, z)):
        raise ValueError("Coordinates must be finite")
    horizontal = math.hypot(x, y)
    if horizontal <= 1e-12:
        raise ValueError("Horizontal distance is too small")
    return math.atan2(y, x), math.atan2(z, horizontal)


def small_yaw_to_base(point_small, big_yaw, small_yaw, small_offset, big_offset):
    """将小 yaw 中的三维点换到底盘中，返回 (x, y, z)。"""
    xs, ys, zs = point_small
    dxs, dys, dzs = small_offset
    dxb, dyb, dzb = big_offset

    # 第一步：小 yaw 旋转 + small_offset，得到大 yaw 平台 L 中的点
    xl, yl = rotate2d(xs, ys, small_yaw)
    xl += dxs
    yl += dys
    zl = zs + dzs

    # 第二步：大 yaw 旋转 + big_offset，得到底盘 B 中的点
    xb, yb = rotate2d(xl, yl, big_yaw)
    return xb + dxb, yb + dyb, zl + dzb
