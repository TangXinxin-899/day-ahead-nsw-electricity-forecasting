# 组内 GitHub 协作

本仓库保持私有，仅邀请本组四位同学。已向 A（@lenovocarry）、B（@gfreya0420-del）、C（@MairthSwift）、E（@520zhoubinbin）发送 Write 权限邀请；成员接受邀请后才能访问，发送邀请不代表已经接受。不要公开仓库、转发给其他组或上传令牌。

## 每人一次性准备

接受 GitHub 邀请后：
```bash
git clone https://github.com/TangXinxin-899/day-ahead-nsw-electricity-forecasting.git
cd day-ahead-nsw-electricity-forecasting
```
按 README 获取 Moodle 数据、建立 Python 3.11 环境。已拟合 models.pkl 和结果随仓库提供，不需要每人重跑完整实验。

## 每次修改

```bash
git switch main
git pull --ff-only
git switch -c member-a/daytype-review
# 修改自己负责的文件
git diff
git add docs/自己的文件.md
git commit -m "docs: review day-type evidence"
git push -u origin member-a/daytype-review
```

在 GitHub 开 Pull request 到 main，写明验证并请另一位组员 review。分支建议：D`member-d/integration` 或 `member-d/drift-adaptation`；A `member-a/data-daytypes`；B `member-b/regression`；C `member-c/classification`；E `member-e/report-integration`。

## 修改边界

- 正式源码只改根目录 my_package/analysis，不要只改 docs/中文学习包 的教学副本。
- harness/、check_submission.py、requirements.txt 作为课程基准保留；如发现问题先记录，勿为通过检查自行放宽规则。
- 不随意改 0.5 阈值、特征列顺序、时间划分、重训预算、种子。
- `analysis/experiment.py` 是多人共享大文件，先沟通修改区段；优先小 PR，避免整文件格式化。
- 不用 git add . 盲加全部产物；不要提交 CSV、环境、缓存、重复 zip、密钥。已有结果可读，重新生成时记录为什么变化。
- 修改模型/配置后必须同步验证和产物，D 在 B 辅助下统一最终打包与运行检查；没有新模型时不要仅改 manifest 声称已训练。
- 正文由小组自己写，AI 学习文档不是待复制的报告。引用自己核查，记录真实贡献。

## AI 工具使用

- 本仓库只允许使用 Claude（含 Claude Code）和 Codex，且仅限上述受邀成员用自己的账号使用。不要用其他 AI 工具处理本仓库代码或数据，也不要把仓库内容发给其他 AI 服务或非成员。
- 云端访问：仓库所有者在 GitHub 上安装 Claude 和 ChatGPT Codex Connector 两个应用，且只授权本仓库。成员用自己的 Claude / ChatGPT 账号连接 GitHub 后即可选择本仓库；不要为本仓库安装或授权其他 AI 应用，不要共享账号或令牌。
- AI 生成或修改的代码同样遵守上面的修改边界和 PR 最少核查；报告正文规则不变，并遵守课程 AI 规则。
- GitHub 无法限制成员在本机使用哪些工具，本节是组内约定，由 PR review 执行。

## PR 最少核查

文档：数值/时期/单位与证据一致；本人自写报告段。代码：相关 Python 语法检查、影响到模型时按正式环境跑 audit/checker，保存日志；没有跑的检查明确写“未运行”。不要将样本内 checker 成绩作为新泛化结果。

## 打包

模型包由 D 负责、B 辅助，在完整项目根目录执行 `python analysis/package.py` 生成，再对实际 zip 跑 checker。完整源码 zip 可用 `git archive --format=zip -o code.zip HEAD`（包含仓库内源码、已有结果与说明，不含未跟踪 CSV）。两者都不放报告 PDF；报告单独导出上传。提交前用 `git status --short` 确认无遗漏，并记录提交 SHA。

本仓库没有自动强制分支保护，review 作为组内协作约定执行；不能把它当 GitHub 已配置的保护规则。

## 分工与协作

D 负责技术整合、漂移检测、模型适应与最终提交；A 负责数据与日类型，B 负责回归，C 负责分类；E 负责报告汇总、结构衔接、术语/格式/引用统一、重复与来源检查。A/B/C/D 自行撰写并修订技术章节，E 组织整合。
