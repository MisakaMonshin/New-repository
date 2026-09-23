# 验收演示速查手册（MobaXterm 直接照抄）

> 用法：左边看模块编号，右边**整段**复制 → 粘进 MobaXterm 回车。
> ⚠️ **每个代码块的第一行 `cd ~/ZZZ` 千万不能省**（代码全在 ~/ZZZ 下，直接跑会报 No such file）。
> 应急永远记住两条：`pkill -f patrol.py`（或对应程序名）；车端菜单版 `bash tools/demo.sh`。

## 0. 上场前 3 分钟（一条条跑）

```bash
ssh car
cd ~/ZZZ
sudo -n pkill -f '[r]osmaster_main.py'
python3 tools/read_params.py          # 看 电池 raw ≥110（最好 120）
python3 tools/lidar_smoke.py          # 雷达 ~100 点/圈、距离 0.2~8m 级为正常
```

## 1. 数据面板（开场投大屏｜基础 2/4 + 加分）

```bash
python3 tools/web_view.py
```

> 然后在**电脑浏览器**打开 `http://192.168.1.99:8080`
> ——相机画面 + 遥测回传 + 雷达极坐标同屏。停：Ctrl+C。

## 2. 四驱动轮正反转（基础 3｜⚠️车垫起、轮悬空）

```bash
python3 scripts/oncar_check.py --port /dev/myserial --speed 25
```

> 看点：M1–M4 逐轮正反转 → 整车进退 → 原地旋转 → 麦轮横移。约 40 秒自动结束。

## 3. 相机存图（基础 4）

```bash
ffmpeg -y -f v4l2 -input_format mjpeg -i /dev/video0 -frames:v 1 data/cam_demo.jpg
```

## 4. WiFi 遥控（基础 5｜车放地、留 1m）

**首选：数据面板页面直接点按钮**（`http://192.168.1.99:8080` 右上"遥控"卡片）：
▲ 前进 / ▼ 后退 / ⟲ ⟳ 原地转 / ⇤ ⇥ 横移 / ■ 急停——零命令行、无窗口混淆。

备选（键盘遥控，**注意窗口**）——车端：

```bash
cd ~/ZZZ
python3 car/remote_server.py
```

电脑端（**另开一个 Windows PowerShell 窗口**，不是 ssh 窗口！）：

```powershell
.\.venv\Scripts\python.exe tools\keyboard_remote.py --host 192.168.1.99
```

> 按键喂给 PowerShell 窗口：W 前 / S 后 / A·D 原地转 / J·K 横移 / X 停 / F 遥测 / Q 退出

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
