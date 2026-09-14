# 外部资源清单（2026-09-14 联网核查，全部公开、无需账号）

## 官方样例与教程（昇腾平台主线）

| 资源 | 链接 | 用途 | 对应得分点 |
|---|---|---|---|
| Ascend EdgeAndRobotics（官方边缘机器人样例） | `https://gitcode.com/cann/EdgeAndRobotics`（自 gitee.com/ascend 迁移） | `Samples/YOLOV5USBCamera`（USB 摄像头 yolov5s 实时检测）；`DetectionRetrainingAndInfer`（ssd-mobilenet 重训练全流程）；`ClassificationRetrainingAndInfer`（resnet18 重训练）；`Peripherals/USBCamera`、`MIPICamera` | 基础项 4/6、冲优"重训练" |
| MindSpore Orange Pi 学习资源库 | `https://github.com/mindspore-lab/orange-pi-mindspore` | notebook 教程：环境→训练→推理全流程 | 冲优"重训练" |
| MindSpore Orange Pi 环境搭建指南 | mindspore.cn → tutorials → orange_pi（版本矩阵） | 镜像/驱动/CANN/MindSpore 配套版本权威依据 | 基础项 2 |
| 昇腾文档中心 | `https://www.hiascend.com/document`（CANN / AscendCL / ATC） | 模型转换（ATC→.om）与推理 API | 基础项 6 |
| 昇腾社区技术文章《香橙派AIpro外设接口样例大全》 | hiascend.com 搜标题 | MIPI/USB 相机、音频、显示外设样例入口 | 基础项 4 |

## 硬件资料

| 资源 | 链接 | 用途 |
|---|---|---|
| Orange Pi AIpro 官方下载页 | `http://www.orangepi.cn/html/hardWare/computerAndMicrocontrollers/service-and-support/Orange-Pi-AIpro.html` | 镜像、用户手册、原理图；**严格区分 8T 与 20T** |
| 踩坑记录（UESTC 20T 配置指南） | `https://github.com/Mulinjushi/Orangepi` | 镜像版本坑、PD65W 供电坑、烧录工具 rufus |
| 默认账户 | 系统预装：`HwHiAiUser` / `Mind@123`；串口 115200 | 首次登录 |

## 旧平台算法参考（只借鉴思想）

| 资料 | 位置 | 借鉴点 |
|---|---|---|
| Yahboom Rosmaster 教程 | `课程设计-小车/` | HSV 选色→ROI 线心→PID；gmapping/cartographer 思路；ROS2 Foxy 节点结构 |
| ROS2 源码包 | `…\16、程序源码汇总\source_code.rar`（tar 可读） | robot_localization EKF 等，仅算法参考 |

## 本仓库固化能力

| 能力 | 位置 | 说明 |
|---|---|---|
| rubric-check 技能 | `.opencode/skills/rubric-check/` | 任务→得分点对照，立项前必过 |
| doc-extract 技能 | `.opencode/skills/doc-extract/` | 无 Python/COM 环境下提取 doc/pptx/rar |
| lab-log 技能 | `.opencode/skills/lab-log/` | 实验记录规范（报告 30% 素材库） |
