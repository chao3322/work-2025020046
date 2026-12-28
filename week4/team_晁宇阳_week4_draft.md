# Week 4 实验报告 —— 巡检点位与导航目标预览

| 项目 | 内容 |
|---|---|
| 姓名 | 晁宇阳 |
| 学号 | 2025010046 |
| 班级 | cs2 |
| 日期 | 2026-12-21 |
| 仓库 | https://github.com/chao3322/week1 |
| 项目 | 项目 4 · 基于小车的定点巡检与拍照 |

---

## 1. 实验任务与目标

1. 自绘停车区，选择拍摄位置，按设备方向生成一个巡检点；
2. 分别识别点位文件的格式错误和与当前场地有关的越界错误；
3. 输出可读回的目标位姿，用图和角度检查车头朝向，供下周（Week 5）判断到达。

本周只做「地图—点位—目标位姿」的离线配置与校验，不控制小车、不拍照。

---

## 2. 环境

| 项目 | 配置 |
|---|---|
| 系统 | Ubuntu 20.04.6 LTS（VirtualBox 虚拟机） |
| Python | 3.8.10 |
| 依赖 | PyYAML、matplotlib（`pip install pyyaml matplotlib`） |
| 工作目录 | `~/week4/`，按地图标识组织为 `site_a/` |

---

## 3. 任务 1：计算朝向并编写配置

### 3.1 场地与点位

在 `map` 平面中，0° 指向 +x、逆时针为正；相机朝车头安装。选择停车点 `P` 与设备点 `D`，
使方向分量 Δx、Δy 都非零且绝对值不相等：

| 量 | 值 |
|---|---|
| 地图标识 | `site_a` |
| 停车区边界 | xmin=0, xmax=10, ymin=0, ymax=8（单位 m） |
| 停车点 P | (3.0, 3.0) |
| 设备点 D | (7.5, 5.5) |
| Δx = Dx − Px | 4.5 |
| Δy = Dy − Py | 2.5 |

### 3.2 朝向计算

车头方向 = 设备坐标 − 停车点坐标的方向，用 `atan2` 求角：

```
θ = atan2(Δy, Δx) = atan2(2.5, 4.5) = 29.054° ≈ 29.05°
```

`code/make_config.py` 计算并绘图，输出 `dx = 4.5  dy = 2.5  yaw = 29.05404099077146`。

![图1 朝向计算输出](imgs/task1-direction.png)

### 3.3 配置文件

`site_a/site.yaml`：

```yaml
map_id: site_a
bounds:
  xmin: 0.0
  xmax: 10.0
  ymin: 0.0
  ymax: 8.0
device:
  x: 7.5
  y: 5.5
```

`site_a/waypoints.yaml`：

```yaml
frame: map
points:
- name: wp1
  x: 3.0
  y: 3.0
  yaw: 29.05
```

两者都放在以地图标识命名的同一目录 `site_a/` 下，按所选场地读取。

### 3.4 俯视图

`site_a/map_topview.png`：标注地图标识、原点、+x/+y、矩形停车区、停车点、设备点与朝向箭头。

![图2 带标注的俯视图](site_a/map_topview.png)

---

## 4. 任务 2：检查格式和停车范围

`code/validate_config.py` 用 `yaml.safe_load` 读取同一场地的两份配置，逐项检查：

- 地图标识非空且一致；
- 参考系 `frame == map`；
- `points` 为只含一个点的列表；
- 必填字段 `name / x / y / yaw`；
- `name` 非空、数值有限（`math.isfinite`）；
- 边界顺序 `xmin < xmax`、`ymin < ymax`；
- 点位是否落在闭区间 `[xmin,xmax] × [ymin,ymax]` 内。

### 4.1 两个错误副本

| 副本 | 触发错误 | 改动 |
|---|---|---|
| `waypoints_bad_missing.yaml` | 必填字段缺失 | 删除 `yaw` |
| `waypoints_bad_outside.yaml` | 坐标越界 | `x: 3.0 → 12.0` |

### 4.2 三种运行结果

```bash
python3 code/validate_config.py site_a/site.yaml site_a/waypoints.yaml site_a
python3 code/validate_config.py site_a/site.yaml site_a/waypoints_bad_missing.yaml site_a
python3 code/validate_config.py site_a/site.yaml site_a/waypoints_bad_outside.yaml site_a
```

| 情况 | 结果 |
|---|---|
| 原件 | `PASS: 配置合法` |
| 缺字段 | `FAIL: 点位缺少字段 yaw` |
| 越界 | `FAIL: 点位 (12.0, 3.0) 超出停车边界 [0.0, 10.0] x [0.0, 8.0]` |

![图3 三种校验结果](imgs/task2-validation.png)

---

## 5. 任务 3：输出并反查目标位姿

### 5.1 导出 `goal_preview.json`

`code/export_goal.py` 把通过校验的点导出为：

```json
{
  "name": "wp1",
  "frame_id": "map",
  "position": {"x": 3.0, "y": 3.0, "z": 0.0},
  "orientation": {"x": 0.0, "y": 0.0, "z": 0.250836, "w": 0.968033}
}
```

纯偏航四元数按 `(x,y,z,w) = (0, 0, sin(θ/2), cos(θ/2))` 写入，θ = 29.05°（弧度 0.507）。

![图4 goal_preview.json 内容](imgs/task3-goal.png)

### 5.2 读回反查

读回位置和四元数，用 `θ = 2 · atan2(z, w)` 还原纯偏航，转成度后按整圈折算角差：

| 量 | 值 |
|---|---|
| 期望朝向 | 29.05° |
| 文件朝向 | 29.05° |
| 读回朝向 | 29.05° |
| 角度差 | −0.00° |

方向对照图 `site_a/goal_preview_compare.png`：从停车点指向设备的黑箭头与读回朝向的红箭头重合。

### 5.3 位置合法但朝向错误的副本

构造 `yaw = 120°` 的副本 `site_a/waypoints_bad_yaw.yaml`（位置仍合法），导出后读回：

```
angle diff = 90.95 deg
WARNING: 朝向与设备方向不一致！
```

对应图 `site_a/goal_bad_yaw_compare.png` 中红色箭头明显偏离设备方向，验证读回流程能发现朝向偏转。

![图5 读回偏差输出](imgs/task3-readback.png)

![图6 正确方向对照](site_a/goal_preview_compare.png)

![图7 错误方向对照](site_a/goal_bad_yaw_compare.png)

---

## 6. 一处调整的理由与复测前后结果

**调整**：目标朝向 `yaw` 由 120° 改为实测几何朝向 29.05°（唯一变量，其余字段不变）。

**理由**：120° 是人为构造的「位置合法但朝向错误」副本，用于验证读回检测；最终目标应使用
`atan2(Δy, Δx)` 得到的真实设备方向 29.05°。

| 阶段 | yaw | 读回朝向 | 角度差 | 检测 |
|---|---|---|---|---|
| 复测前 | 120° | 120° | +90.95° | WARNING，检出 |
| 复测后 | 29.05° | 29.05° | −0.00° | 正常 |

复测前结果在 `site_a/goal_bad_yaw.json` 与 `goal_bad_yaw_compare.png`；复测后结果在
`site_a/goal_preview.json` 与 `goal_preview_compare.png`。

---

## 7. 问题与解决

1. **脚本路径**：`make_config.py` 内用相对路径 `site_a/…`，须在 `~/week4` 下运行，否则会生成
   `site_a/site_a/` 嵌套目录；已在 README/命令中固定为 `cd ~/week4`。
2. **截图需补**：任务 1 的朝向输出与任务 2 的校验汇总最初漏截，后重跑命令补上
   `imgs/task1-direction.png` 与 `imgs/task2-validation.png`。
3. **yaw 单位**：yaml 中以「度」记录、四元数计算前先转弧度，避免度数/弧度混用。

---

## 8. 总结

1. **朝向**：用 `atan2(Δy, Δx)` 直接得到设备相对停车点的方向角，避免手工象限判断出错；
2. **配置分层**：`site.yaml` 管场地（地图标识 + 边界 + 设备），`waypoints.yaml` 管点位（frame + 单点），
   目录按地图标识命名，读取时按场地选择；
3. **校验**：格式错误（缺字段）与场地错误（越界）分开识别，边界用闭区间，`isfinite` 拒绝 NaN/Inf；
4. **目标位姿**：纯偏航四元数 `(0,0,sin(θ/2),cos(θ/2))`，读回 `2·atan2(z,w)` 可无损还原朝向，
   用于 Week5 判断「是否到达、是否停稳」。

---

## 附录 A：截图清单

| 编号 | 文件 | 内容 |
|---|---|---|
| 1 | `imgs/task1-direction.png` | atan2 朝向计算输出 |
| 2 | `imgs/task2-validation.png` | 三种校验结果 |
| 3 | `imgs/task3-goal.png` | goal_preview.json 内容 |
| 4 | `imgs/task3-readback.png` | 读回偏差输出（含错误副本） |
| 5 | `site_a/map_topview.png` | 带标注俯视图 |
| 6 | `site_a/goal_preview_compare.png` | 正确方向对照 |
| 7 | `site_a/goal_bad_yaw_compare.png` | 错误方向对照 |

## 附录 B：文件清单

| 路径 | 内容 |
|---|---|
| `code/make_config.py` | 生成 site_a 配置与俯视图 |
| `code/validate_config.py` | 格式与越界校验 |
| `code/export_goal.py` | 导出 goal_preview.json 并读回反查 |
| `site_a/site.yaml`、`site_a/waypoints.yaml` | 场地与点位原件 |
| `site_a/waypoints_bad_*.yaml` | 缺字段 / 越界 / 错误朝向副本 |
| `site_a/goal_preview.json` | 最终目标位姿 |
| `site_a/goal_bad_yaw.json` | 错误朝向副本的目标 |
| `imgs/`、`site_a/*.png` | 截图与对照图 |
