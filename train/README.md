# train —— 模型重训练工作区

> 训练与 ATC 转换需在 **装有 CANN 的 Linux/板端** 执行，本机 Windows 仅做数据与脚本准备。

## 推荐流程（对应 `docs/retrain_plan.md`）

1. 准备数据（`tools/collect_dataset.py` + 标注），放到 `data/`。
2. 选样例：
   - 昇腾官方：`gitcode.com/cann/EdgeAndRobotics` → `Samples/DetectionRetrainingAndInfer`
     或 `ClassificationRetrainingAndInfer`，把数据集路径指向我们的数据。
   - MindSpore：`github.com/mindspore-lab/orange-pi-mindspore`。
3. 训练得权重 → 导出 ONNX/离线模型。
4. ATC 转 `.om`：见 `train/atc_convert.sh`（改 `--soc_version`）。
5. 板端推理，替换后处理类别数。

## 本目录文件

| 文件 | 说明 |
|---|---|
| `atc_convert.sh` | ATC 转换模板（Linux/板端执行） |
| `train_yolo.py` | YOLOv5/v8 训练骨架（可选路径，需在 Linux+GPU/NPU 环境跑） |

> 说明：本机未安装训练框架，骨架仅作流程占位与报告记录；实际以官方样例为准。
