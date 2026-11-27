---
name: dependency-upgrade-review
description: Use when building a white-box dependency upgrade review workspace, mapping source usages to downstream behavior, recording investigations or archived evidence, or deciding the merge scope of a framework or SDK upgrade.
---

# 依赖升级的白盒审查

先告诉读者这次操作读哪些输入、按什么规则生成哪些文件、还有哪些结论需要判断。随技能提供的 [Python 生成器](scripts/review_workspace.py) 只用标准库和 Git。它的三个动作是 `init`、`add`、`archive`。从仓库根目录运行下面的示例。默认显示文件清单和 README 正文，加 `--write` 才落盘。每次写入一个新目录，重复编号或归档名会报出已有位置。

## 1. 先让读者看见审查工作区

| 目录 | 输入与生成规则 | 人需要判断什么 |
| --- | --- | --- |
| `usage/` | `init` 将调用方 Git 引用解析为完整 SHA，在该提交的文本文件里逐行匹配指定字串，生成带原行的 `candidates.md`。核实后用 `add usage` 从同一提交提取指定行，生成一张输入、产出和消费端对照表。 | 哪些位置共同构成一次交接？查别名、反向回调、动态配置和产物读取。排除纯文档提及，写明理由。候选数和实际用法数分别记录。 |
| `investigations/` | `add investigation` 链接一项或多项已有用法，生成调查页。 | 是否有独立的问题、根因和验收条件？在这里放修前复现、当前判断和下一条断言。 |
| `prs/` | `add pr` 链接已存在的调查，生成本地评审草稿。 | 哪些修改可以独立合入？需要修复时将一个行为与回归测试放进一笔 commit，登记真实 SHA。上游提交和合并后再补对应链接。 |
| `tools/` | `init` 写入 `review.json`，保留调用方 SHA、依赖旧版、目标版和匹配词。 | 这些输入能否复现这次盘点？依赖版本来自操作者，运行探测时另核实实际加载的版本。跨用法的复现脚本放在这里。 |
| `archive/` | `archive` 复制指定文件，写入来源、归档原因和 SHA-256。 | 为什么现在需要冻结这份材料？已被取代的盘点等历史原件放这里，活跃的测试和运行输出跟随调查。 |

## 2. 走一遍生成过程

以下用已知的 Dressage 提交演示。各命令先预览，要继续下一步时，在同一命令末尾加入 `--write`。示例编号属于新工作区。

```bash
tool=.agents/skills/dependency-upgrade-review/scripts/review_workspace.py
repo=/home/hongshi/projects/Dressage
review=/tmp/dressage-upgrade-practice

# ① 创建五类目录，扫描固定提交。可重复传 --match 来补充匹配词。
python3 "$tool" init --root "$review" --repo "$repo" --rev 3e3142f \
  --old 0.18.0 --new 0.26.0 --match harbor

# ② 已沿工厂调用确认这个后端方法属于预检交接。提取原行，比较表先标待核实。
python3 "$tool" add usage --root "$review" --id U01 --title '工厂调用环境预检' \
  --repo "$repo" --site dressage/integrations/harbor/environment.py:302

# ③ 用法解释谁调用谁，调查解决可验证的问题，PR 说明交付边界。
python3 "$tool" add investigation --root "$review" --id 01 --related U01 \
  --title '工厂传入选项后能否执行后端预检'
python3 "$tool" add pr --root "$review" --id PR-001 --related 01 \
  --title '适配 Harbor 0.26 环境预检'

# ④ 后续有新盘点取代首次清单时，再归档旧文件。原文件仍在原处。
python3 "$tool" archive --root "$review" --source "$review/usage/candidates.md" \
  --label first-scan --origin 'Dressage 3e3142f，匹配 harbor' --reason '保留首次盘点供复核'
```

新工作区的路径稳定，例如 `usage/U01/README.md`、`investigations/01/README.md`、`prs/PR-001/README.md`。同一用法有多处源码时重复传 `--site`，多项用法或调查共同支持一份记录时重复传 `--related`。从 PR 页可逐级点回调查和源码。反向查 U01 被哪些调查引用时，运行 `rg -l -F 'usage/U01/README.md' "$review/investigations"`。输出后让读者直接看其中一项源码与下游预期，再继续调查。

## 3. 把生成的页面写成可评审的证据

- **修改前给出上下文。** 固定任务输入、配置和版本，定位调用方、被调接口和首个实际消费结果的组件。把“谁在什么条件下应当读到什么”写成断言，区分要保留的行为、有意修正的旧缺陷和未知。
- **每笔修复验证受影响的分支。** 对照旧依赖原调用方、新依赖原调用方、新依赖修后调用方。固定同一场景，记录实际命令、结果和证据范围。修日志直挂时也测另绑目录，在宿主比对原文件字节并观察复制错误。缺少运行证据就保留待验。
- **合并前从承诺的任务入口验收。** 例如重试后训练样本和结果清单应指向同一次最终尝试。选能证明这个关系的任务，检查最终候选提交及目标分支声明的版本。保留故障输入和原本正常的相邻路径。

**接续既有项目。** 新工作区可使用上面的生成器。已有专用索引或校验格式时，沿用其编号、目录和工具。Dressage 已有逐处扫描、三版用法表及原套件对照，从 [复现入口](../../../00-repo-reading/repositories/dressage/implementation/harbor-026-upgrade/tools/reproduce.md#provenance) 接续。新生成器的 `archive` 也可单独用于已有 `archive/` 的工作区。

判断依据见 [Google 代码评审指南](https://google.github.io/eng-practices/review/reviewer/looking-for.html)、[Google AIP-180 的语义兼容原则](https://google.aip.dev/180#semantic-changes)和 [Dressage 的下游验收样例](../../../00-repo-reading/repositories/dressage/implementation/harbor-026-upgrade/tools/upgrade-sop.md#downstream)。目录分工和三组对照是本项目提炼的方法。

