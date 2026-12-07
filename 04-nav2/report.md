# Nav2 作业报告

- 姓名：张家润
- 学号：26325350
- 完成的作业项：A1、A2、B、C、D1、D2、选做自动巡逻节点
- 实验环境：Ubuntu 24.04.4 LTS、ROS 2 Jazzy、Gazebo Sim、RViz2（与手册的 Humble + Gazebo Classic 环境不同，以下以实际环境为准）

## A. 跑通导航与动态避障观察

### 基础导航

启动 TurtleBot3 仿真后，先使用 RViz 的 `2D Pose Estimate` 设置初始位姿，再用 `Nav2 Goal` 指定目标位置和朝向。AMCL 需要初始位姿作为定位起点，通过激光扫描与已知地图匹配来估计机器人位姿，并发布 `map → odom` 坐标变换，使规划器能够在统一的地图坐标系下处理机器人当前位置和导航目标。

实验初期，AMCL 已激活，但 Planner Server 和 BT Navigator 仍处于 inactive 状态。检查 `/clock`、`odom → base_link` 和 `map → odom` 后，重新启动仿真并及时设置初始位姿，导航节点随后均进入 active 状态。基础导航录屏中，机器人能够自主运动，RViz 最终显示 `reached`，恢复行为次数为 0。

![A1 导航过程](images/a1_navigation.png)

![A1 到达目标](images/a1_reached.png)

### 动态放障

在机器人执行导航任务期间，通过 Gazebo Sim 的 `/world/default/create` 服务动态生成一个静态 SDF 方块，尺寸为 0.15 × 0.15 × 0.30 m，生成位置为世界坐标 (-0.562, 0.487, 0)。服务返回 `data: true`。

观察到新增障碍物附近的代价区域变化，导航路径发生调整，并出现恢复行为。最终 RViz 显示 `reached`，导航耗时约 69 s，恢复行为次数为 6。Global Costmap 为全局路径规划提供障碍物代价信息；Local Costmap 描述机器人附近的障碍物及通行代价，用于局部控制和避障。本次录屏中两层显示重叠，无法可靠判断哪个代价地图先更新，也无法单独确认每一次全局重规划，因此不对更新先后作确定结论。

![放障前](images/a2_before.png)

![放障后](images/a2_obstacle.png)

![动态放障后到达目标](images/a2_reached.png)

## B. Costmap 膨胀半径对照实验

使用 Jazzy 的系统参数文件作为基础，准备 `config/nav2_r035.yaml` 与 `config/nav2_r085.yaml`。通过 `diff -u` 确认两份文件只有全局 `inflation_layer.inflation_radius` 一处差异。局部膨胀半径均为 0.70 m，`cost_scaling_factor` 均为 3.0。两轮使用相同的干净场景、仿真出生位置和导航目标，不额外添加障碍物。

| 实验参数 | 第一组 | 第二组 |
| --- | ---: | ---: |
| 全局膨胀半径（m） | 0.35 | 0.85 |
| 局部膨胀半径（m） | 0.70 | 0.70 |
| AMCL 起点 X（m） | -1.9570 | -1.9504 |
| AMCL 起点 Y（m） | -0.5407 | -0.5453 |
| AMCL 起始朝向（°） | -0.373 | -0.288 |
| 目标 X（m） | 1.8267 | 1.8267 |
| 目标 Y（m） | 0.5334 | 0.5334 |
| 目标朝向（°） | 0 | 0 |

两组 AMCL 起始位置估计差约 8.1 mm，朝向估计差约 0.086°。使用相同的 NavigateToPose Action 目标，尽量保证实验条件一致。

### 0.35 m

使用 `nav2_r035.yaml` 启动仿真，查询 `/global_costmap/global_costmap` 的 `inflation_layer.inflation_radius`，返回 0.35。柱子周围的膨胀区域相对独立，机器人能够规划穿过柱群的路线。录屏末尾机器人已移动至目标附近，但没有完整显示最终 Action 状态，因此不将本轮最终状态记为 SUCCEEDED。

![0.35 m 全局代价地图及路径](images/b_035.png)

### 0.85 m

重新启动干净场景，使用 `nav2_r085.yaml`，查询相同参数返回 0.85。柱子与墙壁周围的膨胀区域扩大，柱间代价区域出现更明显的重叠。机器人完成导航，RViz 显示 `reached`，耗时约 16 s，恢复行为次数为 0。

![0.85 m 全局代价地图及路径](images/b_085.png)

![0.85 m 到达目标](images/b085_end.png)

### 对照现象与解释

增大膨胀半径后，障碍物周围非零代价覆盖的范围明显扩大，低代价通行区域相应减少，规划路径形状也有所不同。规划器综合路径距离及代价信息选择路线，因此增大膨胀半径可能使路线倾向于远离障碍物，但并不意味着机器人必须与所有障碍物保持 0.85 m 的距离。本次未对路径长度、最小避障距离进行定量测量，也未确认第一组最终状态，不据此比较两组导航效率。

在开阔区域，如果原路线离障碍较远，新增的膨胀区没有覆盖原路线，两条路径可能几乎不变。原路线经过柱群或狭窄转角时，如果附近还有代价更低的通道，增大膨胀半径后，规划路径更可能向外绕行。

## C. 关键节点与接口状态验证

### 接口与 Lifecycle 状态截图

执行 `ros2 action list -t`，确认 `/navigate_to_pose`、`/compute_path_to_pose` 和 `/follow_path` 等 Action 接口存在。执行 `ros2 lifecycle get /planner_server`，返回 `active [3]`。

![Action 接口及 Planner Server 生命周期状态](images/c_interfaces.png)

### 简答

1. **规划器与控制器如何配合？** BT Navigator 通过行为树调用 `ComputePathToPose` Action，由 Planner Server 计算全局路径，再通过 `FollowPath` Action 将路径交给 Controller Server 跟踪。`/plan` 是发布规划路径的话题，可供 RViz 显示和调试。
2. **为什么只检查 `ros2 node list` 不够？** 节点存在不代表已经激活或能够正常执行导航任务。对于受 Lifecycle 管理的节点，还需要通过 `ros2 lifecycle get` 确认是否进入 active 状态，并结合接口与实际运行结果判断功能是否正常。

## D. 故障排查与 RM 实车仓库初探

### 故障排查思路

选择“有全局路径但机器人不移动”。排查路线如下：

1. `ros2 lifecycle get /controller_server`：检查控制器是否 active。
2. `ros2 action info /follow_path`：检查路径跟踪 Action 的客户端和服务端。
3. `ros2 topic list | grep cmd_vel`：检查实际速度话题名称。
4. 在导航执行期间检查 `/cmd_vel_nav`、`/cmd_vel_smoothed` 和 `/cmd_vel`，定位速度输出及转发是否异常；如果上游持续非零而下游为零，进一步排查 Velocity Smoother、Collision Monitor、传感器状态及话题连接。
5. 若底盘速度话题已有非零输出但机器人仍不动，检查 Gazebo 是否暂停，以及通信桥接和底盘订阅是否正常（例如 `ros2 topic info /cmd_vel -v`）。

实际排查时，Controller Server 返回 `active [3]`，`/follow_path` 存在 2 个客户端和 1 个服务端。速度采样如下：

| 采样 | 话题 | 线速度 X（m/s） | 角速度 Z（rad/s） |
| --- | --- | ---: | ---: |
| 第一次 | `/cmd_vel_nav` | 0.281979 | -0.323875 |
| 第一次 | `/cmd_vel` | 0 | 0 |
| 第二次 | `/cmd_vel_nav` | 0.336603 | 0.066285 |
| 第二次 | `/cmd_vel` | 0.242777 | 0.527591 |

第二次采样后确认机器人已恢复运动。两次话题采样并非同步连续采样，无法确认最初停止运动的根本原因，因此只记录现象和排查路线，不认定某一节点故障。

### Nav2 配置路径与插件对照

实车仓库：[pb2025_sentry_nav](https://github.com/SMBU-PolarBear-Robotics-Team/pb2025_sentry_nav)。实车配置文件：`pb2025_nav_bringup/config/reality/nav2_params.yaml`。

通过 `grep -A 3 'FollowPath:' nav2_params.yaml` 和 `grep -A 3 'GridBased:' nav2_params.yaml` 读取实车插件，通过 `ros2 param get` 查询本次仿真实际使用的插件。

| 模块 | 北极熊实车 | 本次 Jazzy 仿真 | 手册 Humble 默认配置 |
| --- | --- | --- | --- |
| `GridBased.plugin` | `nav2_theta_star_planner/ThetaStarPlanner` | `nav2_navfn_planner::NavfnPlanner` | `nav2_navfn_planner/NavfnPlanner` |
| `FollowPath.plugin` | `pb_omni_pid_pursuit_controller::OmniPidPursuitController` | `nav2_mppi_controller::MPPIController` | `dwb_core::DWBLocalPlanner` |

ThetaStar 支持任意角度的路径规划，NavFn 基于 Dijkstra 或 A* 进行全局规划。北极熊的 OmniPidPursuitController 面向全向移动底盘，使用 PID 进行路径跟踪；本次 Jazzy 仿真的 MPPI 控制器通过采样预测运动轨迹并优化控制指令。实际机器人可以按底盘运动特性和任务需求选择导航插件。

## 选做：自动巡逻节点

源码：`patrol_node/patrol.py`；运行说明：`patrol_node/README.md`。程序使用 JSON 文件保存巡逻点，由 Python ROS 2 Action Client 依次调用 NavigateToPose。所有目标均使用 `map` 坐标系，朝向由角度转换为平面四元数，运行时启用仿真时间。无需额外构建。

| 点位 | X（m） | Y（m） | yaw（°） |
| --- | ---: | ---: | ---: |
| A | 0.5976 | -1.9942 | 0 |
| B | -0.5386 | 0.5815 | 90 |
| C | 0.5282 | 2.0243 | 180 |
| B（不可达测试） | -3.0456 | -1.0090 | 90 |

### 失败处理策略

程序先检查配置及 Action 服务，发送目标后检查是否被接受，并等待最终结果。只有返回 `SUCCEEDED` 才执行下一个点；若目标被拒绝、失败或取消，则打印状态并停止巡逻。单点等待上限为 240 s，超时后请求取消并等待终态。全部成功返回 0，导航失败返回 1，配置错误返回 2。

### 验收录屏与结果截图

| 场景 | 视频文件 | 结果截图 |
| --- | --- | --- |
| 正常巡逻（A → B → C，全部成功） | `4022.mp4` | [查看正常巡逻结果](images/patrol_abc_result.png) |
| 修改点位（A → C → B，全部成功） | `4030.mp4` | [查看修改点位结果](images/patrol_changed_result.png) |
| 失败处理（B 点导航失败，程序停止） | `4032.mp4` | [查看失败处理结果](images/patrol_blocked_result.png) |

三个视频均可通过同一个[百度网盘分享链接](https://pan.baidu.com/s/16NM4TZoQW82pFFiJmzPmIw?pwd=2t06)获取。提取码为 `2t06`。
