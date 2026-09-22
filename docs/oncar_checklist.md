# 上车 checklist（一碰车就按此顺序刷基础项 1–6）

> 目标：在有限的上车时间里，最快把基础项 1–6 全部跑通并留下证据。
> 每步都截图/录像存到 `docs/log/assets/YYYY-MM-DD/`。
> ⚠️ 2026-09-22：§0/§1/§2 仍是旧平台（Orange Pi）口径**待整修**；实车 = 树莓派 5，
> `ssh pi@192.168.1.99`（密码 yahboom，已配免密 `ssh car`）。演示前流程以
> `docs/demo_script.md` §0 为准。

## 0. 让电脑与车同网（基础项 2 前置）

车当前 IP `192.168.1.11`（OLED 显示）。三选一：
1. 连车自发热点 `ROSMASTER`（密码 `12345678`）；
2. 车接实验室路由器 → 电脑连同一路由器；
3. 网线直连 → 给电脑设同段 IP `192.168.1.x`。

验证：`ping 192.168.1.11`。

## 1. 远程登录（基础项 2）

```powershell
# 官方镜像默认账户；若不行再试 pi / orangepi / yahboom
ssh HwHiAiUser@192.168.1.11      # 密码 Mind@123
```

## 2. 系统体检

```bash
uname -a && lsb_release -a         # 系统
free -h                            # 内存（8/16GB=8T，12/24GB=20T）
npu-smi info                       # NPU 型号/算力
ls /dev/myserial /dev/ttyUSB* /dev/ttyS*   # 串口设备
ls /dev/video*                     # 摄像头设备
python3 --version
```

## 3. 串口协议连通（基础项 3 前置）

```bash
# 在板子上（或把 car/ 拷到板子）运行自检脚本：
python3 scripts/oncar_check.py --port /dev/myserial
```
脚本会：设置车型 R2→开自动上报→蜂鸣器→后轮分别正反转→前舵机满舵左右→打印电池/编码器/姿态/中位角。

## 3.5 转向标定（转向不灵先做这个）

```bash
python3 tools/steer_sweep.py                # 读中位角 + 满舵扫描（±45），看两边行程对称否
python3 tools/steer_sweep.py --find-middle  # 轮不正：步进找"前轮正对车头"的中位角
python3 tools/steer_sweep.py --set-middle 96 [--save]   # 临时（断电失效）/永久（慎用）
```

## 3.6 雷达标定（判障方向/距离刻度）

```bash
python3 tools/lidar_smoke.py      # 纸箱放 1m 外：距离应 ≈1.0m（旧版 4 倍偏大已修）
python3 tools/lidar_polar12.py    # 纸箱放车正前 1m：记下出现的扇区 → 得 --angle-offset
# patrol --dry 把纸箱放车左侧：若计障出现在 R → 加 --flip
```

## 4. 基础项 3：驱动轮单独正反转

由 `scripts/oncar_check.py` 完成，或手动：
- 单电机：`set_motor(30, 0, 0, 0)` / `set_motor(-30, 0, 0, 0)`（M1 驱动轮）
- 整车：`set_car_run(1, 40)`（前进）→ `set_car_run(2, 40)`（后退）→ `set_car_run(0, 0)`（停）
- 转向：`set_akm_steering_angle(-30)` 左 → `(+30)` 右 → `(0)` 回正
录像：每个动作 3 秒。

## 5. 基础项 4：摄像头捕捉并保存

```bash
python3 tools/capture_image.py --source 0 --out data/raw/cam_check.jpg
```
- 若是 MIPI IMX219：用厂家 `MIPICamera` 样例；
- 若是深度相机 Astra Pro Plus（USB）：`ls /dev/video*` 后选对应索引。
确认生成图片且能正常打开。

## 6. 基础项 5：WiFi 遥控

- 手机装 **MakerControl**，连车热点/同网，输入车 IP 遥控；
- 或自写遥控（`ros2_ws/` 或 TCP）从笔记本发指令。
录像：手操前进/后退/转向各一段。

## 7. 基础项 6：现成模型推理（循线）

按 `docs/retrain_plan.md` §1 部署昇腾官方样例（`YOLOV5USBCamera` 或 MindSpore 等价样例），
先跑通"现成模型推理"，再叠加巡线控制。录像：车沿线行驶一段。

## 8. 采集训练数据（冲优 A 用）

```bash
python3 tools/collect_dataset.py --source 0 --out data/raw --tag "light0_posC_angS_clrWhite"
```
按 `docs/dataset.md` 的六要素多采（目标 ≥500，理想 2000+）。

## 9. 收尾

- 断电前 `set_car_run(0,0)` / `reset_car_state()`；
- 把今天的结果、照片路径写进 `docs/log/`。
