# 叶诊 · Yezhen

叶诊是一个植物叶片识别与互动教学项目。它用 PyTorch 训练的 MobileNetV3-Large 在本地识别叶片，用 FastAPI 提供识别、图鉴和中文问答服务，并在浏览器中模拟养护过程。

**下载后无需重新训练或另下数据集。** 仓库附带 54,305 张彩色叶片原图、四份最佳模型、数据划分和实验结果。安装依赖后即可本地识别、浏览图鉴、使用知识库问答和体验虚拟农场。仅外部生成式问答需要自行配置网关与密钥。

![叶诊系统架构](docs/images/architecture.png)

## 可以做什么

- **叶片识别**　上传单张照片，查看前三个候选类别和观察建议。模型对 14 种作物的 38 个类别进行联合分类。
- **病害图鉴**　每类展示 3 张原图，支持双图同步放大、类别查找和浏览进度。苹果黑星病样图可关联预生成的 Grad-CAM。
- **知识问答**　围绕当前识别记录或图鉴条目提问。每个类别配有三个情境问题。未配置外部服务时使用本地知识库。
- **虚拟农场**　选择番茄、苹果或葡萄，调整温度、湿度、光照、浇水和通风，按天观察健康值、叶片状态和恢复趋势。

## 快速开始

**Windows 快速启动**　安装 Python 3.10 或 3.11 并加入 PATH 后双击 run_windows.cmd。脚本会创建项目虚拟环境、安装依赖并启动本地服务。首次安装需联网。终端显示启动完成后访问 http://127.0.0.1:8765/ 。

**手动启动**　以下命令均在仓库根目录执行。建议使用 Python 3.10 或 3.11，前端无需打包。准备好配套资源后，网页可以在本地运行。

### 1. 安装依赖

```bash
python -m venv .venv
```

Windows PowerShell 使用 `.\.venv\Scripts\Activate.ps1`，macOS 或 Linux 使用 `source .venv/bin/activate`。随后执行

```bash
python -m pip install -r requirements-web.txt
```

若需使用 NVIDIA GPU，请先按本机环境安装相互匹配的 [PyTorch 和 TorchVision](https://pytorch.org/get-started/locally/)。未检测到 CUDA 时识别服务使用 CPU。

### 2. 检查资源并启动

```bash
python scripts/prepare_demo.py
python -m uvicorn webapp.app:app --host 127.0.0.1 --port 8765
```

打开 [叶片识别](http://127.0.0.1:8765/)、[病害图鉴](http://127.0.0.1:8765/#library) 或 [虚拟农场](http://127.0.0.1:8765/#farm)。按 Ctrl+C 停止。Windows 也可在已激活环境中执行 `.\start_webapp.ps1 -Port 8765`。

### 3. 可选的外部问答

复制 `ai.example.json` 为仓库根目录的 `ai.local.json`。填写支持 Messages 协议的 HTTPS 网关地址、令牌和模型名。示例地址是无效占位符。**请勿把密钥写入示例配置、前端或笔记本。** 具体字段见[系统与 API](docs/SYSTEM.md)。

Windows 可在 PowerShell 中执行以下命令生成自己的配置文件，已有文件不会被覆盖。

```powershell
if (-not (Test-Path ai.local.json)) { Copy-Item ai.example.json ai.local.json }
```

填写自己的 ANTHROPIC_BASE_URL、ANTHROPIC_AUTH_TOKEN、ANTHROPIC_MODEL，保存后再次提问即可。公共仓库不包含可用的网关或访问凭据。

## 界面预览

| 本地识别 | 虚拟农场 |
| --- | --- |
| ![苹果叶片识别](docs/images/web-new.png) | ![番茄养护模拟](docs/images/farm-new.png) |

## 项目结构

| 路径 | 用途 |
| --- | --- |
| [data/](data/) | PlantVillage 彩色原图、清理中间清单及数据许可 |
| [models/](models/) | 基础 CNN、ResNet18、MobileNetV3-Large 及其加权版本的最佳权重 |
| [results/](results/) | 训练曲线、逐图预测、分类报告、Grad-CAM 和 [Flash 对比](results/flash/) |
| [webapp/](webapp/) | FastAPI、模型加载、图片校验、图鉴、问答和外部网关 |
| [webapp/static/](webapp/static/) | HTML、CSS 与 JavaScript，含 SVG 农场动画 |
| [webapp/tests/](webapp/tests/) | 后端、网关和农场规则测试 |
| [notebooks/](notebooks/) | 数据准备、训练、评估、Grad-CAM 和预测演示 |
| [scripts/](scripts/) | 资源导入、指标复算、独立 Flash 识图对比 |
| [splits/class_to_idx.json](splits/class_to_idx.json) | 训练与识别共用的 38 类映射 |
| [docs/](docs/) | 系统接口、实验复现和仓库发布说明 |

## 已完成的实验

可以直接执行 `python scripts/evaluate.py` 从随附的预测记录复算下表的分类指标。清理后 54,290 张 PlantVillage 彩色图像分为 38,118 张训练图、5,463 张验证图和 10,709 张测试图。

| 模型 | 参数量 | 训练耗时（分钟） | 正确数 | 准确率 | 宏平均 F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 基础 CNN | 426,694 | 115.29 | 10,558 | 98.5900% | 98.0245% |
| ResNet18 | 11,196,006 | 126.87 | 10,649 | 99.4397% | 99.2315% |
| MobileNetV3-Large | 4,250,710 | 83.50 | 10,649 | 99.4397% | 99.2410% |
| MobileNetV3-Large 加权微调 | 4,250,710 | 追加 21.25 | 10,648 | 99.4304% | 99.2305% |

系统使用普通微调的 MobileNetV3-Large。另一次独立抽样比较中，每类随机抽取 3 张，共 114 张。本地模型识别正确 113 张，网关的 `deepseek-flash` 识别正确 44 张。该比较只反映当次样本、提示词和接口配置，详情见[实验指南](docs/EXPERIMENTS.md)。

## 复现实验

详见[训练与复现指南](docs/EXPERIMENTS.md)。所有图片与训练划分已随附，可从 04～07 号笔记本选择实验。请在副本中重新训练，以免覆盖发布的权重和结果。

## 测试

```bash
python -m unittest discover -s webapp/tests -v
node --test webapp/tests/farm.test.js
```

完整后端测试直接使用随附资源，测试会使用临时配置和模拟网关，无需真实密钥。只测试农场可单独执行第二条命令，需要 Node.js 18 或更高版本。Node.js 不参与网页服务的日常运行。

## 使用范围与资料

识别结果受固定类别及叶片拍摄条件限制，未对独立田间环境作全面验证。农场分值仅供教学。部署默认面向本机，公网部署前应增加认证、请求频率和上传大小限制。

- 详见[图片署名与 CC BY-SA 3.0 许可](data/README.md)。数据来源为 [PlantVillage](https://huggingface.co/datasets/mohanty/PlantVillage)。每条病害资料的参考链接见 [knowledge.tsv](webapp/knowledge.tsv)。
- 网络参考 [ResNet](https://arxiv.org/abs/1512.03385)、[MobileNetV3](https://arxiv.org/abs/1905.02244)，可视化参考 [Grad-CAM](https://arxiv.org/abs/1610.02391)。
- 第三方数据、预训练权重和服务分别遵循各自使用条款。仓库尚未指定代码许可证。发布前请阅读[上传检查](docs/PUBLISH.md)。
