---
name: spatio-temporal-analysis
description: 当用户提到“时空分析”“深度研究”“研究一下这个产品/公司/技术”“调研一下”“竞品分析”“帮我摸清楚”“帮我搞懂”“帮我做个 deep research”，或丢来一个产品、公司、概念、技术、人物名称要求系统性研究其来龙去脉与竞争位置时使用；产出含时间维度叙事、空间维度对比与时空融合洞察的 Markdown/HTML 研究报告与项目目录。不要用于简单名词解释（只问“XX 是什么”且无研究意图）、代码调试与工程排错、数据分析报表、公众号写作和纯标题摘要生成
---

# spatio-temporal-analysis

## 是什么

本技能把产品、公司、概念、技术或人物作为研究对象，沿时间与空间两个维度完成系统性研究并交付排版报告。方法论源自数字生命卡兹克提出的时空分析法，融合历时—共时分析、纵向—横截面研究设计与案例研究法

| 要素 | 说明 |
| --- | --- |
| 输入 | 研究对象名称与类型（产品/公司/概念/技术/人物）；可选研究动机与特别关注点 |
| 输出 | 默认生成在 Agent 当前工作目录下的 `[topic]-[YYYYMMDD-HHmmss]/` 项目目录：`meta.json`、`sources/` 采集稿、`drafts/` 分章草稿、`output/report.md` 与 `output/report.html`；HTML 内容优先、轻样式，适配深色模式与 A4 打印 |
| 角色 | 用户提出对象与关注点并验收；Agent 负责采集、分析、写作、生成与质检 |
| 工具/资源 | `scripts/project_manager.py` 建项目/刷新状态/列出/清理；`scripts/generate_html.py` Markdown→HTML；`scripts/check_report.py` 分章字数、报告结构与套话机检；`references/schema.json` 采集与对比结构；`references/写作指南.md` 文风、篇幅、结构与类型适配；`references/质检清单.md` 人工质检项 |
| 状态 | pending → collecting → writing → completed |

**连接关系**：对象确认 → 项目初始化 → 三维并行采集 → 充分性自检与补搜 → 分章草稿 → 合并生成 → 机检与人检 → 交付；`meta.json` 记录状态，`drafts/` 承载分章草稿，脚本承担目录管理、格式转换与机械校验，参考资料只在对应步骤读取

## 为什么

帮用户与团队在立项、选型、投资、合作或内容创作前，看清一个对象的来龙去脉与竞争位置

- **场景**：当需要判断一个产品/公司/概念/技术/人物“值不值得跟、为什么是它、接下来会怎样”时，包括竞品分析、技术选型和尽职调查
- **问题**：单次搜索或百科式概述只有结论没有过程；信息不辨一手二手，关键判断无法追溯；每次研究的目录、结构和交付格式各不相同，字数与章节要求靠肉眼核对
- **价值**：深度（历史与竞争双维）、可追溯（来源清单与机检）、一致（固定目录、流程与质检）

## 怎么做

### 流程

按顺序执行；每一步的验收条件全部满足才能进入下一步。失败只允许最小修正、换法重试（必须有新假设）、停止并升级

| 步骤 | 做什么 | 验收条件 |
| --- | --- | --- |
| 1. 明确对象与初始化 | 确认对象、类型、研究动机与关注点；信息足够时不追问；在 Agent 当前工作目录执行，不要 `cd` 到技能目录；用绝对路径调用 `scripts/project_manager.py init "<对象>"` 建项目 | `meta.json` 存在且 `status=pending`；`sources/`、`drafts/`、`output/` 三个目录都存在；项目目录的父目录等于 Agent 当前工作目录 |
| 2. 并行采集 | 按 `references/schema.json` 的时间/空间/融合字段，派 3 个子 Agent 并行采集：时间维度写 `sources/temporal.md`，空间维度写 `sources/spatial.md`，深度争议写 `sources/debate.md`；prompt 写清目标、项目绝对路径、输出文件与联网指引 | 三个文件都存在；每个文件头含 `dimension`、`collected_at`、`sources_count` 字段；temporal 覆盖起源/关键节点/决策，spatial 覆盖竞品/口碑/格局；temporal 与 spatial 各含 ≥5 条不同 URL，debate 无争议时标注「暂缺」 |
| 3. 充分性自检与补搜 | 检查时间线是否连续、竞品是否遗漏主要玩家、关键事实是否有可靠来源；不足则定向补搜或追加子 Agent；把三项结论写入 `drafts/collection-review.md`；用绝对路径执行 `scripts/project_manager.py refresh "<项目目录>" --status collecting` | `collection-review.md` 存在且含三条带标题的结论，每条写明「结论 + 依据或补搜动作」；`meta.json` 的 `sources` 字段与实际文件一致；`status=collecting` |
| 4. 时间维度写作 | 用绝对路径执行 `scripts/project_manager.py refresh "<项目目录>" --status writing`；按叙事体在 `drafts/temporal.md` 写起源、诞生、演进、决策逻辑与阶段划分；细则读 `references/写作指南.md` | `meta.json` 的 `status=writing`；`drafts/temporal.md` 存在；执行 `scripts/check_report.py "<项目目录>/drafts/temporal.md"` 退出码 0 且输出 `错误: 0`；每个关键节点都有“发生了什么 + 为什么这么选” |
| 5. 空间维度写作 | 先判断无竞品/少量/充分三种场景，再在 `drafts/spatial.md` 写核心差异、用户口碑、生态位与趋势 | `drafts/spatial.md` 存在；执行 `scripts/check_report.py "<项目目录>/drafts/spatial.md"` 退出码 0 且输出 `错误: 0`；竞品 3 个以上时深入对比 3-5 个；每个竞品有真实用户声音而非官方宣传 |
| 6. 时空融合 | 在 `drafts/fusion.md` 按 `references/写作指南.md` 的五个问题逐条作答：历史如何塑造当下位置、优势与劣势的历史根源、竞品时间线对比、未来三剧本 | `drafts/fusion.md` 存在；执行 `scripts/check_report.py "<项目目录>/drafts/fusion.md"` 退出码 0 且输出 `错误: 0`；五个问题都有答案，每条判断能指回前文事实 |
| 7. 合并生成报告 | 按 `references/写作指南.md` 的固定结构把草稿合并为 `output/report.md`：一个 H1 标题、一句话定义、三章正文、来源清单、方法论说明；用绝对路径执行 `scripts/generate_html.py "<项目目录>/output/report.md" "<项目目录>/output/report.html" --title "<对象>"`；执行 `scripts/project_manager.py refresh "<项目目录>" --status completed` | `report.md` 有一个 H1 标题和六个 H2 部分，H2 标题含「一句话定义」「时间维度」「空间维度」「时空融合」「信息来源」「方法论」关键词；HTML 命令退出码 0 且文件非空；`meta.json` 中 `status=completed`，`markdown`/`html` 标志为 true |
| 8. 机器质检 | 用绝对路径执行 `scripts/check_report.py "<项目目录>"`；按输出修正 ERROR，逐条判断 WARN | 命令退出码 0；输出 `错误: 0`；每条 WARN 已修正或写明不适用原因 |
| 9. 人工质检与交付 | 逐条核对 `references/质检清单.md` 中的人工项；向用户报告文件位置、结构、校验结果与剩余风险 | 人工项全部勾选；交付含路径、结构、校验结果与剩余风险；无未标注来源的关键事实 |

**四环节映射**：步骤 1~3 为 Guides（对象、采集边界、充分性门槛），步骤 2 与 4~7 为 Action（采集、分章写作、合并生成），各步验收条件与步骤 8 的 `check_report.py` 为 Sensors，失败转向与停止条件为 Steering

**停止条件**：同一问题连续 3 轮不通过 → 停止并升级给人；`check_report.py` 连续 3 轮未通过 → 停止并报告具体失败项；关键事实无法验证 → 标注「暂缺」，不得编造；采集 3 轮仍不足 → 停止并说明缺口；出现范围外需求 → 停止并确认是否纳入。禁止跳过失败进入下一步

### 约束

- 只做研究对象的研究与报告，不执行研究对象之外的业务任务；不做代码调试、数据分析报表、公众号写作或标题摘要
- 不编造事实、数据、引文和来源；搜不到的信息必须标注「暂缺」
- 不把转载或聚合内容当一手来源；关键事实必须能追溯到官方、原始报道或论文
- 不加载本工作空间之外的全局技能；联网只使用运行时内置的检索工具
- 脚本只使用 Python 标准库，不引入第三方依赖
- 不覆盖既有项目目录；清理只允许删除 `pending` 或 `collecting` 状态的项目，且必须显式传 `--execute`
- 不写入密钥、Token 或真实个人信息；人物类对象只采集公开信息
- 不得在 `check_report.py` 仍有 ERROR 时交付

### 规则

- 项目根目录默认是 Agent 当前工作目录，不是技能目录；只有用户显式给出目录时才传 `--workspace`；未传时 `SPATIO_RESEARCH_DIR` 可作为外部覆盖；项目目录名为 `[topic]-[YYYYMMDD-HHmmss]`
- 子 Agent 的 prompt 描述目标（“获取/调研/了解”）而不写手段（“搜索/爬取”）；必须写明项目绝对路径和输出文件
- 一手来源优先：官方博客、Release Notes、公告 > 权威媒体原创报道 > 转载与聚合；学术类对象必须查询 arXiv API `https://export.arxiv.org/api/query`
- 时间维度用叙事故事体，每个关键节点还原当时的约束、选择与路径依赖
- 空间维度先判定 A/B/C 场景；竞品充分时选 3-5 个深入，其余简要提及
- 写作风格、类型适配与报告结构按 `references/写作指南.md` 执行；禁用“首先/其次/最后”“综上所述”“值得注意的是”等套话，`check_report.py` 会机检提示
- 关键事实在文末来源清单标注 URL 与访问时间；推测内容明确标注为推测
- 全文用中文；代码、URL、命令保持原文
- HTML 排版由 `scripts/generate_html.py` 统一负责，保持内容优先、轻样式，不额外注入装饰性内联样式
- 各章 H2 标题必须含写作指南规定的章节关键词，确保 `check_report.py` 能定位并统计字数