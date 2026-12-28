# Week 5 实验报告 —— 判断到达与连续停稳

| 项目 | 内容 |
|---|---|
| 姓名 | 晁宇阳 |
| 学号 | 2025010046 |
| 班级 | cs2 |
| 日期 | 2026-12-28 |
| 仓库 | https://github.com/chao3322/week1 |
| 项目 | 项目 4 · 基于小车的定点巡检与拍照 |

> 本周为离线处理：不发导航目标、不控制底盘、不导出照片。输入来自随任务书下发的
> `week5_stop.bag`（手动驾驶录包，约 398 MB），原始包保留在组内共享位置，仓库只提交导出的
> `data/*.csv` 与全部代码、结果、日志。

---

## 1. 实验任务与输入

### 1.1 课程目标

1. 让巡检程序对同一目标只确认一次「连续停稳」；
2. 能解释「提前一条记录为什么还不能确认」；
3. 用事件回放查出误触发原因，保存唯一确认记录，交给 Week6 取图程序。

### 1.2 现场单点输入

| 字段 | 值 |
|---|---|
| 地图标识 | `p3_map` |
| 坐标系 | `map` |
| 目标号 | `week5_stop_01` |
| 目标位置 | x = −5.322054696 m，y = 12.450762265 m |
| 朝向 | 89.353505° |

`inputs/field/p3_map.yaml` 中上述字段与任务书一致（核对结果见 `results/logs/field_check.json`，
map_id / frame / name / x / y / yaw 全部 `*_ok = true`）。

### 1.3 录包内容（`results/threshold_basis.json`）

| 话题 | 类型 | 消息数 | 坐标系/单位 |
|---|---|---|---|
| `/odom` | nav_msgs/Odometry | 7667 | `odom → base_link`，速度 m/s、rad/s |
| `/amcl_pose` | PoseWithCovarianceStamped | 30 | `map` |
| `/tf` | TFMessage | 10482 | 含 `map → odom`（806）、`odom → base_link`（7667）等 |
| `/ascamera_hp60c_ln_1/rgb/image0` | sensor_msgs/Image | 798 | `color0`，640×480，bgr8 |

时间戳范围（相对第一条 `/odom` 消息）：

| 数据 | 区间（s） |
|---|---|
| `/odom` | 0 – 80.487 |
| 原图 | 0.083 – 80.437 |
| `map → odom` TF | 0.91 – 81.36 |
| `/amcl_pose` | −12.28 – 69.07（仅在运动时更新） |

定位采用 **`map → odom` TF 与 `odom` 位姿合成**（95 Hz），而非稀疏的 `/amcl_pose`；合成结果与
`/amcl_pose` 在共同时刻的平面偏差 < 0.06 m。

---

## 2. 任务 1：三点配置与目标关联

### 2.1 三点配置与校验

保留 Week4 单点原件 `inputs/week4/waypoints.yaml`（`wp1`），在副本
`inputs/week4_3pt/waypoints.yaml` 中增加两个有效点：

| 点名 | x (m) | y (m) | yaw (°) |
|---|---|---|---|
| wp1 | 3.0 | 3.0 | 29.05 |
| wp2 | 6.5 | 2.5 | 120.0 |
| wp3 | 1.5 | 5.5 | −45.0 |

校验程序 `code/validate_points.py` 检查：地图标识、`frame == map`、点名唯一且非空、x/y 有限且在
闭区间边界内、yaw 有限且在 [−180,180]、列表顺序。运行结果：

- 合法三点：`PASS: 3 points, map=site_a, order=['wp1','wp2','wp3']`；
- 故意错误副本 `waypoints_bad.yaml`（点 2 与点 1 重名、x=12.0 越界、yaw=200°）报：
  - `points[1]: duplicate name 'wp1'`
  - `points[1].yaw: 200.0 outside [-180, 180]`
  - `points[1]: (12.0, 3.0) outside bounds`

### 2.2 运行号与目标号

| 概念 | 规则 | 说明 |
|---|---|---|
| 点位名（point） | `wp1` / `wp2` / `wp3` | 配置文件里的巡检点名称 |
| 目标号（goal_id） | 每次派发唯一 | 一次派发对应一个 goal_id |
| 运行号（run_id） | 一轮作业唯一 | 区分「旧运行 / 新运行」 |
| 现场派发 | `field_r1` / `field_g1` | 真实录包单点实测 |

### 2.3 目标关联状态机

`code/week5_core.py` 的 `ArrivalTracker`：

- `dispatch(...)`：新派发，**清空**成功标志、计时起点、触发锁；
- `on_success(...)`：仅当 `run_id / goal_id / map_id` 都匹配且 `status == 3` 才接受；
  迟到/旧目标/其他目标/非成功一律拒绝；
- `step(...)`：每条速度消息判断是否进入连续停稳。

### 2.4 合成事件验证（A 迟到 / B 未满两秒 / C 正常）

场景 `task1_abc`（日志 `results/scenarios/task1_abc*.csv`）：

| 步骤 | 事件 | 结果 |
|---|---|---|
| A 派发 | r1/gA/wp1 @0 s，成功 @1 s | 接受 |
| 切到 B | r1/gB/wp2 @2 s | 清空 A 的成功标志、计时起点与锁 |
| A 迟到 | r1/gA 成功 @3 s | **拒绝**（`old_run_or_other_goal`） |
| B 停 1.4 s | 4.1–5.5 s | 未满 2 s，不确认 |
| B 再动 | 5.8 s v=0.10 | 计时复位 |
| 切到 C | r1/gC/wp3 @6 s | 清空 |
| C 停 ≥2 s | 6.2–8.5 s | **确认一次 @8.2 s** |

### 2.5 旧运行 / 其他目标 / 未成功 / 位置边界

- `task1_bad_events`：成功事件分别带 `run_id=r0`（旧运行）、`goal_id=g9`（其他目标）、
  `status=2`（未成功）→ 三者都被拒绝，无确认；
- `task1_no_success`：只派发、无成功事件 → 无确认（`success_missing`）；
- `task1_boundary_exact`（误差恰好 0.35 m）→ **确认**；
  `task1_boundary_over`（误差 0.3501 m）→ **不确认**（`out_of_tolerance`），
  验证「≤ 0.35 m」为闭区间、略超即拒。

---

## 3. 任务 2：用实测速度连续计时

### 3.1 阈值与取值依据

从录包统计（`results/threshold_basis.json`）：

**静止噪声**（静止段去掉前 0.5 s 的减速残量）：

| 静止段（s） | 线速度最大 (m/s) | 线速度 p99 | 角速度最大 (rad/s) |
|---|---|---|---|
| 0.5 – 7.22 | 0.008 | 0.000 | 0.0033 |
| 40.59 – 59.96 | 0.017 | 0.000 | 0.0049 |
| 70.73 – 80.49 | 0.000 | 0.000 | 0.0000 |

**低速缓行段**（0.005 < v < 0.06 m/s）：37.10–37.64 s（v 最大 0.059、|wz| 最大 0.090）、
39.8–40.12 s、59.79–60.49 s（重新起步，v 最大 0.060）。

| 阈值 | 取值 | 依据 |
|---|---|---|
| 位置误差 | 0.35 m | 任务书给定 |
| 线速度上限 | 0.03 m/s | 静止噪声最大 0.017，取 1.8 倍；缓行 0.046–0.085 明显高于上限 |
| 角速度上限 | 0.02 rad/s | 静止噪声最大 0.0049，取 4 倍；原地转向 |wz| 0.05–0.38 明显高于上限 |
| 连续时长 | 2.0 s | 任务书给定 |
| 采样最大间隔 | 0.2 s | `/odom` dt 6.9–14.1 ms、`map→odom` dt 98–101 ms，0.2 s 容忍一次 10 Hz 定位丢失，又能拒绝 0.5 s 断档 |
| 定位有效期 | 0.5 s | `map→odom` 每 ~0.1 s 一帧，0.5 s 即 5 帧，仍远小于 20 s 的停靠期 |

**误判风险**：若存在持续 2 s 以上、线速度 < 0.03 m/s 且 |wz| < 0.02 rad/s 的极慢蠕动，
会被当作停稳。应对办法是再叠加「位置变化量」复核或下调线速度阈值到 0.02 m/s（本数据静止噪声
p99≈0，有足够余量）；本数据中缓行段速度 ≥ 0.046 m/s，故未被误判。

### 3.2 真实流回放（`code/run_real.py`）

处理链：派发（t=0）→ 离线成功事件（t=36.70 s，手标，非动作结果）→ 每条 `/odom` 消息：

1. 时间必须严格递增；重复/倒序、超间隔（>0.2 s）→ 计时复位；
2. 定位有效（`map→odom` 不晚于当前、年龄 ≤0.5 s）；
3. 平面误差 ≤0.35 m；
4. `hypot(vx,vy) ≤ 0.03` 且 `|wz| ≤ 0.02`；
5. 连续 2.0 s → 确认一次。

关键时间（相对第一条 odom）：

| 事件 | 时刻（s） |
|---|---|
| 离线成功事件（首次进入 0.35 m） | 36.70 |
| 真正停稳 / 计时起点 | 40.0734 |
| 确认（连续 2.0058 s） | 42.0792 |
| 停稳时平面误差 | 0.0748 m |

**为什么 36.7 s 还不能确认**：36.7–40.07 s 小车仍在做小幅度纠偏（v 0.046–0.085 m/s、
|wz| 0.05–0.14 rad/s 与原地转向），未满足速度阈值或连续性，故不断复位；直到 40.07 s 后才真正
停稳并开始计时，42.08 s 才积满 2 s。

### 3.3 手算核对「提前一条」

| 记录 | 时刻（s） | 累计（s） | 状态 |
|---|---|---|---|
| 前一条 | 42.0682 | 1.9948（< 2.0） | STOPPING，未确认 |
| 当前条 | 42.0792 | 2.0058（≥ 2.0） | CONFIRMED |

手算：40.0734 + 2.0 = **42.0734 s**；首个 ≥ 42.0734 s 的记录为 42.0792 s，即确认时刻，
与前一条（42.0682 s）只差 11 ms、累计差 0.011 s，但正跨过 2.0 s 分界。

### 3.4 日志字段

每条记录（`results/logs/real_log.csv`）保存：
`run_id, goal_id, point, map_id, input_source, event_source, stamp_ns, dispatch_ns, success_ns,
tf_stamp_ns, px_map, py_map, goal_x, goal_y, err_m, v_lin, w_abs, pose_age_s, timing_start_ns,
elapsed_s, state, reason, confirmed, confirm_ns`。
确认记录（`results/logs/real_confirm_pair.csv`）保留了前一条与当前条。

![图1 距离与速度时间线](results/plots/timeline.png)

![图2 地图轨迹与停稳计时窗口](results/plots/trajectory.png)

---

## 4. 任务 3：自建事件验证判定

`code/synthetic_tests.py` 共 15 个场景，汇总见 `results/scenarios/scenario_results.csv`。

### 4.1 真实流副本（同一目标、同一成功事件）

| 场景 | 改动 | 预期 | 实测 |
|---|---|---|---|
| task3_normal | 无 | 确认一次 @42.079 s | ✅ 一次 |
| task3_after_confirm | 无，读到 80.4 s（含 60.4 s 重新起步） | 仍只一次 | ✅ 一次 |
| task3_position_out | 每条误差 +0.40 m | 不确认 | ✅ 无（`out_of_tolerance`） |
| task3_speed_interrupt | 41.0 s 记录改 v=0.10 | 计时复位，重新积 2 s | ✅ 43.0552 s |
| task3_gap | 删掉 41.0–41.5 s（0.5 s 断档） | 断档复位，重新积 2 s | ✅ 43.5171 s |
| task3_duplicate | 41.0 s 处重复同一时间戳 | 重复时间拒绝，重新积 2 s | ✅ 43.0131 s |
| task3_reverse | 41.0 s 后回灌 40.5 s | 倒序拒绝，重新积 2 s | ✅ 43.0131 s |
| task3_old_goal_after_confirm | 45 s 注入旧运行/旧目标成功 | 忽略，仍只一次 | ✅ 一次 |

### 4.2 合成对照

| 场景 | 改动 | 预期 | 实测 |
|---|---|---|---|
| task3_two_far_records | 只有 1.0 s、4.0 s 两条停稳记录 | 断档，不确认 | ✅ 无 |
| task3_creep_vs_stop | 0.2–3.0 s 以 v=0.05 m/s 缓行，3.1 s 停 | 缓行不确认，停 2 s 后确认 | ✅ 5.1 s |

> 实采缓行段已在任务 2 中列出（37.10–37.64 s、59.79–60.49 s），无需补采；
> 对应时间段内均未误确认。

---

## 5. 单变量复测

**调整理由**：`max_gap_s` 决定多大的采样断档会被判为「计时中断」。取 0.2 s 能拒绝 0.5 s 断档，
但若定位频率更低会被误打断；取 0.6 s 则容忍更久，但可能「跨过」一段短暂运动。为量化该取舍，
在**唯一改动** `max_gap_s`（其余阈值、目标、成功事件、数据全部不变）的前提下复测 task3_gap 副本。

| 阶段 | max_gap_s | 计时起点（s） | 确认时刻（s） |
|---|---|---|---|
| before（`results/retest_before/`） | 0.2 | 41.5122（断档后重启） | 43.5171 |
| after（`results/retest_after/`） | 0.6 | 40.0734（未中断） | 42.0792 |

结论：断档 0.5 s 在 0.2 s 阈值下触发复位、确认推迟 1.44 s；放宽到 0.6 s 后断档被容忍、确认回到
42.08 s。复测证明了阈值对确认时刻的定量影响，保留 0.2 s 作为提交值（更保守、更抗跨段运动）。

---

## 6. 总结与心得

1. **一次确认**：用「成功标志 + 计时起点 + 触发锁」三态配合 `confirmed` 锁，同一目标只产出一次
   `confirm_ns`；Week6 在同一轮、同一时钟下找严格晚于确认时刻的两张不同原图即可。
2. **提前一条不能确认的原因**：连续时长按「消息时间差」累计，前一条累计 1.9948 s < 2.0 s，
   下一条才 2.0058 s；这也是 36.7 s 已进入 0.35 m 但仍不能确认的根源——还在纠偏、未停稳。
3. **阈值要可复现**：静止噪声、缓行段、采样间隔都从实采分布统计得到，避免拍脑袋取值；
4. **离线事件要标清**：录包为手动驾驶，成功事件是 `offline_manual_marker`（手标依据：36.69 s
   首次进入 0.35 m、40.09 s 后停稳），**不是**「车辆导航已成功」的动作结果，报告与日志均写清来源。

## 附录 A：事件字段表

| 字段 | 含义 |
|---|---|
| run_id | 一轮作业编号 |
| goal_id | 一次派发的目标号（每次派发唯一） |
| point | 巡检点名（wp1/wp2/wp3/week5_stop_01） |
| map_id | 地图标识（site_a / p3_map） |
| stamp_ns / t_ns | 消息/事件纳秒时间戳 |
| status | 动作结果状态（3=SUCCEEDED） |
| source / event_source | `offline_dispatch_week5` / `offline_manual_marker` / `synth_*` |
| err_m / v_lin / w_abs | 平面误差 / 平面线速度 / 角速度绝对值 |
| timing_start_ns / elapsed_s | 计时起点 / 累计时长 |
| confirm_ns | 确认时刻（唯一） |
| state / reason | 状态与拒绝原因（`out_of_tolerance`、`moving`、`gap_too_large`、`duplicate_or_reverse_time`、`success_missing`、`old_run_or_other_goal` 等） |

## 附录 B：文件清单

见 `week5/README.md` 的目录结构与运行顺序；关键产出：

- `code/week5_core.py`（状态机）、`run_real.py`、`synthetic_tests.py`、`validate_points.py`、
  `threshold_analysis.py`、`plot_real.py`、`retest_gap.py`、`bag_to_csv.py`；
- `results/logs/real_summary.json`、`real_log.csv`、`real_confirm_pair.csv`、`field_check.json`；
- `results/scenarios/scenario_results.csv` + 15 组场景日志；
- `results/threshold_basis.json`、`results/timeline_segments.csv`；
- `results/plots/timeline.png`、`trajectory.png`；
- `results/retest_before|after/`（单变量复测前后）。
