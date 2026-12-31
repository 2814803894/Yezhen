# 模型综合评估摘要

## 实验设置
- 分类类别数：38
- 测试集图片数量：10,709
- 对比模型：Baseline CNN、ResNet18、MobileNetV3-Large、MobileNetV3-Large + Weighted CE

## 结果概述
- Macro-F1 最高的模型：MobileNetV3-Large（99.2410%）。
- Accuracy 并列最高的模型：ResNet18 和 MobileNetV3-Large（99.4397%）。
- 参数量最少的模型：Baseline CNN（426,694 个参数）。

## 类别不平衡优化分析
加权交叉熵模型的测试集 Accuracy 为 99.4304%，Macro-F1 为 99.2305%；
原始 MobileNetV3 的测试集 Accuracy 为 99.4397%，Macro-F1 为 99.2410%。
从当前总体指标看，加权交叉熵没有带来总体测试性能提升。是否改善少数类别，需要进一步依据逐类别 Precision、Recall 和 F1 判断。

## 注意事项
推理延迟仅对已有实测记录的模型展示。加权 CE 模型未单独提供延迟实测值，因此不进行推测。
