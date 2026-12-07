Nav2 自动巡逻节点

1. 实验环境

- Ubuntu 24.04 LTS
- ROS 2 Jazzy
- Gazebo Sim
- RViz2
- Python 3.12
- 依赖：Nav2、nav2_msgs、rclpy、action_msgs 及 TurtleBot3 仿真组件

2. 功能介绍

通过 JSON 文件读取巡逻点坐标及目标朝向，使用 NavigateToPose Action 依次执行导航任务。只有当前目标导航成功后，才会发送下一个目标。遇到失败、取消或超时时停止巡逻。

3. 启动仿真

在终端加载 ROS 环境：

source /opt/ros/jazzy/setup.bash

启动仿真：

ros2 launch nav2_bringup tb3_simulation_launch.py headless:=False use_sim_time:=True

在 RViz 中完成初始位姿设置，确认导航系统处于 active 状态。

4. 运行方法

无需额外构建，直接使用 Python 运行。

进入作业目录：

cd ~/training/04-nav2

正常巡逻：

python3 patrol_node/patrol.py config/patrol_abc.json --ros-args -p use_sim_time:=true

修改巡逻顺序：

python3 patrol_node/patrol.py config/patrol_changed.json --ros-args -p use_sim_time:=true

不可达目标测试：

python3 patrol_node/patrol.py config/patrol_blocked.json --ros-args -p use_sim_time:=true

5. JSON 参数说明

- name：巡逻点名称
- x：地图 X 坐标，单位为米
- y：地图 Y 坐标，单位为米
- yaw_deg：目标朝向，单位为度

6. 失败处理

程序检查 Action 最终状态。若导航失败或取消，则停止巡逻；若单点导航超过 240 秒，则请求取消任务。

7. 实验结果

- 正常巡逻：A → B → C，全部成功。
- 修改顺序：A → C → B，全部成功。
- 不可达目标：A 成功，B 返回 FAILED (aborted)，程序停止，未执行 C 点。


