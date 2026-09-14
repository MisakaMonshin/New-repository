# 模型部署与重训练方案（基础项 6 + 冲优 A）

> 平台：Orange Pi AIpro **8T**（昇腾 NPU），CANN + AscendCL / MindSpore。
> 权威样例：`https://gitcode.com/cann/EdgeAndRobotics`（原 gitee 已迁移）。

## 1. 现成模型推理（基础项 6，先跑通）

1. 板端确认环境：`npu-smi info`、`python3 -c "import mindspore"`（若用 MindSpore）。
2. 取官方样例（任选其一）：
   - **C/AscendCL**：`Samples/YOLOV5USBCamera`（USB 摄像头 + yolov5s 实时检测）；
   - **Python/MindSpore**：`mindspore-lab/orange-pi-mindspore` 中目标检测/分类 notebook。
3. 编译/运行，确认能对画面做实时推理（先与小车控制解耦，只看推理）。
4. 叠加到**循线任务**：把检测/分割结果输入到巡线控制器（`car/vision/`）。

> 验收话术：能说清"输入→预处理→模型→后处理→控制"的完整链路与延迟。

## 2. 数据

按 `docs/dataset.md` 采集、标注、划分。目标 500+（理想 2000+）。

## 3. 重训练（冲优 A，两条路）

### 路线 A：昇腾官方重训练样例（推荐，报告好写）
- `Samples/DetectionRetrainingAndInfer`（ssd-mobilenet + 口罩数据集，检测全流程）
- `Samples/ClassificationRetrainingAndInfer`（resnet18，分类全流程）
- 按样例把数据集换成**我们的车道线/障碍物数据**，改类别数与路径。

### 路线 B：MindSpore（灵活）
- 参考 `mindspore-lab/orange-pi-mindspore` 的 notebook；
- 环境搭建按 `mindspore.cn → tutorials → orange_pi` 的版本矩阵（CANN/MindSpore 配套）。

训练产物：`.ckpt`（MindSpore）或 `.pt/.onnx` → 转 `.om`。

## 4. ATC 转离线模型（`.om`）

```bash
# 在板子/装有 CANN 的 Linux 上执行（Windows 本机不行）
atc --model=yolov5s.onnx \
    --framework=5 \
    --output=yolov5s_r2 \
    --input_format=NCHW \
    --input_shape="images:1,3,640,640" \
    --soc_version=Ascend310B4        # Orange Pi AIpro 用 310B 系列，按 npu-smi 实际值
```
> `--soc_version` 以板端 `npu-smi info` 显示的芯片为准；算子不支持时用 AOE/自定义算子。

## 5. 板端推理

- C/AscendCL：替换官方样例的模型路径与后处理（类别数）。
- Python：MindSpore Lite 或 `acl` 接口；也可先用 ONNX Runtime（CPU）验证算法、再上 NPU。

## 6. 对照实验与"清晰阐述"（拿满冲优 A）

| 对比项 | 变量 | 指标 |
|---|---|---|
| 数据集规模 | 500 vs 2000+ | 识别率 / 误检率 |
| 数据多样性 | 单场景 vs 六要素 | 泛化表现（换光线/位置） |
| 防抖 | 车轮贴胶带 vs 不贴 | 画面清晰度 / 稳定性 |
| 路线 | 直线 vs S 形+±60° | 巡线成功率 |
| 现成模型 vs 重训练 | 同一测试集 | 精度/速度对比 |

把上表结果写进报告"测试与结果分析"，答辩时按"问题—方法—数据—结论"讲清楚。
