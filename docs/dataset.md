# 数据集规范（巡线 / 检测）

> 依据老师给出的改进思路（`14班要求.pptx` 第 5、6 页）：**数据多样性决定效果**。
> 完整车道线约 **500 张见效，2000+ 张理想**；防碰撞/防跌落危险与安全每类约 2000 张。

## 1. 六要素多样性（车道线）

采集时让六个维度都覆盖到，不要只采"正中直行"：

| 维度 | 取值示例 |
|---|---|
| 光线 | 强光 / 正常 / 偏暗 / 逆光 |
| 小车横向位置 | 偏左 / 居中 / 偏右 |
| 行驶角度 | 直行 / 左弯 / 右弯 / S 形 |
| 视野内障碍物 | 无 / 有（模型小人、木箱、水瓶、手、书本等） |
| 周边环境 | 桌面 / 地面 / 有无人、灯光 |
| 车道线颜色 | 白 / 黑 / 红 / 黄 |

## 2. 命名约定

```
{prefix}_{tag}_{序号:05d}.jpg
tag = light{0..}_pos{L|C|R}_ang{Straight|Left|Right|S}_obs{n}_env{...}_clr{White|Black|Red|Yellow}
例：img_light0_posC_angS_obs0_envDesk_clrWhite_00042.jpg
```
便于按要素分组统计、复现实验。

## 3. 采集

```bash
python tools/collect_dataset.py --source 0 --out data/raw \
    --tag "light0_posC_angS_obs0_envDesk_clrWhite" --interval 0.3 --count 500
```
- 另按老师建议做**对照实验**：车轮**贴胶带防抖 vs 不贴**各采一组，比较性能；
  路线加入 **±60° 摆动与 S 形** vs 只走直线。

## 4. 标注

- 目标：巡线任务可先做"线区域分割/关键点"，检测任务用矩形框。
- 工具：`labelImg`（Pascal VOC/YOLO 格式）或 `labelme`；本机安装：
  `python -m pip install labelimg`（若 3.14 无 wheel，用 3.11/3.12 venv）。
- 类别建议：`line`（车道线）、`obstacle`（障碍物，可选）。
- 划分：训练/验证/测试 = 8:1:1，按"场景"切分，避免同场景泄漏。

## 5. 目录

```
data/
├─ raw/        原始帧（不入库，.gitignore 已忽略）
├─ labels/     标注文件
└─ splits/     train.txt / val.txt / test.txt
```

## 6. 质量自查

- 覆盖六要素；每类样本量大致均衡；
- 抽查标注框贴合目标，无漏标误标；
- 保留一份"采集参数记录"（时间/地点/光照/路线）便于报告复现。
