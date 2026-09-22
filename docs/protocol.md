# ROSMASTER R2 扩展板串口协议（速查 / 报告用）

> 实车：Orange Pi AIpro(8T) 主控 + YAHBOOM **YB-MUE02-V2.0** 扩展板（STM32 底盘固件 V3.x）。
> 本表依据公开协议与官方 `Rosmaster_Lib` V3.3.9 整理，我方代码为**独立实现**
> （见 `car/protocol.py`）。参考快照：`15、硬件资料\通讯协议\*.xlsx`。

## 1. 帧结构（小端）

```
0xFF  0xFC  LEN  FUNC  DATA...  CHECKSUM
```

- 第 1 字节固定 `0xFF`；第 2 字节 `0xFC`=下行、`0xFB`=上行上报。
- `LEN = 帧总字节数 - 2 = 3 + len(DATA)`。
- `CHECKSUM = (LEN + FUNC + sum(DATA)) & 0xFF`。
- 多字节整型小端；浮点按 ×1000 放大后以 int16 传输。
- 串口：`115200 8N1`；板端设备名常用 `/dev/myserial`（厂家 udev 软链）。

## 2. 功能字（FUNC）

| FUNC | 名称 | DATA 布局 | 说明 |
|---|---|---|---|
| 0x01 | 自动上报开关 | `enable(0/1), forever(0x5F?)` | 每 10ms 循环上报 4 类数据 |
| 0x02 | 蜂鸣器 | `int16 ms` | 0 关 / 1 一直响 / ≥10 为时长 |
| 0x03 | 单路 PWM 舵机 | `id(1-4), angle(0-180)` | |
| 0x04 | 四路 PWM 舵机 | `a1,a2,a3,a4` | 无效位填 0xFF |
| 0x05 | RGB 灯 | `id(0-13/0xFF), r,g,b` | |
| 0x06 | RGB 特效 | `effect(0-6), speed(1-10), parm` | |
| 0x0A | 上报·速度 | `int16 vx,vy,vz(×1000), uint8 电量` | |
| 0x0B | 上报·MPU9250 原始 | 9× int16 | 陀螺 ±500dps、加计 ±2g |
| 0x0C | 上报·姿态角 | 3× int16 (÷10000) | **yaw,roll,pitch**(rad)，xlsx 字节序（2026-09-22 更正） |
| 0x0D | 上报·编码器 | 4× int32 | M1..M4 累计脉冲 |
| 0x0F | 复位状态 | `0x5F` | 停车+关灯+关蜂鸣器 |
| **0x10** | **电机 PWM** | `int8 m1..m4` (-100..100，127=保持) | 基础项3/开环 |
| **0x11** | **离散运动** | `car_type, state(0-7), int16 speed` | 0停1前2后3左移4右移5左转6右转7刹停 |
| **0x12** | **连续运动** | `car_type, int16 vx*1000,vy*1000,vz*1000` | 编码器闭环 |
| **0x13** | **速度 PID** | `int16 kp*1000,ki*1000,kd*1000, state` | K∈[0,10] |
| 0x14 | 偏航 PID | 同上 | |
| **0x15** | **车型** | `car_type, 0x5F` | X3=1,X3+ =2,X1=4,**R2=5** |
| 0x20 | 总线舵机 | `id, int16 pulse(96-4000), int16 time` | |
| **0x30** | **阿克曼中位角** | `id, angle(60-120), state` | |
| **0x31** | **阿克曼转向角** | `id(|0x80=同时调电机), angle(-45..45)` | 左负右正 |
| 0x50 | 请求数据 | `function, param` | 被动读取 |
| 0x51 | 固件版本 | — | |
| 0xA0 | 恢复出厂 | `0x5F` | |

## 3. R2 阿克曼要点

- 驱动：后轮 2×520 电机（M1/M2）+ 前轮 1 个转向舵机；**非四轮独立驱动**
  （与 14 班 PPT"四个驱动轮"表述不符，需向老师确认口径）。
- 连续运动限幅：`vx∈[-1.8,1.8] m/s`、`vy∈[-0.045,0.045]`、`vz∈[-3,3] rad/s`。
- 转向：`set_akm_steering_angle(angle, ctrl_car=True)` 可让底盘同时按转角调整两轮速度。
- **转向两条命令语义**（APP 协议 xlsx"阿克曼配置"节互证）：
  - `0x30` 中位角 = **前轮竖直向前**时的舵机角（60..120）；`state=0x5F` 写 Flash 永久，
    否则断电失效。标定工具 `tools/steer_sweep.py`（中位偏了会"一边几乎不转"）。
  - `0x31` 偏角 = 相对中位的舵机偏角（-45..45，**左负右正**）；`id|0x80` 让底盘同时差速
    调电机。实际轮角经转向连杆换算后小于指令角 → 尽量用满 ±45。
  - ⚠️ 这两条**不在**《Rosmaster扩展板与主控板通信协议.xlsx》，出自官方 Rosmaster_Lib
    V3.3.9 的整理；已与 APP 协议语义互证，上车后可再 diff 车上安装版核对字节序。

## 4. 代码与测试

- 实现：`car/protocol.py`（纯函数，无串口依赖）、`car/rosmaster.py`（pyserial 封装）。
- 单测：`tests/test_protocol.py`（`python tests/test_protocol.py` 全绿）。

## 5. A1 雷达测量节点（官方 sl_lidar_cmd.h 速查）

5 字节/节点（小端）：`sync_quality`（bit0=S 圈首、bit1=S̄ 互补校验、bits7-2=quality）
\+ `angle_q6_checkbit`（bit0=checkbit 恒 1、bits15..1=angle_q6，1/64°）
\+ `distance_q2`（**Q2 定点毫米，÷4**）。量程 0.15–12 m（A1M8 规格）。
解析实现见 `car/lidar_a1.py`（2026-09-22 逐位核对官方 SDK 重写）。
