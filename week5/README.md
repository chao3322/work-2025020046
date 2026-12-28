# Week 5 — 判断到达与连续停稳

基于小车定点巡检项目（项目 4）的离线处理：对同一目标只确认一次「连续停稳」，
并解释提前一条记录为何还不能确认。本周不发导航目标、不控制底盘、不导出照片。

## 目录结构

```
week5/
├── code/                    全部脚本（见下）
├── data/                    由 week5_stop.bag 导出的 CSV（已提交，免装 ROS 即可复现）
├── inputs/
│   ├── thresholds.yaml      阈值
│   ├── week4/               本人 Week4 原件（site.yaml / waypoints.yaml / goal_preview.json）
│   ├── week4_3pt/           三点副本（含故意错误副本 waypoints_bad.yaml）
│   └── field/p3_map.yaml    现场单点目标 p3_map / week5_stop_01
├── results/
│   ├── logs/                真实回放日志与核对文件
│   ├── scenarios/           15 个合成/改副本场景日志 + 汇总表
│   ├── plots/               timeline.png / trajectory.png
│   ├── retest_before/  retest_after/   单变量复测（前后分目录）
│   ├── threshold_basis.json  阈值依据
│   └── timeline_segments.csv 移动/静止/低速段
└── team_晁宇阳_week5_draft.md
```

## 原始录包（不提交到仓库）

- 文件名：`week5_stop.bag`（约 398 MB），保存在组内共享位置。
- 使用时段：包内话题时间跨度 80.49 s（相对第一条 `/odom` 消息 0 s）；停稳判断使用 36.70–42.08 s，阈值与分段分析使用全程。
- 本地放置：放到任意目录后运行 `python3 code/bag_to_csv.py /path/to/week5_stop.bag` 重新生成 `data/*.csv`。

## 环境

- Python 3.8+
- `pip install pyyaml matplotlib`（本仓库脚本直接读 `data/*.csv`，无需 ROS）
- 仅在需要重新导包时：`pip install rosbags lz4`

## 运行顺序

```bash
cd week5

# 1) 阈值与分段依据（读 data/*.csv）
python3 code/threshold_analysis.py

# 2) 真实流回放：目标关联 -> 位置检查 -> 连续停稳 -> 一次确认
python3 code/run_real.py

# 3) 三点配置校验（正/负例）
python3 code/validate_points.py inputs/week4/site.yaml inputs/week4/waypoints.yaml --expect-map site_a
python3 code/validate_points.py inputs/week4/site.yaml inputs/week4_3pt/waypoints.yaml --expect-map site_a --json-out results/config_3pt_check.json
python3 code/validate_points.py inputs/week4/site.yaml inputs/week4_3pt/waypoints_bad.yaml --expect-map site_a --json-out results/config_3pt_bad_check.json

# 4) 合成事件 + 真实流改副本（任务1 A/B/C、边界、任务3 全部场景）
python3 code/synthetic_tests.py

# 5) 图
python3 code/plot_real.py

# 6) 单变量复测（max_gap 0.2 s -> 0.6 s）
python3 code/retest_gap.py
```

## 核心结论（与报告一致）

| 项 | 值 |
|---|---|
| 现场目标 | p3_map / map / week5_stop_01 / (-5.322054696, 12.450762265) / yaw 89.353505° |
| 离线成功事件（手标） | t = 36.70 s（首次进入 0.35 m 内） |
| 计时起点 | t = 40.0734 s（真正停稳） |
| 确认时刻 | t = 42.0792 s（连续 2.004 s） |
| 停稳时平面误差 | 0.0748 m |
| 阈值 | 位置 0.35 m；线速度 0.03 m/s；角速度 0.02 rad/s；连续 2.0 s；采样最大间隔 0.2 s；定位有效期 0.5 s |
