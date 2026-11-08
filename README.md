# COMP9417 26T3 — Group Project

## 成员与 GitHub 账号

| 角色 | GitHub |
|---|---|
| A（你） | [@TangXinxin-899](https://github.com/TangXinxin-899) |
| B | [@lenovocarry](https://github.com/lenovocarry) |
| C | [@gfreya0420-del](https://github.com/gfreya0420-del) |
| D | [@MairthSwift](https://github.com/MairthSwift) |
| E | [@520zhoubinbin](https://github.com/520zhoubinbin) |

GitHub 账号仅用于协作识别，真实姓名与 zID 仍由成员自行填写。


五人组私有协作仓库：NSW 电力需求与电价方向预测、分布漂移与模型适应。

源码、拟合模型和历史结果已完成运行。本仓库保存该已有版本，以及后续分工、核查与协作资料。请先阅读 [五人完整分工](docs/五人完整分工.md)、[协作指南](CONTRIBUTING.md) 和 [任务清单](docs/任务清单.md)。

## 当前人员安排

你是 A，同时承担原 A 的技术整合/最终提交和原 E 的漂移检测/模型适应；B/C/D 分别负责数据日类型、回归、分类。新的 E 是另一位组员，负责报告章节与结构整合、统一表达/格式/引用、重复与来源检查，协调成员自主修订。不另设 F，共五人。全文细节见分工文档。

## 从哪里开始

- `my_package/`：正式模型实现、训练脚本、配置、已拟合模型。
- `analysis/`：选模、历史模拟、补充实验、图表、审计、打包。
- `results/`：已有实测表、图、训练和 checker 日志。它们来自此前运行，并非本次上传时重新训练。
- `harness/`、`check_submission.py`：课程原始评分调用与指标定义，保留不改。
- `specs/project_spec.pdf`：提供的正式题目快照；提交前自行查 Moodle 最新公告。
- `docs/中文学习包/`：题目翻译、破题、结果解读与中文注释学习副本。正式修改请改根目录源码，不要只改学习副本。
- `README_KIT.md`：课程 kit 原始 README；`README_SOLUTION.md`：现有实现复现与限制。
- `REPORT_WORKSHEET.md`：小组自行写报告的问题/证据清单，不是报告正文。

## 获取唯一允许的数据

从课程 Moodle 获取原始 `nem_weather_halfhourly_2010_2026.csv`，放到 `data/`。Git 不包含这一大文件，也不从其他来源补充数据。预期 SHA256：

```
c13711002906140eaf7cc67c1ce17a49facd359cf3d1a84722aaa3ccd647752c
```

用 `python tools/verify_data.py` 检查字节校验和。不要上传修改过的 CSV。

## 安装与快速检查

Python 3.11，严格按课程依赖版本（最终 pickle 需匹配版本）：

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/verify_data.py
python analysis/audit.py
python check_submission.py my_package
```

Windows 激活命令见 README_KIT.md。原实验环境、完整重现步骤及差异见 README_SOLUTION.md。上述命令是组员操作步骤，本次建库未重跑训练/官方检查。

## 修改后提交验证

只改文档/注释无需重训。改模型、特征或训练配置，应先说明假设与验证时期，复现实验后记录结果，再由 A 统一重建：

```bash
python analysis/package.py
python analysis/audit.py
python check_submission.py submission.zip
```

注意 package.py 会根据 `results/selection.json` 覆盖 training_config.json，并训练/打包；不要把未匹配的配置、模型和结果一起合并。压缩包是生成物，不跟踪进 Git。

## 课程边界

仓库保持私有，仅供本组使用。所有报告正文由小组成员自行撰写；允许 AI 辅助代码，但每人须理解全部组件。不要把 PDF 报告放进代码或模型 zip。数据使用与致谢见 data/README.md：AEMO、Open-Meteo（CC BY 4.0）。

按所提供规格：报告/代码/模型截止 2026-11-22 18:00，互评 11-23 18:00，实时周 12-07 至 12-13；时区和后续更新以课程公告为准。
