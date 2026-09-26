# 验收演示速查手册（MobaXterm 直接照抄）

> 用法：左边看模块编号，右边**整段**复制 → 粘进 MobaXterm 回车。
> ⚠️ **每个代码块的第一行 `cd ~/ZZZ` 千万不能省**（代码全在 ~/ZZZ 下，直接跑会报 No such file）。
> 应急永远记住两条：`pkill -f patrol.py`（或对应程序名）；车端菜单版 `bash tools/demo.sh`。

## 0. 上场前 3 分钟（一条条跑）

```bash
ssh car
cd ~/ZZZ
sudo -n pkill -f '[r]osmaster_main.py'
sudo iw dev wlan0 set power_save off  # 防 WiFi 掉线（每次开机后跑一次，今天断连的元凶）
python3 tools/read_params.py          # 看 电池 raw ≥110（最好 120）
python3 tools/lidar_smoke.py          # 雷达 ~100 点/圈、距离 0.2~8m 级为正常
```

## 1. 数据面板（开场投大屏｜基础 2/4 + 加分）

```bash
bash tools/panel_go.sh        # 一命令：清占用→启动→自检（等价于下面这句）
# python3 tools/web_view.py
```

> 然后在**电脑浏览器**打开 `http://192.168.1.99:8082`
> （8080 被同学 ROS 节点占用，我们的面板已固定用 8082，被占会自动顺延）
> ——相机画面 + 遥测回传 + 雷达极坐标同屏。停：Ctrl+C。

## 2. 四驱动轮正反转（基础 3｜⚠️车垫起、轮悬空）

```bash
python3 scripts/oncar_check.py --port /dev/myserial --speed 25
```

> 看点：M1–M4 逐轮正反转 → 整车进退 → 原地旋转 → 麦轮横移。约 40 秒自动结束。

## 3. 相机存图（基础 4）

```bash
ffmpeg -y -f v4l2 -input_format mjpeg -i /dev/video0 -frames:v 1 -update 1 data/cam_demo.jpg
```

## 3.5 灯光开关（老师要求）

```bash
python3 tools/light.py on        # 开灯（白色全亮）
python3 tools/light.py off       # 关灯
python3 tools/light.py red       # 换色：red / green / blue / yellow / purple / cyan
```

> 也可以直接在数据面板点 **💡 开 / 🌑 关 / 红 / 蓝**。

## 4. WiFi 遥控（基础 5｜车放地、留 1m）

**键盘控制·单窗口版（老师要求展示键盘控制 → 现场首选）**——就在 MobaXterm 的 ssh 窗口里跑：

```bash
cd ~/ZZZ
python3 car/keyboard_local.py
```

> 按键：**W 前 / S 后 / A·D 原地转 / J·K 横移 / X 停 / C 回正 / 1·2·3 调速 / L 灯 / Q 退出**
> 单窗口、无中转，敲错窗口的风险为零。

**方案二：数据面板按钮**（`http://192.168.1.99:8082` 右上"遥控"卡片）：▲▼⟲⟳⇤⇥■

**方案三：双窗口 UDP 键盘（经典版，备用）**——车端：



```bash
cd ~/ZZZ
python3 car/remote_server.py
```

电脑端（**另开一个 Windows PowerShell 窗口**，不是 ssh 窗口！）：

```powershell
.\.venv\Scripts\python.exe tools\keyboard_remote.py --host 192.168.1.99
```

> 按键喂给 PowerShell 窗口：W 前 / S 后 / A·D 原地转 / J·K 横移 / X 停 / F 遥测 / Q 退出

## 4.5 手柄遥控（借用其他组的手柄）

```bash
# 1) 手柄的 USB 接收器/线插到车上 → 先"认轴"（不动车，打印摇杆/按键编号）
python3 car/gamepad_drive.py --dry

# 2) 认准后实控：左摇杆=前后/平移，右摇杆X=转向；A=急停 B=灯光开关；
#    拔手柄/无操作 1.5 秒自动停车
python3 car/gamepad_drive.py --seconds 300
```

> 方向反了：前后反加 `--sign-fwd 1`；轴位不对（推动无反应）：参照 `--dry` 打印的编号
> 换 `--axis-fwd/--axis-strafe/--axis-turn`。默认参数适配 Xbox 系手柄。

## 5. 三选一任务演示（基础 6｜按现场挑一个）

### 5a 灯光跟随（推荐首选：复杂环境零误检）

```bash
python3 car/follow_light.py --seconds 60 --speed 20
```

> 手机开手电在车前 1.5~2m 挥动——车贴光走；贴近自动停；不追任何杂物。

### 5b 跟随人（靶子穿深色下装）

```bash
python3 car/follow_person.py --seconds 60 --speed 20
```

> 靶子 2m 外带着车走；其他人可故意走过（不抢锁）；贴 0.8m 内自停。

### 5c 自动寻路（含自动录像）

```bash
bash tools/patrol_demo.sh 45 0
```

> 纸箱挡前 0.5m、**留一侧 ≥1m 通道** → 车绕箱 → 移箱恢复直行。
> 录像自动落盘 `data/patrol_demo_*.mp4`。**人不要进车头 1m**。

## 6. 单独录像（给任意演示配证据）

```bash
bash tools/record_cam.sh 50 data/demo_xxx.mp4
```

## 7. 应急（背下来）

```bash
pkill -f patrol.py            # 紧急停车类（换成 follow_light/follow_person/remote_server 同理）
pkill -f web_view.py          # 停面板
```

| 状况 | 处置 |
|---|---|
| 电量 <110 | 充电 10 分钟再演示 |
| 转向方向反 | 退出程序，命令尾加 `--steer-sign -1` 重跑 |
| 避障左右反 | `patrol_demo.sh 45 0 --flip` |
| WiFi 断 | 重连热点；IP 变了用 `Get-NetNeighbor` 查（主机名 yahboom） |
| 一切失控 | 扩展板电源断电（最后手段） |
| **相机黑屏/拍照失败**（video0 不存在，搬运后常见） | **一条命令救场**：`bash tools/cam_rescue.sh`（自动释放占用+软拔插+验证） |

相机节点丢失时的软拔插（等效拔插 USB，实测有效）：

```bash
DEV=$(for d in /sys/bus/usb/devices/*/; do [ "$(cat $d/idVendor 2>/dev/null)" = "2bc5" ] && [ "$(cat $d/idProduct 2>/dev/null)" = "050f" ] && basename $d; done | head -1)
sudo sh -c "echo $DEV > /sys/bus/usb/drivers/usb/unbind"; sleep 2
sudo sh -c "echo $DEV > /sys/bus/usb/drivers/usb/bind"
```

> 执行后 `ls /dev/video0` 能列出即恢复；再重启数据面板（pkill web_view 后重开）。
