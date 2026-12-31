# 训练与复现实验

## 运行方式

先按根目录 README 建立 Python 虚拟环境。从仓库根目录打开 JupyterLab。

```bash
python -m pip install -r requirements-experiments.txt
python -m jupyter lab
```

每份笔记本使用独立内核，从第一格开始依次运行。首格根据当前目录定位仓库，支持从根目录和 notebooks 目录启动。建议使用 CUDA 显卡进行完整训练。依赖清单用于建立兼容环境，未锁定全部版本，数据源、硬件和软件差异会影响复现结果。

笔记本以无输出形式发布。运行后会在本地生成数据、权重、路径清单和可视化结果。打开已有项目时先备份自己的训练产物，部分单元格会重写同名文件。只加载自己生成或来源可信的检查点。

## 笔记本顺序

| 编号 | 内容 | 主要产物或依赖 |
| --- | --- | --- |
| [01](../notebooks/01_prepare_data.ipynb) | 检查计算环境、下载数据、提取彩色图片 | data/raw/color |
| [02](../notebooks/02_data_analysis.ipynb) | 统计类别、读图检查和样本展示 | results/eda/dataset_metadata.csv |
| [03](../notebooks/03_data_preprocessing.ipynb) | 核查叶片关联、处理跨集合冲突、生成训练与评估数据 | splits 下三份 CSV 和 class_to_idx.json |
| [04](../notebooks/04_baseline_cnn.ipynb) | 训练并评估基础卷积网络 | models/baseline_cnn_best.pth 和 results/baseline_test |
| [05](../notebooks/05_resnet18.ipynb) | ResNet18 迁移学习 | models/resnet18_best.pth |
| [06](../notebooks/06_mobilenetv3_fixed.ipynb) | MobileNetV3-Large 微调与测试 | models/mobilenetv3_best.pth 和 results/mobilenetv3/test_predictions.csv |
| [07](../notebooks/07_model_optimization.ipynb) | 在 06 的最佳权重上继续做类别加权实验 | models/mobilenetv3_weighted_best.pth |
| [08](../notebooks/08_model_evaluation.ipynb) | 原始实验的汇总、性能和图表分析 | results/model_evaluation |
| [09](../notebooks/09_gradcam.ipynb) | 为单张样图生成 Grad-CAM 关注区域图 | results/gradcam |
| [10](../notebooks/10_prediction_demo.ipynb) | 单图预测、历史记录和可选 Gradio 演示 | results/prediction_demo |

本仓库已经附带训练与测试清单，可独立运行 04、05、06。网页使用 06 的模型，不依赖 07。只想启动网站且使用随附模型时，无需重新训练。

## 数据与划分

仓库已附带原图和划分，日常运行可跳过 01～03。若从源数据重新构建，01 使用 Hugging Face 上的 [mohanty/PlantVillage](https://huggingface.co/datasets/mohanty/PlantVillage) 及其中的 data.zip。03 还会读取原始 train、test 清单和 leaf_grouping/leaf-map.json。首次运行需要访问数据源；05、06 需要下载 TorchVision 预训练权重。请为压缩包、解压图片、缓存和检查点预留磁盘空间。

本次实验从 54,305 张彩色图片中处理了 15 张跨集合冲突样本，最终每个集合均包含 38 个类别。03 的中间结果位于 data/splits，训练读取的是根目录 splits。重新生成的 CSV 可能包含机器的绝对路径，换电脑后建议重跑 02 和 03。若 03 生成的标签顺序和仓库不同，请先核对数据版本与类别，再使用匹配的权重。不要把不同版本的类别编号混用。

## 评估新一轮模型

08 的 records 保存了课程原实验的汇总数值，重跑前面笔记本不会自动替换这些常量。如果要制作新一轮的对照图，请先用本次实验记录更新 records。要按实际预测结果复算准确率和宏平均 F1，直接执行

```bash
python scripts/evaluate.py
```

脚本读取 04～07 的预测文件，缺少某组时跳过并打印文件名。也可用 `--results /path/to/results` 指定另一套结果。计算采用全部 38 类的等权 F1 平均。单图推理时间不包含网页上传与网络问答耗时。

## 可选的 DeepSeek Flash 同图对比

该实验独立于网站。需要 06 的测试预测 CSV、完整的测试图片和本地部署权重。默认使用固定种子 42，按类别编号依次从每类抽 3 张、合并并打乱。要抽到完全相同的图片，还需保持输入 CSV 行顺序一致。

先做本地检查，下面这条命令不会请求外部服务。

```bash
python scripts/compare_flash.py
```

若已确认图片可以发送给外部服务且接受接口费用，按[网关说明](SYSTEM.md)设置本地配置，并确认网关的 deepseek-flash 支持图片输入。以下命令会发起最多 114 次图片请求。它使用固定实验模型名，独立于日常问答模型设置。

```bash
python scripts/compare_flash.py --send
```

每次只发送一张原图和相同的 38 类候选提示词，不发送图片文件名、标准答案或本地预测。要求返回一个编号，作物与状态均正确才算命中。温度设为 0，关闭思考，最大输出为 40 个 token。脚本在 results/flash 下新建逐图记录，文件名包含种子和每类样本数。遇到接口错误或无效回复时停止，已有文件不会自动覆盖。再次运行前请将不完整文件另存，避免把部分返回当作完整结果。

历史抽样结果为 MobileNetV3-Large 113/114、Flash 44/114。该结果不能外推至其他图片、模型版本、网关或提示词。完整测试集上的 99.44% 与抽样集的 99.12% 使用不同分母。
