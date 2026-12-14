# Week3 实验报告

| 项目 | 内容 |
|---|---|
| 姓名 | 晁宇阳 |
| 学号 | 2025010046 |
| 班级 | cs2 |
| 实验日期 | 2026-12-14 |
| 代码仓库 | https://github.com/chao3322/week1 |

> 本报告使用 Markdown 编写，截图统一放在 `images/` 下，正文使用相对路径引用。

---

## 1. 实验任务

### 1.1 课程目标

1. 定义 ROS 服务接口，用 Python 编写服务端与客户端，完成请求与响应；
2. 构建车体与传感器的三维 TF 树，理解父子坐标系、安装位姿与动态变换；
3. 用 RViz 对比参考系，读出相机坐标系随车体移动的关系；
4. 构建可由键盘控制的 Gazebo 四轮车，录制运动话题，并在 RViz 中回放轨迹。

### 1.2 完成情况

| 任务 | 内容 | 状态 |
|---|---|---|
| 任务 1 | `.srv` 服务定义 + Python 服务端/客户端 | ✅ |
| 任务 2 | TF 树（odom→base_link→传感器）、tf_echo、frames.pdf | ✅ |
| 任务 3 | RViz 两种 Fixed Frame 对比 | ✅ |
| 任务 4 | Gazebo 四轮车 + 键盘控制 + rosbag 录制与回放 | ✅ |

---

## 2. 实现过程（含主要步骤与截图）

### 2.1 实验环境

| 项目 | 配置 |
|---|---|
| 系统 | Ubuntu 20.04.6 LTS（VirtualBox 虚拟机） |
| ROS | ROS1 Noetic（`ros-noetic-desktop-full`） |
| Python | 3.8.10 |
| 工作空间 | `~/catkin_ws` |
| 功能包 | `beginner_tutorials`（服务、TF）、`week3_car`（Gazebo 车模） |
| 仿真 | Gazebo Classic 11 |

环境检查：

```bash
rosversion -d                    # noetic
rospack find beginner_tutorials  # /home/chao/catkin_ws/src/beginner_tutorials
rospack find tf2_tools
rospack find rviz
rospack find gazebo_ros
rospack find gazebo_plugins
rospack find teleop_twist_keyboard
rospack find xacro
```

缺的 `ros-noetic-tf2-tools`、`ros-noetic-teleop-twist-keyboard` 已用 apt 安装，其余随 `desktop-full` 提供。

---

### 2.2 任务 1：两整数求和服务

#### （1）服务定义 `srv/AddTwoInts.srv`

```
int64 a
int64 b
---
int64 sum
```

`---` 之上是请求（Request），之下是响应（Response）；字段类型均为 `int64`。

#### （2）构建配置

`CMakeLists.txt` 关键部分：

```cmake
find_package(catkin REQUIRED COMPONENTS
  rospy
  std_msgs
  message_generation
)

add_service_files(FILES AddTwoInts.srv)

generate_messages(DEPENDENCIES std_msgs)

catkin_package(CATKIN_DEPENDS rospy std_msgs message_runtime)

catkin_install_python(PROGRAMS
  scripts/add_two_ints_server.py
  scripts/add_two_ints_client.py
  scripts/pose_to_tf.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)
```

`package.xml` 增加：

```xml
<build_depend>message_generation</build_depend>
<exec_depend>message_runtime</exec_depend>
```

`catkin_make` 时出现 `Generating Python code from ROS srv files`，说明服务类型生成成功。

#### （3）服务端 `scripts/add_two_ints_server.py`

```python
#!/usr/bin/env python3
from beginner_tutorials.srv import AddTwoInts, AddTwoIntsResponse
import rospy


def handle_add_two_ints(req):
    result = req.a + req.b
    rospy.loginfo("%d + %d = %d", req.a, req.b, result)
    return AddTwoIntsResponse(result)


if __name__ == '__main__':
    rospy.init_node('add_two_ints_server')
    rospy.Service('add_two_ints', AddTwoInts, handle_add_two_ints)
    rospy.loginfo("Ready to add two ints.")
    rospy.spin()
```

`rospy.Service` 注册服务名 `add_two_ints` 与类型 `AddTwoInts`，`rospy.spin()` 让节点常驻，可连续处理多个请求。

#### （4）客户端 `scripts/add_two_ints_client.py`

```python
#!/usr/bin/env python3
import sys
import rospy
from beginner_tutorials.srv import AddTwoInts


def add_two_ints_client(x, y):
    rospy.wait_for_service('add_two_ints')
    try:
        proxy = rospy.ServiceProxy('add_two_ints', AddTwoInts)
        resp = proxy(x, y)
        return resp.sum
    except rospy.ServiceException as e:
        rospy.logerr("Service call failed: %s", e)


if __name__ == '__main__':
    if len(sys.argv) == 3:
        x, y = int(sys.argv[1]), int(sys.argv[2])
    else:
        print("Usage: add_two_ints_client.py X Y")
        sys.exit(1)
    print("%d + %d = %d" % (x, y, add_two_ints_client(x, y)))
```

`rospy.wait_for_service` 阻塞等待服务可用，`ServiceProxy` 用同名同类型的接口发起调用。

#### （5）运行结果

| 终端 | 命令 |
|---|---|
| A | `roscore` |
| B | `rosrun beginner_tutorials add_two_ints_server.py` |
| C | `rosrun beginner_tutorials add_two_ints_client.py 3 5` |

客户端输出 `3 + 5 = 8`，服务端同时打印 `[INFO] ...: 3 + 5 = 8`。

**分工说明**：请求由**客户端**发出（携带 a=3、b=5），服务端收到后在 `handle_add_two_ints` 中计算 `a + b`，把结果封装成 `AddTwoIntsResponse` 返回给客户端，客户端再打印。

![图1 服务端与客户端运行结果](images/task1-01-service.png)

---

### 2.3 任务 2：车体与传感器的三维 TF 树

目标坐标树：

```
odom
└── base_link
    ├── laser
    ├── imu_link
    └── camera_link
        └── camera_optical_frame
```

#### （1）发布车体动态 TF

`scripts/pose_to_tf.py` 订阅 `/turtle1/pose`，把乌龟的平面位姿转换为 `odom → base_link`：

```python
#!/usr/bin/env python3
import rospy
import tf2_ros
import geometry_msgs.msg
from tf.transformations import quaternion_from_euler
from turtlesim.msg import Pose


class PoseToTf:
    def __init__(self):
        self.br = tf2_ros.TransformBroadcaster()
        self.origin = None
        rospy.Subscriber('/turtle1/pose', Pose, self.callback)

    def callback(self, msg):
        if self.origin is None:
            self.origin = (msg.x, msg.y)

        t = geometry_msgs.msg.TransformStamped()
        t.header.stamp = rospy.Time.now()
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_link'
        t.transform.translation.x = msg.x - self.origin[0]
        t.transform.translation.y = msg.y - self.origin[1]
        t.transform.translation.z = 0.0

        q = quaternion_from_euler(0, 0, msg.theta)
        t.transform.rotation.x = q[0]
        t.transform.rotation.y = q[1]
        t.transform.rotation.z = q[2]
        t.transform.rotation.w = q[3]

        self.br.sendTransform(t)


if __name__ == '__main__':
    rospy.init_node('pose_to_tf')
    PoseToTf()
    rospy.spin()
```

要点：以第一帧的 `(x, y)` 作为平移原点；用 `msg.theta` 作为偏航角；时间戳取当前 ROS 时间；`tf2_ros.TransformBroadcaster` 把变换发布到 `/tf`。

#### （2）传感器静态 TF

`launch/tf_static.launch` 用 4 个 `static_transform_publisher`：

```xml
<launch>
  <node pkg="tf2_ros" type="static_transform_publisher" name="base_to_laser"
        args="0.15 0 0.20 0 0 0 base_link laser" />
  <node pkg="tf2_ros" type="static_transform_publisher" name="base_to_imu"
        args="0 0 0.10 0 0 0 base_link imu_link" />
  <node pkg="tf2_ros" type="static_transform_publisher" name="base_to_camera"
        args="0.20 0 0.30 0 0 0 base_link camera_link" />
  <node pkg="tf2_ros" type="static_transform_publisher" name="camera_optical"
        args="0 0 0 -1.5708 0 -1.5708 camera_link camera_optical_frame" />
</launch>
```

静态安装位姿：

| 父坐标系 | 子坐标系 | 平移 (m) | 旋转 (RPY) |
|---|---|---|---|
| base_link | laser | (0.15, 0, 0.20) | (0, 0, 0) |
| base_link | imu_link | (0, 0, 0.10) | (0, 0, 0) |
| base_link | camera_link | (0.20, 0, 0.30) | (0, 0, 0) |
| camera_link | camera_optical_frame | (0, 0, 0) | (-90°, 0°, -90°) |

**REP 103 说明**：`camera_link` 采用车体约定（x 向前、y 向左、z 向上）；`camera_optical_frame` 是光学坐标系，**z 轴指向相机前方、x 轴指向右、y 轴指向下**。由 `camera_link` 到光学系需要先绕 Z 轴转 -90°、再绕 X 轴转 -90°，即 RPY `(-1.571, 0, -1.571)`。

#### （3）观察父子关系与运动

```bash
rosrun tf tf_echo odom base_link
rosrun tf tf_echo odom camera_optical_frame
rosrun tf tf_echo base_link camera_link
rosrun tf2_tools view_frames.py
```

运动中的读数（节选）：

```
At time 1797217540.346
- Translation: [1.680, 0.908, 0.300]
- Rotation: in RPY (degree) [-90.000, -0.000, -38.846]
```

- 从 `odom` 到 `camera_optical_frame` 的**平移随时间变化**（车体在动）；
- `base_link → camera_link` 恒为 `(0.200, 0.000, 0.300)`，**静态安装关系不随运动改变**；
- 完整路径为 `odom → base_link → camera_link → camera_optical_frame`（`laser`、`imu_link` 是 `base_link` 的另外两个分支）。

`view_frames.py` 生成的 `frames.pdf`（见仓库 `week3/frames.pdf`）：根为 `odom`，`base_link` 只有一个父，`camera_link` 只有一个父，`camera_optical_frame` 挂在 `camera_link` 下，各分支连通。

![图2 odom→base_link 随运动变化](images/task2-01-tf-echo.png)

![图3 frames.pdf 中的 TF 树](images/task2-02-frames.png)

---

### 2.4 任务 3：RViz 中对比参考系

保持任务 2 的 TF 正常发布，运行 `rosrun rviz rviz`，添加 **TF** 显示和 **Axes** 显示（Axes 的 Reference Frame 设为 `camera_link`）。

#### （1）Fixed Frame = odom

- 观察基准是世界坐标系 `odom`；
- 车体运动时 `base_link` 在世界中移动，`camera_link` 与它一起移动，但两者相对位置保持不变。

![图4 Fixed Frame = odom](images/task3-01-fixed-odom.png)

#### （2）Fixed Frame = base_link

- 观察基准换成车体自身；
- 车体固定在原点，`camera_link` 固定在其前上方 `(0.20, 0, 0.30)`；
- 这时反而是 `odom` 相对车体在反向移动。

![图5 Fixed Frame = base_link](images/task3-02-fixed-base.png)

**为什么相机相对车体的安装关系保持一致**：两次显示用的是**同一棵 TF 树**，`base_link → camera_link` 是**静态变换**（由 `static_transform_publisher` 发布，值与时间无关）；更换 Fixed Frame 只改变「从哪个坐标系观察」，不改变变换本身，所以相机相对车体的位姿始终是 `(0.20, 0, 0.30)` 加固定旋转。

---

### 2.5 任务 4：Gazebo 四轮车、录制与回放

#### （1）世界文件 `worlds/week3.world`

```xml
<?xml version="1.0" ?>
<sdf version="1.6">
  <world name="week3">
    <include><uri>model://ground_plane</uri></include>
    <include><uri>model://sun</uri></include>
  </world>
</sdf>
```

通过 launch 的 `world_name` 参数加载。

#### （2）四轮车模型 `urdf/car.urdf.xacro`

| 部件 | 类型 | 说明 |
|---|---|---|
| base_footprint | link | 地面投影参考系 |
| base_link | box 0.6×0.4×0.2，mass 10 | 底盘 |
| front_left_wheel / front_right_wheel / rear_left_wheel / rear_right_wheel | cylinder r=0.1, l=0.05，mass 1 | 四个车轮 |
| *_joint | continuous | 轮子绕自身轴连续转动 |

每个 link 都设置了 `<visual>`、`<collision>` 与 `<inertial>`（质量与惯性张量）；车轮额外设置 `mu1/mu2` 摩擦系数。

驱动插件：

```xml
<plugin name="skid_steer_drive" filename="libgazebo_ros_skid_steer_drive.so">
  <updateRate>50.0</updateRate>
  <leftFrontJoint>front_right_wheel_joint</leftFrontJoint>
  <rightFrontJoint>front_left_wheel_joint</rightFrontJoint>
  <leftRearJoint>rear_right_wheel_joint</leftRearJoint>
  <rightRearJoint>rear_left_wheel_joint</rightRearJoint>
  <wheelSeparation>0.44</wheelSeparation>
  <wheelDiameter>0.20</wheelDiameter>
  <torque>20</torque>
  <commandTopic>cmd_vel</commandTopic>
  <odometryTopic>odom</odometryTopic>
  <odometryFrame>odom</odometryFrame>
  <robotBaseFrame>base_footprint</robotBaseFrame>
  <broadcastTF>true</broadcastTF>
  <publishWheelTF>false</publishWheelTF>
</plugin>
```

说明：左侧关节对应 `front_right/rear_right`、右侧对应 `front_left/rear_left`，是为了修正**转向反向**的问题（见第 3 节问题 6）；`broadcastTF` 打开后插件才会发布 `odom → base_footprint`。

#### （3）启动文件 `launch/car.launch`

```xml
<launch>
  <arg name="world" default="$(find week3_car)/worlds/week3.world"/>
  <param name="robot_description"
         command="$(find xacro)/xacro $(find week3_car)/urdf/car.urdf.xacro"/>
  <include file="$(find gazebo_ros)/launch/empty_world.launch">
    <arg name="world_name" value="$(arg world)"/>
    <arg name="paused" value="false"/>
    <arg name="use_sim_time" value="true"/>
    <arg name="gui" value="true"/>
  </include>
  <node name="spawn_urdf" pkg="gazebo_ros" type="spawn_model"
        args="-urdf -param robot_description -model week3_car -x 0 -y 0 -z 0.3"/>
  <node name="robot_state_publisher" pkg="robot_state_publisher"
        type="robot_state_publisher"/>
</launch>
```

![图6 Gazebo 中的四轮车](images/task4-01-gazebo-car.png)

#### （4）键盘控制

```bash
rosrun teleop_twist_keyboard teleop_twist_keyboard.py
```

`i` 前进、`,` 后退、`j` 左转、`l` 右转、`k` 停车；节点向 `/cmd_vel` 发布 `geometry_msgs/Twist`。Gazebo 的 `/clock` 随仿真运行更新（`rostopic hz /clock` 可验证）。

![图7 键盘控制小车](images/task4-02-teleop.png)

#### （5）录制运动

```bash
rosservice call /gazebo/reset_world
rosbag record -O ~/week3/bags/week3_car.bag /cmd_vel /odom /tf /tf_static
```

用键盘完成「直行 → 转向 → 停车」，`Ctrl + C` 结束录制：

```bash
rosbag info ~/week3/bags/week3_car.bag
```

![图8 rosbag info 录制结果](images/task4-03-rosbag-info.png)

#### （6）关闭 Gazebo，在 RViz 中回放

```bash
rosnode list                      # 只保留 /rosout
rosparam set /use_sim_time true
rosbag play --clock -l ~/week3/bags/week3_car.bag
rosrun rviz rviz
```

RViz 设置：

- **Fixed Frame** = `odom`；
- 添加 **TF** 显示；
- 添加 **Odometry** 显示，Topic 选 `/odom`，**Keep = 100**，Color 设为红色。

回放时 Odometry 会保留最近 100 帧位姿，形成一条历史轨迹；TF 显示当前车体坐标系的位置。

![图9 关闭 Gazebo 后的 RViz 回放](images/task4-04-rviz-replay.png)

**各话题保存的内容**：

| 话题 | 内容 |
|---|---|
| `/cmd_vel` | 键盘节点下发的速度指令（`geometry_msgs/Twist`：线速度与角速度） |
| `/odom` | 里程计位姿与速度（`nav_msgs/Odometry`：位置、姿态、twist） |
| `/tf` | 动态坐标变换（`odom → base_footprint` 等） |
| `/tf_static` | 静态坐标变换（车体与传感器安装关系、车轮固定连接） |

**回放时仿真时钟来源**：bag 中录制的 `/clock` 消息。`rosbag play --clock` 会把 `/clock` 重新发布出来，RViz 与订阅了 `use_sim_time` 的节点都以该时钟为准，因此即使 Gazebo 已关闭，仍能按原始时间轴回放。

---

## 3. 遇到的问题与解决方法

### 问题 1：`package.xml` 里加了依赖却不生效

- **现象**：`grep message_generation package.xml` 只看到被 `<!-- -->` 包裹的模板行，`catkin_make` 报找不到 `AddTwoInts`。
- **原因**：`catkin_create_pkg` 生成的模板里本来就有注释版示例，脚本按字符串判断「已存在」而跳过了插入。
- **解决**：改用 `re.sub` 去掉注释后再判断，并把两行真实依赖插到 `</package>` 前；`grep` 确认无注释行。

### 问题 2：`Spawn service failed`、`gazebo-1 process has died`

- **现象**：`roslaunch` 启动后 Gazebo 崩溃，spawn 失败。
- **原因**：上一次 Gazebo 未完全退出，端口/进程冲突。
- **解决**：`pkill -f gzserver`、`pkill -f gzclient`、`pkill -f spawn_model` 后等待几秒再启动。

### 问题 3：TF 里没有 `odom`，RViz 报 `Unknown frame odom`

- **现象**：`tf_echo odom base_footprint` 报 `frame odom does not exist`，RViz 的 Fixed Frame 无法生效。
- **原因**：`gazebo_ros_skid_steer_drive` 的 TF 开关参数不是 `publishOdomTF`，日志提示 `missing <broadcastTF>, defaults to false`。
- **解决**：在插件配置中加入 `<broadcastTF>true</broadcastTF>`，重启后 `odom → base_footprint` 正常发布。

### 问题 4：录制的 bag 回放时没有轨迹

- **现象**：`rosbag info` 显示 `/tf` 只有个位数消息，回放时 RViz 没有 TF。
- **原因**：录制时插件未发布 odom TF，`/tf` 里只有 `robot_state_publisher` 的少量变换。
- **解决**：修复 `broadcastTF` 后重新录制，`/tf` 数量与 `/odom` 接近（上千条），回放正常。

### 问题 5：RViz 画面被巨大色块/箭头填满

- **现象**：回放时视图内出现大片黄色区域和巨大红色箭头。
- **原因**：RViz 默认视角缩放到第一个 TF 的位置，距离过近；同时在极小距离下 Grid/TF 的渲染被放大。
- **解决**：关闭 Grid/TF 的冗余显示，把 Views 的 `Distance` 调到 15～20，缩小 Odometry 的 Shaft/Head 尺寸（0.2/0.1）。

### 问题 6：小车左右转向相反

- **现象**：按 `j` 左转，小车实际右转。
- **原因**：左右轮关节与插件中的左右配置对应反了。
- **解决**：把 `<leftFrontJoint>` 等四项改为 `front_right_wheel_joint` / `front_left_wheel_joint`（左右互换），重新启动后方向正确。

---

## 4. 总结与心得

### 4.1 模块理解

**（1）服务（Service）**

服务是「请求—响应」的同步通信方式：客户端调用后阻塞等待，服务端处理完返回结果。`.srv` 文件用 `---` 分隔请求与响应，`message_generation` 在编译时生成 Python 类型；服务名用于查找，服务类型保证双方接口一致。

**（2）TF 坐标变换**

TF 树是一棵有向树：每个坐标系只有一个父节点。`odom → base_link` 由车体运动决定，是**动态变换**；`base_link → laser/imu_link/camera_link` 与 `camera_link → camera_optical_frame` 是**静态安装变换**。`tf_echo` 查询任意两个坐标系之间的相对位姿，`view_frames.py` 用图形方式检查树结构。

**（3）RViz 与参考系**

Fixed Frame 决定「从哪里看世界」：设为 `odom` 时车体在世界中运动；设为 `base_link` 时车体固定、世界反向运动。同一棵 TF 树在不同参考系下呈现不同运动，但**变换本身不变**。

**（4）Gazebo 与 rosbag**

URDF 描述车体的几何、质量与关节，Gazebo 插件把 `/cmd_vel` 转成轮子转速，并输出 `/odom`、`/tf`、`/clock`。rosbag 把话题按时间戳录制，`play --clock` 时重放 `/clock`，使 RViz 等节点可以用仿真时间复现原轨迹 —— 这也是「关掉 Gazebo 仍能回放」的原因。

### 4.2 心得

1. **参数名要以日志为准**：插件提示 `missing <broadcastTF>`，比猜测 `publishOdomTF` 有效得多；
2. **TF 是排错的核心线索**：`tf_echo`、`view_frames.py` 能快速定位「哪一段变换丢了」；
3. **录包前先确认话题**：`rostopic list`、`rosbag info` 能避免录出一个没有 `/tf` 的空包；
4. **RViz 只是显示工具**：画面异常先怀疑视角与显示配置，再怀疑数据。

---

## 附录 A：截图清单

| 编号 | 文件 | 内容 |
|---|---|---|
| 1 | `images/task1-01-service.png` | 服务端与客户端运行 |
| 2 | `images/task2-01-tf-echo.png` | odom→base_link 随运动变化 |
| 3 | `images/task2-02-frames.png` | frames.pdf TF 树 |
| 4 | `images/task3-01-fixed-odom.png` | Fixed Frame = odom |
| 5 | `images/task3-02-fixed-base.png` | Fixed Frame = base_link |
| 6 | `images/task4-01-gazebo-car.png` | Gazebo 四轮车 |
| 7 | `images/task4-02-teleop.png` | 键盘控制 |
| 8 | `images/task4-03-rosbag-info.png` | rosbag 录制信息 |
| 9 | `images/task4-04-rviz-replay.png` | RViz 轨迹回放 |

## 附录 B：文件说明

| 路径 | 内容 |
|---|---|
| `srv/AddTwoInts.srv` | 服务定义 |
| `scripts/add_two_ints_server.py` | 服务端 |
| `scripts/add_two_ints_client.py` | 客户端 |
| `scripts/pose_to_tf.py` | 车体动态 TF |
| `scripts/odom_tf.py` | 备用：由 `/odom` 发布 odom→base_footprint |
| `urdf/car.urdf.xacro` | 四轮车模型与驱动插件 |
| `worlds/week3.world` | Gazebo 场景 |
| `launch/car.launch` | 启动 Gazebo 与车模 |
| `launch/tf_static.launch` | 传感器静态 TF |
| `bags/week3_car.bag` | 运动录包 |
| `frames.pdf` | TF 树 |
| `pkg/` | `package.xml`、`CMakeLists.txt` |
