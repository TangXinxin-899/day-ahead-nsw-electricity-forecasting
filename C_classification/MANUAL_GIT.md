# Windows PowerShell 人工提交

`ML9417` 是课程文件目录。当前检查未找到可用的团队 checkout。先在文件管理器定位已有 checkout；如果确实没有，你可以自行用已认证的 Git 客户端克隆私有仓库，再用实际位置替换下列输入。请先确认仓库权限仅限本组。

## 1. 查看分支、工作区和差异

```powershell
$checkout = Read-Host '团队 Git checkout 的完整目录'
$prepared = Read-Host '审核包 ready_to_upload 的完整目录'
Set-Location -LiteralPath $checkout
git rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0) { throw '请输入实际 Git checkout' }
git remote -v
git branch --show-current
git status --short --untracked-files=all
git ls-files --others --exclude-standard
git fetch origin main
if ($LASTEXITCODE -ne 0) { throw '请先解决 GitHub 登录或网络问题' }
git log -1 --oneline origin/main
git diff --stat origin/main...HEAD
git diff --stat origin/main
Get-Content -LiteralPath (Join-Path $prepared 'upload_paths.txt')
```

确认 origin 为 TangXinxin-899/comp9417-group-project，工作区干净。检查 main 是否已有 C_classification 或团队近期改了公共特征。

## 2. 创建分支并复制待审核文件

```powershell
if (@(git status --porcelain).Count -ne 0) { throw '请先处理现有修改' }
if (Test-Path -LiteralPath 'C_classification') { throw '目标目录已存在，请人工比较' }
if (@(git ls-tree --name-only origin/main -- C_classification).Count -ne 0) { throw '主分支已存在分类目录，请人工比较' }
git switch -c feature/classification-c-final origin/main
if ($LASTEXITCODE -ne 0) { throw '分支创建失败，先核对同名分支' }
Copy-Item -LiteralPath (Join-Path $prepared 'C_classification') -Destination . -Recurse
$paths = @(Get-Content -LiteralPath (Join-Path $prepared 'upload_paths.txt'))
$unexpected = @(git ls-files --others --exclude-standard -- C_classification | Where-Object { $_ -notin $paths })
if ($unexpected.Count -ne 0) { throw "存在清单外文件：$unexpected" }
git status --short --untracked-files=all
```

## 3. 只暂存已核准路径，再审核

```powershell
git add -- $paths
if ($LASTEXITCODE -ne 0) { throw '暂存失败，请核对路径和忽略规则' }
$staged = @(git diff --cached --name-only)
if (Compare-Object ($paths | Sort-Object) ($staged | Sort-Object)) { throw '暂存内容与审核清单不同' }
git diff --cached --stat
git diff --cached
git diff --cached --check
git status
```

核对数据、凭据、主机路径、他人成果、版本及图表。暂存文件应全部在 C_classification 下。

## 4. 人工提交与推送

```powershell
git commit -m "Add reproducible price classification experiments and evidence"
if ($LASTEXITCODE -ne 0) { throw '提交失败，先检查 Git 状态' }
git push -u origin feature/classification-c-final
```

推送后打开 [GitHub Pull requests](https://github.com/TangXinxin-899/comp9417-group-project/pulls)。手动选择 base=main 和 compare=feature/classification-c-final。核对 Files changed 与清单，使用下面的文字创建 PR。

## PR 标题

Add price classification experiments and reproducibility evidence

## PR 说明

Adds C's price-direction experiments, including the two official baselines, Logistic Regression, HistGradientBoosting and a LightGBM candidate. The optimized LightGBM reaches 81.69% balanced accuracy in 2014. The original Hist model leads the frozen historical comparison. The classification-error-triggered LightGBM gains 0.18 and 0.24 percentage points over the rerun team Hist strategy in the development and later periods. Paired weekly sensitivity ranges include zero, so the team Hist strategy remains the recommended default.

The locked historical and adaptation predictions match the archived outputs. Seven tests pass. The rebuilt candidate produces the same 672 classification labels on Windows and a restricted Linux container. For reproduction, run `python C_classification/run.py all --classification-trigger --output C_classification/output/recheck` with the official CSV and Python 3.11 dependencies. For the delivery checks, see the README and HANDOFF_D.

HANDOFF_D provides the optional integration contract and rebuild steps. EVIDENCE_FOR_E links the metrics, plots and statistical limitations. D still checks the final combined ZIP.
