# Week2 实验报告

| 项目 | 内容 |
|---|---|
| 姓名 | 晁宇阳 |
| 学号 | 2025010046 |
| 班级 | cs2 |
| 实验日期 | 2026-12-07 |
| 代码仓库 | https://github.com/chao3322/week1 |

> 本报告使用 Markdown 编写，包含标题、粗体、代码块、图片、列表与表格。

---

## 1. 实验任务

### 1.1 课程目标

1. 掌握 Linux 基本命令，理解终端操作方式；
2. 完成 Python 开发环境搭建并能运行简单程序；
3. 正确安装 ROS1 Noetic 并理解 ROS 基础结构；
4. 完成 ROS 工作空间与功能包创建，理解基本通信机制；
5. 运行并控制 turtlesim，通过话题实现简单自动控制；
6. 了解 launch 文件、命名空间与话题重映射（附加题为选做）。

### 1.2 完成情况

| 任务 | 内容 | 状态 |
|---|---|---|
| 任务 1 | Linux 基础命令练习 | ✅ |
| 任务 2 | Python 基础编程（hello.py / sum.py） | ✅ |
| 任务 3 | ROS1 Noetic 安装与验证 | ✅ |
| 任务 4 | catkin 工作空间、功能包、talker/listener、rqt_graph | ✅ |
| 任务 5 | Turtlesim 键盘控制、话题控制、画圆 | ✅ |
| 附加题 | 多乌龟 launch + rqt_graph/rqt_plot | ✅ 已完成（选做） |

---

## 2. 实现过程（含主要步骤与截图）

### 2.1 实验环境

| 项目 | 配置 |
|---|---|
| 宿主机 | Windows 11 + VirtualBox 7.2 |
| 虚拟机 | Ubuntu 20.04.6 LTS（4 vCPU / 4 GB 内存 / 30 GB 磁盘） |
| Python | 3.8.10 |
| ROS | ROS1 Noetic（`ros-noetic-desktop-full`） |
| 工作空间 | `~/catkin_ws`，功能包 `beginner_tutorials` |
| 实验目录 | `~/week2` |

---

### 2.2 任务 1：Linux 基础命令

#### （1）创建、移动、删除文件

```bash
mkdir -p ~/week2/task1_linux && cd ~/week2/task1_linux
touch a.txt b.txt
mkdir demo
mv a.txt demo/
cp b.txt demo/b_copy.txt
rm b.txt
ls -lR
```

`demo/` 中生成了 `a.txt`、`b_copy.txt`，当前目录的 `b.txt` 已删除，`ls -lR` 能递归显示两个层级。

![图1 文件的创建、移动、复制与删除](../imgs/task1-01-file.png)

#### （2）`grep -rn` 内容搜索

```bash
echo "hello ros" > demo/x.txt
echo "hello linux" > demo/y.txt
echo "nothing" > z.txt
grep -rn "hello" .
```

输出形如 `./demo/x.txt:1:hello ros`：

- **`-r`**：递归搜索子目录（`demo/` 里的文件也能搜到）；
- **`-n`**：显示匹配内容所在的行号（`1`）。

![图2 grep -rn 搜索关键字](../imgs/task1-02-grep.png)

#### （3）apt 安装软件并用 dpkg 验证

```bash
sudo apt install -y cowsay
dpkg -l | grep cowsay
```

`dpkg -l` 输出中的 `ii` 表示「已安装且配置正常」，能看到 `cowsay 3.03+dfsg2-7`。

![图3 apt 安装与 dpkg 验证](../imgs/task1-03-apt.png)

#### （4）ps 查看进程与 kill 终止

```bash
sleep 300 &
ps aux | grep sleep
kill %1
ps aux | grep sleep
```

`kill` 前后对比：第一次能看到 `sleep 300` 进程，第二次只剩 `grep sleep` 本身。

![图4 ps 查看与 kill 终止进程](../imgs/task1-04-ps.png)

---

### 2.3 任务 2：Python 基础编程

在 `~/week2/task2_python` 下用 VSCode 新建两个脚本。

#### （1）hello.py

```python
print("Hello, Python!")
```

```bash
python3 hello.py
```

![图5 hello.py 运行结果](../imgs/task2-01-hello.png)

#### （2）sum.py

```python
a = int(input("请输入第一个整数: "))
b = int(input("请输入第二个整数: "))
print("两数之和:", a + b)
```

`input()` 读入的是字符串，需要用 `int()` 转成整数才能做加法。

两次运行结果：

| 次数 | 输入 | 预期输出 | 实际输出 |
|---|---|---|---|
| 第一次 | 2、3 | 5 | 两数之和: 5 |
| 第二次 | -2、5 | 3 | 两数之和: 3 |

![图6 sum.py 两组输入与输出](../imgs/task2-02-sum.png)

---

### 2.4 任务 3：ROS1 Noetic 安装与验证

#### （1）配置软件源

```bash
sudo sh -c 'echo "deb http://mirrors.aliyun.com/ros/ubuntu focal main" > /etc/apt/sources.list.d/ros-latest.list'
sudo apt-key adv --keyserver 'hkp://keyserver.ubuntu.com:80' --recv-key C1CF6E31E6BADE8868B172B4F42ED6FBAB17C654
sudo apt update
```

#### （2）安装

```bash
sudo apt install -y ros-noetic-desktop-full
```

#### （3）配置环境变量

```bash
echo "source /opt/ros/noetic/setup.bash" >> ~/.bashrc
source ~/.bashrc
printenv | grep ROS
```

可以看到 `ROS_DISTRO=noetic`、`ROS_VERSION=1`、`ROS_MASTER_URI=http://localhost:11311` 等。

![图7 ROS 环境变量](../imgs/task3-01-env.png)

#### （4）启动 roscore

```bash
roscore
```

输出 `started core service [/rosout]`，说明 ROS Master 已启动。

![图8 roscore 启动](../imgs/task3-02-roscore.png)

#### （5）查看节点

另开终端：

```bash
rosnode list
```

输出 `/rosout`（以及 `/rosout_agg`），说明 Master 与节点通信正常。

![图9 rosnode list](../imgs/task3-03-rosnode.png)

---

### 2.5 任务 4：catkin 工作空间与功能包

#### 4.1 创建工作空间并编译

```bash
mkdir -p ~/catkin_ws/src
cd ~/catkin_ws
catkin_make
```

生成 `build/`、`devel/` 两个目录，最后输出 `[100%] Built target ...`。

![图10 catkin_ws 创建与编译](../imgs/task4-01-catkin_make.png)

#### 4.2 创建功能包

```bash
cd ~/catkin_ws/src
catkin_create_pkg beginner_tutorials rospy std_msgs
ls beginner_tutorials
```

生成 `CMakeLists.txt`、`package.xml`、`src/`、`include/`，并声明依赖 `rospy`、`std_msgs`。

![图11 beginner_tutorials 功能包](../imgs/task4-02-package.png)

#### 4.3 HelloWorld 节点

`scripts/hello_ros.py`：

```python
#!/usr/bin/env python3
import rospy

if __name__ == '__main__':
    rospy.init_node('hello_ros')
    rospy.loginfo('Hello, ROS!')
```

```bash
chmod +x ~/catkin_ws/src/beginner_tutorials/scripts/hello_ros.py
rosrun beginner_tutorials hello_ros.py
```

`rospy.loginfo` 会同时输出到终端、日志文件与 `/rosout`。

![图12 hello_ros.py 运行](../imgs/task4-03-hello.png)

#### 4.4 发布者与订阅者

`scripts/talker.py`：

```python
#!/usr/bin/env python3
import rospy
from std_msgs.msg import String

def talker():
    pub = rospy.Publisher('chatter', String, queue_size=10)
    rospy.init_node('talker', anonymous=True)
    rate = rospy.Rate(10)
    while not rospy.is_shutdown():
        hello_str = "hello world %s" % rospy.get_time()
        rospy.loginfo(hello_str)
        pub.publish(hello_str)
        rate.sleep()

if __name__ == '__main__':
    try:
        talker()
    except rospy.ROSInterruptException:
        pass
```

`scripts/listener.py`：

```python
#!/usr/bin/env python3
import rospy
from std_msgs.msg import String

def callback(data):
    rospy.loginfo(rospy.get_caller_id() + " I heard %s", data.data)

def listener():
    rospy.init_node('listener', anonymous=True)
    rospy.Subscriber("chatter", String, callback)
    rospy.spin()

if __name__ == '__main__':
    listener()
```

`CMakeLists.txt` 末尾新增：

```cmake
catkin_install_python(PROGRAMS
  scripts/hello_ros.py
  scripts/talker.py
  scripts/listener.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)
```

![图13 CMakeLists 新增内容](../imgs/task4-04-cmakelists.png)

三个终端分别运行 `roscore`、`talker.py`、`listener.py`：

![图14 talker 发布 hello world](../imgs/task4-05-talker.png)

![图15 listener 收到消息](../imgs/task4-06-listener.png)

`rqt_graph` 中可以看到节点与话题的连接关系：

![图16 rqt_graph 通信关系](../imgs/task4-07-rqt_graph.png)

**关于 `queue_size`**：订阅者处理不过来时，最多缓存 10 条消息，超出的会被丢弃；`rospy.spin()` 让节点保持运行，等待回调；`rospy.is_shutdown()` 在按下 `Ctrl+C` 后返回 True，循环退出。

**关于 `anonymous=True`**：删掉 listener 中的 `anonymous=True` 后再启动第二个 listener，两个节点都会叫 `/listener`，ROS 不允许同名节点，**新节点会把旧节点踢下线**（旧终端收到 shutdown 并退出）。加上 `anonymous=True` 后会自动追加随机后缀（如 `listener_28642_1766197114`），多个实例才能同时存在。

---

### 2.6 任务 5：Turtlesim 小乌龟

#### 5.1 键盘控制

```bash
rosrun turtlesim turtlesim_node       # 终端 A
rosrun turtlesim turtle_teleop_key    # 终端 B
```

点击终端 B 使其获得焦点，按方向键控制乌龟移动。

![图17 键盘控制小乌龟](../imgs/task5-01-teleop.png)

#### 5.2 查看话题并从终端控制

```bash
rostopic list
rostopic info /turtle1/cmd_vel
```

确认：

- 速度话题：**`/turtle1/cmd_vel`**
- 消息类型：**`geometry_msgs/Twist`**

发送前进指令：

```bash
rostopic pub -r 2 /turtle1/cmd_vel geometry_msgs/Twist \
  '{linear: {x: 1.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}'
```

`-r 2` 表示每秒发布 2 次，线速度 `x=1.0` 使乌龟向前移动。

![图18 rostopic pub 控制乌龟](../imgs/task5-02-cmdvel.png)

#### 5.3 Python 程序画圆

`scripts/draw_circle.py`：

```python
#!/usr/bin/env python3
import rospy
from geometry_msgs.msg import Twist

def draw_circle():
    rospy.init_node('draw_circle', anonymous=True)
    pub = rospy.Publisher('/turtle1/cmd_vel', Twist, queue_size=10)
    rate = rospy.Rate(10)
    vel = Twist()
    vel.linear.x = 1.0
    vel.angular.z = 1.0
    while not rospy.is_shutdown():
        pub.publish(vel)
        rate.sleep()

if __name__ == '__main__':
    try:
        draw_circle()
    except rospy.ROSInterruptException:
        pass
```

线速度与角速度都不为零，乌龟一边前进一边转向，轨迹为半径 `r = v / ω = 1.0` 的圆。

![图19 Python 节点控制乌龟画圆](../imgs/task5-03-circle.png)

### 2.7 附加题：多乌龟 launch + 命名空间（选做）

#### （1）launch 文件

`beginner_tutorials/launch/two_turtles.launch`：

```xml
<launch>
  <!-- 第一只：命名空间 sim1 -->
  <group ns="sim1">
    <node pkg="turtlesim" type="turtlesim_node" name="turtlesim" output="screen"/>
  </group>

  <!-- 第二只：命名空间 sim2 -->
  <group ns="sim2">
    <node pkg="turtlesim" type="turtlesim_node" name="turtlesim" output="screen"/>
  </group>
</launch>
```

`<group ns="...">` 会给组内所有节点加上命名空间前缀，两个同名的 `turtlesim` 节点因此不会冲突。

启动：

```bash
roslaunch beginner_tutorials two_turtles.launch
```

![图20 两个 turtlesim 实例](../imgs/task6-01-launch.png)

#### （2）命名空间与话题

| 实例 | 命名空间 | 速度话题 |
|---|---|---|
| 第一只 | `sim1` | `/sim1/turtle1/cmd_vel` |
| 第二只 | `sim2` | `/sim2/turtle1/cmd_vel` |

只向 `/sim1/turtle1/cmd_vel` 发布：

```bash
rostopic pub -r 2 /sim1/turtle1/cmd_vel geometry_msgs/Twist \
  '{linear: {x: 1.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}'
```

只有 sim1 的乌龟前进，sim2 保持静止；换成 `/sim2/...` 则相反 —— 说明命名空间实现了隔离，两只乌龟可以被单独控制。

![图21 分别控制两只乌龟](../imgs/task6-02-two-cmd.png)

#### （3）rqt_graph 与 rqt_plot

`rqt_graph` 中可以看到两组「发布节点 → 速度话题 → turtlesim」的连接：

![图22 多实例通信关系](../imgs/task6-03-rqt_graph.png)

`rqt_plot` 订阅 `/sim1/turtle1/cmd_vel/linear/x`，曲线为恒定的 1.0：

![图23 线速度指令曲线](../imgs/task6-04-rqt_plot.png)

#### 2.8 目录结构

```
week2/
├── code/
│   ├── task1_linux/     
│   ├── task2_python/    
│   ├── task4_ros/       
│   └── task6_launch/    # 附加题 launch 文件
├── doc/
│   └── team_晁宇阳_week2_draft.md
└── imgs/ 
```

---

## 3. 遇到的问题与解决方法

### 问题 1：`apt update` 报大量「无法下载 / 连接超时」

- **现象**：安装 ROS 时大量 `无法下载 https://mirrors.tuna.tsinghua.edu.cn/...`，`E: 有几个软件包无法下载`。
- **尝试**：先换阿里云源，仍失败；`ping 223.5.5.5` 通但 `nslookup` 超时。
- **原因**：虚拟机所在网络（手机热点）DNS 解析异常，systemd-resolved 的本地转发器 `127.0.0.53` 无响应。
- **解决**：更换网络后确认 `getent hosts mirrors.aliyun.com` 正常；必要时停用 `systemd-resolved`，改用 `223.5.5.5 / 119.29.29.29` 静态 DNS。最终从阿里云源完成 ROS 安装。

### 问题 2：`dpkg` 锁被占用

- **现象**：`无法获得锁 /var/lib/dpkg/lock-frontend，锁正由进程 unattended-upgr 持有`。
- **原因**：Ubuntu 自动安全更新在后台运行 apt。
- **解决**：等待其结束（或 `sudo systemctl stop unattended-upgrades`），不强行 kill dpkg，避免包处于半配置状态。

### 问题 3：`catkin_install_python() called without required DESTINATION argument`

- **现象**：`catkin_make` 失败，报 `CMakeLists.txt:70 (catkin_install_python)`。
- **原因**：
  1. 用未加引号的 heredoc 写入，`${CATKIN_PACKAGE_BIN_DESTINATION}` 被 shell 展开为空；
  2. 更关键的是，`src/CMakeLists.txt` 只是指向 `/opt/ros/noetic/share/catkin/cmake/toplevel.cmake` 的**软链接**，在 VSCode 中编辑并保存时把系统模板文件写坏了，导致报错位置永远指向错误的行号。
- **解决**：`sudo apt install --reinstall ros-noetic-catkin` 恢复模板；把 `src/CMakeLists.txt` 重建为软链接；只修改 `src/beginner_tutorials/CMakeLists.txt`，并使用带引号的 `<<'EOF'` 写入。

### 问题 4：`rosrun` 报 `.../hello_ros.py: 成功`

- **现象**：执行 `rosrun beginner_tutorials hello_ros.py` 输出 `行 150: ...: 成功`，但没有任何日志。
- **原因**：脚本使用 CRLF 换行（在 Windows 编辑器里保存过），shebang 变成 `#!/usr/bin/env python3\r`，解释器路径找不到，bash 报出的错误文本异常。
- **解决**：`sed -i 's/\r$//' hello_ros.py` 去掉 `\r`，`chmod +x` 后再运行正常；VSCode 右下角把 `CRLF` 改为 `LF`。

### 问题 5：`python3 hello.py` 提示文件不存在

- **现象**：VSCode 里能看到 `hello.py`，但终端 `python3 hello.py` 报 `No such file or directory`，`ls -la` 目录为空。
- **原因**：文件只在编辑器缓冲区中，未真正保存到磁盘（或保存到了别的目录）。
- **解决**：确认标签页无小圆点（`Ctrl + S`），并用 `find ~ -name "hello.py"` 定位实际路径。


---

## 4. 总结与心得

### 4.1 模块理解

**（1）Linux 基础**

- 文件操作围绕「路径」展开，`mv` 与 `cp` 的区别、`rm` 不可恢复；
- 权限位 `rwx` 决定脚本能否被执行，`chmod +x` 是运行脚本的前提；
- `ps` 查看进程、`kill` 通过 PID 或作业号终止进程；
- `grep -r` 递归、`-n` 行号，是排查代码与日志的常用组合。

**（2）Python 基础**

`input()` 返回字符串，参与算术运算前必须 `int()` 转换；`print()` 是标准输出。脚本用文件保存、在终端运行，是后续 ROS 节点的基本形态。

**（3）ROS 架构**

- **Master（roscore）**：名字服务，负责节点注册与话题匹配；
- **Node**：独立进程，通过话题通信；
- **Topic / Message**：发布者（Publisher）向话题发消息，订阅者（Subscriber）通过回调接收；
- `queue_size` 控制消息缓存长度，`rospy.spin()` 维持节点运行，`anonymous=True` 避免同名节点冲突。

**（4）catkin 工作空间**

`src/` 放源码，`build/` 放编译中间文件，`devel/` 放生成的可执行脚本与环境脚本。`catkin_make` 本质是 CMake + make；`source devel/setup.bash` 把当前工作空间叠加到 ROS 环境中（overlay），这也是多工作空间并存的基础。

**（5）turtlesim 与话题控制**

`/turtle1/cmd_vel`（`geometry_msgs/Twist`）是控制接口，线速度与角速度的组合决定运动轨迹；`/turtle1/pose` 提供位置与朝向反馈。用 Python 周期发布速度指令，就能实现自动控制（如画圆）。

**（6）launch 文件与命名空间**

`roslaunch` 用一个 XML 文件描述要启动的多个节点及其参数，比逐个 `rosrun` 更适合系统级启动。`<group ns="sim1">` 给组内节点统一加命名空间，节点名和话题名都会带上 `sim1/` 前缀，从而让两个同类型节点（两只乌龟）互不干扰；这也是多机器人系统中隔离同名资源的常用手段。

### 4.2 心得

1. **报错要看上下文**：`CMakeLists.txt:70` 看起来像自己文件的问题，实际是软链接把系统模板写坏了 —— 学会用 `grep -rn`、`nl -ba` 定位真实位置，比反复重试有效。
2. **环境问题占一半**：DNS、dpkg 锁、CRLF、软链接，这些和 ROS 本身无关，却是最常见的拦路虎；养成「先确认环境，再怀疑代码」的习惯。
3. **截图即证据**：每一步都留下终端输出，事后写报告时不至于凭记忆补细节。
4. **任务 1–5 是一条完整链路**：Linux → Python → ROS 安装 → 编译与通信 → 仿真控制，后面做 SLAM、导航时都要复用这套工作流。

---

## 附录 A：截图清单

| 编号 | 文件名 | 内容 |
|---|---|---|
| 1 | `../imgs/task1-01-file.png` | 文件创建/移动/删除 |
| 2 | `../imgs/task1-02-grep.png` | `grep -rn` 搜索 |
| 3 | `../imgs/task1-03-apt.png` | apt 安装 + dpkg 验证 |
| 4 | `../imgs/task1-04-ps.png` | ps 与 kill |
| 5 | `../imgs/task2-01-hello.png` | hello.py 运行 |
| 6 | `../imgs/task2-02-sum.png` | sum.py 两组输入输出 |
| 7 | `../imgs/task3-01-env.png` | ROS 环境变量 |
| 8 | `../imgs/task3-02-roscore.png` | roscore |
| 9 | `../imgs/task3-03-rosnode.png` | rosnode list |
| 10 | `../imgs/task4-01-catkin_make.png` | catkin_make |
| 11 | `../imgs/task4-02-package.png` | 功能包创建 |
| 12 | `../imgs/task4-03-hello.png` | hello_ros.py |
| 13 | `../imgs/task4-04-cmakelists.png` | CMakeLists 新增 |
| 14 | `../imgs/task4-05-talker.png` | talker 输出 |
| 15 | `../imgs/task4-06-listener.png` | listener 输出 |
| 16 | `../imgs/task4-07-rqt_graph.png` | rqt_graph |
| 17 | `../imgs/task5-01-teleop.png` | 键盘控制 |
| 18 | `../imgs/task5-02-cmdvel.png` | rostopic pub 控制 |
| 19 | `../imgs/task5-03-circle.png` | 画圆 |
| 20 | `../imgs/task6-01-launch.png` | 附加题：两个 turtlesim 实例 |
| 21 | `../imgs/task6-02-two-cmd.png` | 附加题：分别控制 |
| 22 | `../imgs/task6-03-rqt_graph.png` | 附加题：rqt_graph |
| 23 | `../imgs/task6-04-rqt_plot.png` | 附加题：rqt_plot 曲线 |

## 附录 B：附加题说明

附加题已完成：使用一个 launch 文件启动两个 turtlesim 实例，分别置于 `sim1`、`sim2` 命名空间下，速度话题相应变为 `/sim1/turtle1/cmd_vel` 与 `/sim2/turtle1/cmd_vel`。通过向不同话题发布 `geometry_msgs/Twist`，验证了两只乌龟可以被单独控制；并用 `rqt_graph` 查看通信关系、`rqt_plot` 查看线速度指令曲线（恒为 1.0）。launch 文件见 `code/task6_launch/two_turtles.launch`。
