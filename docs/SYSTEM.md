# 系统运行与 API

## 资源路径

路径均相对于仓库根目录。

| 文件或目录 | 用途 |
| --- | --- |
| `models/mobilenetv3_best.pth` | 启动时加载的可信本地权重。需要含 model_state_dict、class_names 和 class_to_idx 的配套检查点 |
| `splits/class_to_idx.json` | 38 类编号。须与权重及知识条目一致，不要单独更改顺序 |
| `data/raw/color/<类别标签>/` | 每类至少 3 张 JPEG。文件夹名称按类别映射原样保留 |
| `data/raw/color/Apple___Apple_scab/0261a6e4-21f8-481a-8827-b674e6955644___FREC_Scab 3055.JPG` | 试用样图及苹果黑星病第 1 张图 |
| `results/gradcam/` | 可选。上述样图对应的文件名格式为原文件主名加 `_gradcam_*.png` |
| `webapp/knowledge.tsv` | 26 类病虫害资料。12 类健康条目由 knowledge.py 生成 |

## 模块关系

浏览器通过 FastAPI 请求本地分类器。模型统一处理为 224 × 224 的 RGB 图像，输出 38 个得分，接口返回前三名。最高得分低于 0.65 或前两名差值低于 0.15 时建议补拍。阈值为启发式设置，得分未做概率校准。

识别问答用识别编号定位当前类别，图鉴问答直接按类别编号查询。服务在内存保留最近 256 条识别记录，重启后失效。使用单个服务进程即可，多进程时需自行实现共享存储。

## 接口速查

启动后打开 [Swagger](http://127.0.0.1:8765/docs) 或 [OpenAPI JSON](http://127.0.0.1:8765/openapi.json)。

| 请求 | 输入与响应 |
| --- | --- |
| POST /api/v1/predict | multipart 字段 image，支持 JPEG、PNG、WebP，最大 10 MB、2400 万像素。返回 diagnosis_id、status、top_predictions、inference_ms 等 |
| GET /api/v1/knowledge | 返回全部图鉴条目及每类的快捷提问 |
| GET /api/v1/knowledge/{class_id} | 查询类别 0～37 的知识条目 |
| GET /api/v1/gallery/{class_id}/{index} | 获取第 0、1、2 张样本中的一张 |
| POST /api/v1/ask | JSON 包含 diagnosis_id 和 question，绑定本次识别 |
| POST /api/v1/study/{class_id} | JSON 仅需 question，不要求上传照片 |
| GET /sample.jpg | 苹果黑星病演示图 |
| GET /apple-gradcam.png | 已生成的苹果样图关注区域图，缺图返回 404 |

下面的 Python 示例依次识别样图、追问和查阅图鉴。请先启动服务。

```python
import httpx

with httpx.Client(base_url="http://127.0.0.1:8765", timeout=30) as api:
    photo = api.get("/sample.jpg").raise_for_status().content
    result = api.post("/api/v1/predict", files={"image": ("leaf.jpg", photo, "image/jpeg")}).raise_for_status().json()
    print(result["top_predictions"])
    reply = api.post("/api/v1/ask", json={
        "diagnosis_id": result["diagnosis_id"], "question": "为什么会这样？"
    }).raise_for_status().json()
    print(reply["mode"], reply["answer"])
    print(api.get("/api/v1/knowledge/31").raise_for_status().json()["name"])
```

问题限 1～300 字。过期记录返回 404，图片过大返回 413，不支持的格式返回 415。识别状态包括 candidate、healthy、uncertain。

## 配置问答网关

复制示例配置后只修改 `ai.local.json`，保留外层 env 结构。

| 字段 | 含义 |
| --- | --- |
| ANTHROPIC_BASE_URL | 网关的 HTTPS 根地址或以 /v1 结尾的地址，后端补齐 Messages 路径 |
| ANTHROPIC_AUTH_TOKEN | 私人令牌，后端使用 Bearer 认证 |
| ANTHROPIC_MODEL | 网关允许调用的文字问答模型名 |

问答接口会重新读取配置。外部模型只接收问题、类别和匹配的知识内容。网关不可用、未配置密钥或回复未通过检查时，后端返回本地答案。mode 为 ai 或 local_knowledge，ai_status 可用于排查配置、鉴权及网关异常。

独立的 Flash 对比脚本不属于网站。显式开启该实验时，脚本会把样本图片发送到指定网关。

## 虚拟农场

普通养护从健康值 100 开始，挑战从健康值 70、模拟受损度 55 开始。浏览器按日更新土壤水分、环境压力、生长、健康与损伤。手动调节与一键挽救使用相同规则。选择番茄挑战后，使用高温干旱预设模拟一天，再切换理想环境模拟七天，健康值应由 70 变为 55 再变为 97。三种作物共用教学规则。图鉴进度与农场状态保存在浏览器 localStorage 中。

## 排错

- 启动时报缺少文件，请从仓库根目录执行 `python scripts/prepare_demo.py`，按提示补齐权重、样图或图库。
- 图片存在但标签校验失败，请使用同一轮实验生成的类别映射与权重。不要绕过校验。
- 样图或图鉴缺图，请核对目录层级与大小写。仅运行训练笔记本不会自动生成 Grad-CAM 图片。
- 页面无响应，请检查端口占用。可把启动命令的端口改为 8766，并同步修改浏览器地址。
- 后端测试失败时先确认运行环境已安装 requirements-web.txt。只检查模拟网关可用 `python -m unittest discover -s webapp/tests -p test_gateway.py`。
