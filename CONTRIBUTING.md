# 组内 GitHub 协作

本仓库保持私有，仅邀请本组四位同学。已向 B（@lenovocarry）、C（@gfreya0420-del）、D（@MairthSwift）、E（@520zhoubinbin）发送 Write 权限邀请；成员接受邀请后才能访问，发送邀请不代表已经接受。不要公开仓库、转发给其他组或上传令牌。

## 每人一次性准备

接受 GitHub 邀请后：
```bash
git clone https://github.com/TangXinxin-899/comp9417-group-project.git
cd comp9417-group-project
```
按 README 获取 Moodle 数据、建立 Python 3.11 环境。已拟合 models.pkl 和结果随仓库提供，不需要每人重跑完整实验。

## 每次修改

```bash
git switch main
git pull --ff-only
git switch -c member-b/daytype-review
# 修改自己负责的文件
git diff
git add docs/自己的文件.md
git commit -m "docs: review day-type evidence"
git push -u origin member-b/daytype-review
```

在 GitHub 开 Pull request 到 main，写明验证并请另一位组员 review。分支建议：A（你）`member-a/integration` 或 `member-a/drift-adaptation`；B `member-b/data-daytypes`；C `member-c/regression`；D `member-d/classification`；新 E `member-e/report-integration`。

## 修改边界

- 正式源码只改根目录 my_package/analysis，不要只改 docs/中文学习包 的教学副本。
- harness/、check_submission.py、requirements.txt 作为课程基准保留；如发现问题先记录，勿为通过检查自行放宽规则。
- 不随意改 0.5 阈值、特征列顺序、时间划分、重训预算、种子。
- `analysis/experiment.py` 是多人共享大文件，先沟通修改区段；优先小 PR，避免整文件格式化。
- 不用 git add . 盲加全部产物；不要提交 CSV、环境、缓存、重复 zip、密钥。已有结果可读，重新生成时记录为什么变化。
- 修改模型/配置后必须同步验证和产物，A 统一最终打包；没有新模型时不要仅改 manifest 声称已训练。
- 正文由小组自己写，AI 学习文档不是待复制的报告。引用自己核查，记录真实贡献。

## PR 最少核查

文档：数值/时期/单位与证据一致；本人自写报告段。代码：相关 Python 语法检查、影响到模型时按正式环境跑 audit/checker，保存日志；没有跑的检查明确写“未运行”。不要将样本内 checker 成绩作为新泛化结果。

## 打包

模型包由 A 在完整项目根目录执行 `python analysis/package.py` 生成，再对实际 zip 跑 checker。完整源码 zip 可用 `git archive --format=zip -o code.zip HEAD`（包含仓库内源码、已有结果与说明，不含未跟踪 CSV）。两者都不放报告 PDF；报告单独导出上传。提交前用 `git status --short` 确认无遗漏，并记录提交 SHA。

本仓库没有自动强制分支保护，review 作为组内协作约定执行；不能把它当 GitHub 已配置的保护规则。

## 最新角色说明

五人仍为 A（你）、B、C、D、E。你同时承担原 A 的技术整合/提交与原 E 的漂移适应；新的 E 负责报告汇总、结构衔接、术语/格式/引用统一、重复与来源问题检查。A/B/C/D 自己写并修订技术章节，E 组织整合，不另设 F。报告应符合真实原创与正确引用要求，不以规避 AI/查重检测为目标。
