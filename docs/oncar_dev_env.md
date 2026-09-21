# 小车开发/调试环境准备（上车前）

> 目标：笔记本能**远程登录小车、直接编辑文件、跑脚本、传文件、串口调试**。
> 链路：笔记本 ──(WiFi/网线同网)──► Orange Pi AIpro ──(USB 串口)──► STM32 扩展板。

## 1. 电脑端（PC）

| 项目 | 现状 | 待办 |
|---|---|---|
| SSH/SCP 客户端 | ✅ Windows 自带 OpenSSH 9.5 | 无 |
| **VSCode** | ✅ 已装（`D:\Microsoft VS Code`） | 装扩展：**Remote-SSH**、Python、Jupyter |
| **SSH 密钥** | ❌ 无 `~/.ssh` | 生成 ed25519 密钥，并部署公钥到车（免密） |
| **SSH config** | ❌ 无 | 加 `Host car` 别名（`scripts/ssh_config.example`） |
| 部署脚本 | — | ✅ `scripts/deploy_to_car.ps1` |
| 可选 MobaXterm | ❌ 未装 | 需要图形串口/VNC 再装 |

VSCode 扩展安装命令：

```powershell
code --install-extension ms-vscode-remote.remote-ssh
code --install-extension ms-vscode-remote.remote-ssh-edit
code --install-extension ms-python.python
code --install-extension ms-toolsai.jupyter
```

生成 SSH 密钥（本机执行）：

```powershell
ssh-keygen -t ed25519 -f "$env:USERPROFILE\.ssh\id_ed25519" -N "" -C "MisakaMonshin-car"
```

部署公钥到车（上车、能连上时执行；Windows 无 ssh-copy-id，用管道）：

```powershell
type "$env:USERPROFILE\.ssh\id_ed25519.pub" | ssh HwHiAiUser@192.168.1.11 "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
```

## 2. 网络（基础项 2 前置）

- 车与电脑**同网**：连车热点 `ROSMASTER`（`12345678`）或同一路由器/网线直连；
- 确认车 IP（看 OLED 或路由器 DHCP），`ping` 通；
- IP 若会变，建议在路由器给车**绑定静态 IP**，或车上设静态 IP。

## 3. 车上（板端）环境

```bash
uname -a; lsb_release -a           # 系统
free -h                            # 8/16GB=8T
npu-smi info                       # NPU 型号（决定 ATC 的 --soc_version）
ls /dev/myserial /dev/ttyUSB* /dev/video*   # 串口/摄像头设备
python3 --version
python3 -m pip install pyserial opencv-python   # 若被系统限制用 --user 或 apt
sudo usermod -aG dialout "$USER"   # 串口权限（重新登录生效）
ros2 --version 2>/dev/null || echo "无 ROS2"
python3 -c "import mindspore; print(mindspore.__version__)" 2>/dev/null || echo "无 MindSpore"
```

## 4. 硬件与驱动

| 物品 | 用途 | 备注 |
|---|---|---|
| **USB-TTL 串口线（CH340）** | 串口控制台/烧录 STM32 | 驱动本地已有：`05、…\Uart drive（CH340）.zip` |
| microSD 读卡器 / SSD 扩展坞 | 备份、重烧镜像 | 备用 |
| 网线、USB 摄像头线 | 有线/摄像头调试 | — |
| PD 65W 电源 | 供电（已具备） | 电脑 USB 带不动 |

## 5. 上车当天首次连接顺序

1. 同网 → `ping 192.168.1.11`；
2. 首次密码登录 `ssh HwHiAiUser@192.168.1.11`（密码 `Mind@123`；不行试 `pi`/`orangepi`/`yahboom`）；
3. 部署公钥（上面命令）→ 之后免密；
4. `.\scripts\deploy_to_car.ps1` 把本项目同步到车 `~/course_work`；
5. VSCode：`Remote-SSH` 连接 `car`，打开 `~/course_work`，直接在车上编辑/调试；
6. 跑 `python3 scripts/oncar_check.py --port /dev/myserial`（基础项 3）。

## 6. 常用速查

```powershell
# 连接
ssh car
# 传文件（单文件/整个项目见脚本）
scp file.txt car:~/course_work/
# 部署整个项目
.\scripts\deploy_to_car.ps1
# 车上跑脚本
ssh car "cd ~/course_work && python3 scripts/oncar_check.py --port /dev/myserial"
```
