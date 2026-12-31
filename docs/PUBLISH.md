# 将完整项目发布到 GitHub

本目录已包含四份最佳权重、数据集、划分清单、评估结果、独立 Flash 对比数据、文档和完整源码。只上传 Yezhen 目录内的内容，不要在上一级课程目录里执行 git add。文件数量超过五万，建议使用 Git 命令行或 GitHub Desktop，避免网页拖放。

## 发布前检查

1. 阅读 [数据署名与许可](../data/README.md)。公开仓库前由团队确认代码和权重的分发授权。未替团队选择代码许可证。
2. 保持 ai.example.json 的令牌为空。个人地址和令牌只填在 ai.local.json 中。不要使用 git add -f，避免绕过忽略规则。
3. 首次提交建议在重新训练或运行笔记本之前完成。新生成的 CSV、日志和笔记本输出可能包含个人路径。重新发布前需要检查变动。
4. 训练中间检查点、下载缓存及完整压缩包不属于交付内容。四份最佳权重足够部署与评估，无需再上传训练断点。

## 新建远程仓库

在 GitHub 创建空仓库，先不要自动生成 README 或许可文件。在本项目根目录执行

```bash
git init -b main
git add .
git check-ignore ai.local.json
git ls-files --error-unmatch models/mobilenetv3_best.pth
git diff --cached --shortstat
git status --short --untracked-files=no -- ai.local.json .env ai.example.json models
```

确认 ai.local.json 被忽略、模型可见且无真实密钥后，将下面的 YOUR_ACCOUNT 和 YOUR_REPO 替换为自己的账号和仓库名称。

```bash
git commit -m "Release Yezhen with PlantVillage data, trained models and experiments"
git remote add origin https://github.com/YOUR_ACCOUNT/YOUR_REPO.git
git push -u origin main
```

已有 Git 历史时先拉取再合并，避免强制推送覆盖队友提交。上传后可用新目录克隆，并按 [README](../README.md) 验证。当前单个文件低于 GitHub 的普通 Git 文件大小上限。后续频繁更新二进制文件会增加历史体积，可考虑单独管理模型版本。参见 [GitHub 仓库限制](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits)。
