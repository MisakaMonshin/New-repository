# 厂家参考代码研读（仅借鉴思路，不照抄）

> 来源：`source_code.rar` 内 ROS2 包（与车上 `~/yahboomcar_ws` 同系列）。
> 抽取要点：`yahboomcar_bringup/patrol.py`（路径巡逻）、`yahboomcar_laser/laser_Avoidance_a1_R2.py`（雷达避障 R2 版）。

## 1. 厂家雷达避障（laser_Avoidance_a1_R2）核心设计

| 要素 | 厂家做法 | 我们的吸收/差异 |
|---|---|---|
| 数据源 | ROS1 `/scan`（LaserScan）+ numpy | 自写 A1 驱动直出点云（不依赖 ROS） |
| 判障方式 | **分区计数**：前 \|angle\|>160°、左/右各 ±(180-LaserAngle)±20°，`dist<ResponseDist*1.5` 的点数 **>10** 触发 | 双侧结合：分区计数+最小距离（后续可把"单点不算、计数>10"吸收进 patrol.py，抗噪声） |
| 阈值参数 | `ResponseDist=0.55m`（计障阈值×1.5=0.825m）、`LaserAngle=40°` | 我们的 `--stop-dist 0.25`/`GO_CLEAR 0.6m` 可与 0.55/0.82 对齐 |
| 行为 | **避让不停车**：linear 恒定、angular ±1.0 rad/s 边转边走，持续 0.2~0.5s 再下帧决策 | 我们目前绕行时同时带转向+直行，逻辑近似；可改为"转向瞬间不降速" |
| 决策表 | 前/左/右三区计数 → 10 种情形矩阵（并/且逐条分支） | 我们简化为"前方比起哪侧更空就往哪绕"，逻辑等价子集 |
| 急停 | 只有手柄接管（Joy_active）才停车 | 我们保留急停（验收安全）更合适 |

## 2. 厂家路径巡逻（patrol_a1_R2）要点

基于**里程计/TF**：Command=Square（正方形路径）/LengthTest（直线测长）/Circle（原地转 360°）；
`Length=1.0m`、`RotationTolerance=0.3` 等参数驱动"走多远、转多准"，靠 odom 累积位姿闭环。
我们**没有 ROS/TF**，对应实现= 雷达数据 + `0x0C` IMU 姿态 + 编码器速度环：
- 巡线（O3，已有 HSV+PID）；
- 转向闭环可用 `set_car_motion`（固件内 PID）+ IMU yaw 修正（0x0C）；
- 走固定长度直线可用编码器积分。

## 3. 对我们代码的反哺（记入待办）

- [ ] patrol.py 的 `fwd/side_min` 升级为 **分区计数** 模式（< ResponseDist*1.5 的点 >10 才算该区有障碍），
  借鉴其参数：ResponseDist≈0.55、前区 ±20°、左右区 ±20~40°。
- [ ] 避让期间保持低速直行（对照厂家 linear=0.5）。
- [ ] 报告素材：把"我们的自写驱动 vs 厂家 ROS 依赖"写成对比（加分项口径：不依赖 ROS 开机大程序，
  直接串口取数、延迟更低；引用本仓库 `docs/protocol.md`）。

> 查重红线：本文件只记录**参数与思路**；代码各自为独立实现，报告各自撰写。
