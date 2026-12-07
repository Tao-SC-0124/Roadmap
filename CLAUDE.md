# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# 产业信息卡工作区 · V3.0

## 30 秒对齐

- 默认包：**V3.0**，入口 `skill/SKILL.md`
- 独立包：**V2.3**，入口 `skill/v2.3/SKILL.md`
- 模式：按需。用户没明确说 V2.3 时，一律按 V3.0。
- **每日跑（3 张）**：2 张 V3.0 + 1 张危机评估卡。用户 8:30 在会话里说「跑」触发；危机卡规则见 `crisis/README.md`，briefing 保留为可选工具、不再进每日跑。
- 正式 HTML：`正式卡/YYYYMMDD/`；打印 PDF：`待打印PDF/YYYYMMDD/`
- **出卡默认 HTML＋PDF 一起跑**：2026-11-24 起，每次生成 V2.3／V3.0／危机评估卡后立即 `convert-any.sh --formal YYYYMMDD`，不再等用户单独说“做成 PDF”。
- 新会话先读 `README.md` 与 `AGENTS.md`，执行契约是 `skill/SKILL.md`。

## 两套包，互不混用

| 包 | 入口 | 模板／脚本 | 规则 |
| --- | --- | --- | --- |
| **V3.0（默认）** | `skill/SKILL.md` | `assets/card-template.html`、`scripts/render_card.py`、`scripts/print_card.mjs` | 新信息 → 三维准入（每项 ≥3、合计 ≥11）→ 历史对照 → 路演公司 |
| **V2.3（独立）** | `skill/v2.3/SKILL.md` | `assets/skeleton-template.html`、`scripts/validate_card.py`、`config.example.yaml` | named_research（不再进每日跑）；跌幅榜×S/A 节点；B≥3、C≥3、B＋C≥7 |

- 平台 skill 名不同：V3.0 是 `industry-exposure-card`，V2.3 是 `industry-exposure-card-v23`（各见包内 `manifest.json`），两者可并装。
- V3.0 不使用 V2.3 的 B+C 准入；V2.3 不使用 V3.0 的三维评分。
- 用户明确说“按 V2.3 / 复现 V2.3”时，只读 `skill/v2.3/` 及其 `references/`。
- 两套模板、references、脚本不得交叉复制。

## 架构与数据流

### V3.0：JSON → HTML → PDF

- `skill/scripts/render_card.py` 只做两件事：`validate()` 校验研究数据，然后把值代入 `skill/assets/card-template.html` 的 `{{TOKEN}}`（`DATE / HEADLINE / SUMMARY / IMPACTS / DESCRIPTION / SCORES / HISTORY / STOCKS / SOURCES`）。**模板与渲染器必须成对修改**：新增字段要同时加模板占位符和 `render()` 的 tokens；模板里出现未登记的 `{{TOKEN}}` 会直接 `KeyError`。
- 顶层键 `date / headline / summary / scores / history / stocks / sources` 必填，缺任一项会在 `validate()`／`render()` 触发 `KeyError`（`main()` 捕获后非零退出）；`impacts / note / noteRefs / holdReason` 可选。输出目录会自动创建。
- 校验失败直接非零退出：`date` 必须 ISO；`headline` 不得含问号；`scores` 必须恰好含 `expectation / scale / transmission` 三个键，每个是 `{value: 0–5 整数, reason}`（可选 `refs`）；来源 ID 须匹配 `[a-zA-Z][a-zA-Z0-9-]*` 且唯一；所有 `refs / newsRefs / noteRefs / mechanismRefs`（含每个评分项与每条 `impacts` 的 `refs`）必须能解析到已登记来源；每条 `impacts` 的 `label / text / refs` 都必填；`tags` 只允许「政策依赖高」「技术迭代」；**JSON 里只要出现 `impacts` 键（哪怕是空数组）或任一公司填了 `pitch`/`risk`**，所有公司 `pitch` 与 `risk` 必填。
- **低于 11 分不会报错**：渲染器照常输出，并在页面上写「未过准入 · X/15」。准入是业务规则，不是渲染阻塞——未准入卡可以合法存在。`holdReason` 非空同样判为未准入，页面上会显示该理由。
- 生成的 HTML 带 `<meta name="industry-card-version" content="3.0">`，这是后续 PDF 分流的唯一标记。
- `skill/scripts/print_card.mjs` 只接受带上述标记的 V3.0 卡；A4 先用 scale=1，两页则试 0.97，恰好两页时再试 1.13 放大；超过两页直接报错，必须先精简卡片。打印时用 `page.route` 拦截全部 `http(s)` 请求，远程图片/字体不会加载；`REPORT_RUNTIME` 默认指向 `~/.cache/codex-runtimes/codex-primary-runtime/dependencies`。
- 字段契约与验收口径的真源是 `skill/references/html.md`（数据结构）、`research-paths.md`（取证/评分/历史对照）、`printing.md`（A4 打印）；渲染器只机检其中可自动检查的部分，脚本通过不等于语义通过。

### V2.3：骨架 → 校验 → PDF

- 没有渲染器。复制 `assets/skeleton-template.html`，只替换占位符、按实际条数展开或删除 `REPEAT`，条件块 0/1 次；交付文件不得残留 `{{…}}`、`<!--`、`-->` 或 `REPEAT`。
- `validate_card.py` 是结构契约检查：单文件；`main/header/footer` 各一次；七个 section id（`route / score / compare / growth / downside / evidence / rules`）；内嵌 `card-data` JSON 的 `total == B + C`；`R=(hi-px)/(px-lo)` 与 B 分档一致；十格条格数与 B/C 一致；`src-N` 来源引用可解析；页脚固定文案；禁用词与概率字段。`--daily` 额外检查 B≥3、C≥3、B+C≥7。
- 脚本通过 ≠ 语义通过：`references/preflight-checklist.md` 仍是每次交付前的阻断清单。

### 危机评估卡：crisis → HTML → PDF

- 独立产线，不属于两个 skill 包。规则 `crisis/README.md`；模板 `crisis/assets/crisis-template.html`；渲染器 `crisis/scripts/render_crisis.py`。
- 它从「当前市场最大的利空」出发：先把利空分成杀逻辑／杀业绩／杀估值／混合，再做定性悲观消化度、受影响敞口与机会评估；和 V3.0 一样面向敞口建仓，不押个股。
- **硬门槛**：杀逻辑（或混合含杀逻辑）不能判「机会」，只能观察／回避；判「机会」必须 `logicIntact=true` 且 `imagination / catalysts / falsifiers / unfalsifiableWindow` 非空，并写 `reviewDate`；**每条 `exposures` 至少被一只 `stocks[].exposureIds` 挂靠，每只个股至少挂一个敞口，孤儿敞口直接失败**。
- `validate()` 还检查：`date`/`triggerEvent.date`/`reviewDate` 为 ISO 且回看窗口内；`pessimism.level` 为 0–5 整数、signals 非空；`exposures` 非空；`stocks` 的 pitch/risk 必填；来源 ID 唯一且 refs 可解析；整份 JSON 禁用「免责／仅供参考／不构成投资建议」，并扫描「值得关注／或迎／市场聚焦／拭目以待／引发关注／有望反转／即将起飞／抄底良机／确定性强／必然／肯定」。输出目录会自动创建。
- 渲染出的 HTML 带 `<meta name="industry-card-version" content="crisis-1.0">`，不含 `3.0` 标记，也不含 `route / score / compare / evidence` 四个 id，因此 PDF 自动走通用 A4。
- `briefing/` 保留为可选工具（影响面广、方向难判的事件），但不再进入每日跑。

### PDF 统一分流

`报告评审记录/scripts/convert-any.sh` 按内容识别，不按文件名：

1. 有 `industry-card-version=3.0` meta → `skill/scripts/print_card.mjs`（V3.0，优先一页、最多两页）。
2. 否则若同时具备 `route / score / compare / evidence` 四个 `id` → `html-report-to-pdf.mjs`（V2.2／V2.3 六页流程）。
3. 其余单文件 HTML → `convert-generic.mjs`（通用 A4）。

`--formal` 读 `正式卡/` 写 `待打印PDF/`；`--inbox` 读 `inbox/` 写 `outbox/`；`--dir YYYYMMDD` 就地转换单个日期目录。工作区根目录的 `转正式卡PDF.command` 是 `--formal` 的双击包装。

### 配置与状态

- `config.yaml`（工作区）是运行时配置：`default_skill: v3`、`run_mode: on_demand`、`daily_push_workflow`（2 张 V3.0 + 1 张危机卡，8:30 由用户说「跑」触发；新闻窗口 3 天、危机回看 7 天）、60/120/250 日筛选、输出目录、`state_dir`。V2.3 包内 `config.example.yaml` 是分发默认值。
- V2.3 去重读 `报告评审记录/.state/pushed-index.json`（样例 `skill/v2.3/state/pushed-index.example.json`）；`.state/` 不进 git。

## 常用命令

```sh
cd /Users/zhengyuanjie/Desktop/产业信息卡skill

# V3.0：JSON → HTML
python3 skill/scripts/render_card.py 信息卡/Version3.0/案例数据.json 正式卡/YYYYMMDD/产业信息卡.html

# V3.0：HTML → A4 PDF（优先一页，必要时两页）
node skill/scripts/print_card.mjs 正式卡/YYYYMMDD/产业信息卡.html --out-dir 待打印PDF/YYYYMMDD

# V2.3：结构校验（--daily 额外检查 B≥3、C≥3、B＋C≥7）
python3 skill/v2.3/scripts/validate_card.py "正式卡/YYYYMMDD/某卡.html" --daily

# 危机评估卡：JSON → HTML
python3 crisis/scripts/render_crisis.py crisis/examples/case.example.json 正式卡/YYYYMMDD/危机评估卡-YYYY-MM-DD.html

# 四类产物统一转 PDF（按 DOM/meta 自动分流）
bash 报告评审记录/scripts/convert-any.sh --formal YYYYMMDD
bash 报告评审记录/scripts/convert-any.sh --formal            # 全部
bash 报告评审记录/scripts/convert-any.sh --dir YYYYMMDD       # 就地转换报告目录
bash 报告评审记录/scripts/convert-any.sh "path/to/x.html"     # 单文件
./转正式卡PDF.command                                          # macOS 双击包装

# 分发包校验和
shasum -a 256 dist/*.zip
```

V3.0 打印依赖 Node（`.mjs` 用顶层 await，需 ≥18）+ Playwright + Chrome + 可 `import pypdf` 的 Python（≥3.8，脚本用 walrus 与 `fromisoformat`）；路径可用 `REPORT_PLAYWRIGHT`、`REPORT_CHROME`、`REPORT_PYTHON`、`REPORT_RUNTIME` 覆盖。渲染器、briefing 与 crisis 只需 Python 3.8+，不依赖 Node。

## 验证与自检（无测试框架）

仓库没有单元测试。改模板／脚本后，至少跑对应的两道闸：

```sh
# V3.0 渲染器冒烟：校验失败会非零退出
python3 skill/scripts/render_card.py 信息卡/Version3.0/案例数据.json /tmp/v3-card.html

# V2.3 结构校验（拿历史满意卡当夹具；应流股份这张 0 错误 0 提醒）
python3 skill/v2.3/scripts/validate_card.py "skill/v2.3/assets/examples/燃气轮机热端部件-应流股份-产业信息卡-2026-11-03.html" --daily

# 危机评估卡冒烟：合法样例应通过，两个夹具应非零退出
python3 crisis/scripts/render_crisis.py crisis/examples/case.example.json /tmp/crisis.html
python3 crisis/scripts/render_crisis.py crisis/examples/case.invalid-logic.json /tmp/crisis-bad.html; echo "exit=$?"
python3 crisis/scripts/render_crisis.py crisis/examples/case.invalid-empty.json /tmp/crisis-bad2.html; echo "exit=$?"
python3 crisis/scripts/render_crisis.py crisis/examples/case.invalid-orphan.json /tmp/crisis-bad3.html; echo "exit=$?"
```

- `skill/assets/case.example.json` 是字段骨架（虚构材料）；`信息卡/Version3.0/案例数据.json` 是完整样例，冒烟用后者。
- V3.0 打印冒烟必须用带 3.0 标记的真实卡；`print_card.mjs` 会拒绝旧版 HTML。

## 硬规则

- **默认 V3.0**；只有用户明确要求 V2.3 才切包。
- **V3.0**：三维分每项 ≥3 且合计 ≥11 才准入；未过线写「未准入」及具体缺口；每家公司必须有「共振敞口／并行敞口／一句话路演／一句话风险」。
- **V2.3**：named_research 准入三条（未确认杀逻辑、B≥3、C≥3、B＋C≥7）；必须有 60/120/250 交易日跌幅榜来源＋90 天 S/A 节点；无 S/A 不出卡。
- **危机评估卡**：杀逻辑（或混合含杀逻辑）不能判「机会」；判「机会」必须 `logicIntact=true` 且 `imagination / catalysts / falsifiers / unfalsifiableWindow` 非空，并写 `reviewDate`；每个敞口至少一只个股、每只个股至少挂一个敞口；不把「跌得多」当悲观已消化。
- **briefing（可选工具）**：不评分、不过准入；每条有「大白话一句 + 精确事实 + 来源」；方向看不准写「不确定」；`excluded` 记录扫过但没上表的候选。
- 不编数据，取不到写「未取得」；不读外部金融日历仓库；卡片不写免责声明。
- **每次出卡默认同时转 PDF**（HTML 与 PDF 一起交付）；用户 2026-11-24 起明确要求，不再等单独打印指令。
- 不擅自改规则、升版本、commit 或 push；用户明确要求才做。

## 输出与命名

- 日期目录统一 `YYYYMMDD`，卡文件名用 `YYYY-MM-DD`。
- V3.0 卡名：`<主题>-产业信息卡-YYYY-MM-DD.html`；PDF 默认加 `-打印版.pdf`。
- V2.3 卡名：`<敞口>-<主标的>-产业信息卡-YYYY-MM-DD.html`；同日同标的多次出卡追加 `-NN`。
- 危机评估卡名：`危机评估卡-YYYY-MM-DD.html`；PDF 默认加 `-打印版.pdf`。briefing 时间表仍用 `今日要闻时间表-YYYY-MM-DD.html`（可选工具）。
- 不要把 PDF 放进 `正式卡/`，也不要把 HTML 放进 `待打印PDF/`。

## 目录与 Git 边界

- `skill/` V3.0 当前包；`skill/v2.3/` V2.3 独立包；`信息卡/Version3.0/`、`信息卡/Version2.3/` 为版本资料（不覆盖，升版本新建目录）。
- `信息卡/Version3.0/skill/industry-exposure-card/` 是 V3.0 完整发布快照（SKILL、模板、references、脚本齐全）；改包以 `skill/` 为准，勿反向覆盖。
- `报告评审记录/` 是 PDF 引擎、inbox/outbox、历史评审与 `.state/`。
- `crisis/` 是危机评估卡的规则、模板、渲染器与示例；`briefing/` 是可选的时间表工具，两者都独立于两个 skill 包。
- **不提交**：`正式卡/`、`待打印PDF/`、`research/`、`dist/*.zip`、`_archive/`、`报告评审记录/` 日期目录/PDF/HTML/`.制作/`/`.state/`、`skill/outputs/`、`skill/v2.3/outputs/`。
- **提交**：`skill/` 两个包源码、`crisis/`、`briefing/`、`信息卡/`、`报告评审记录/SKILL.md` 与 `scripts/`、`README.md`、`AGENTS.md`、`CLAUDE.md`、`config.yaml`、`docs/`、`dist/checksums.txt`。

## 改动的正确落点

- V3.0：改 `skill/SKILL.md`、`skill/references/`、`skill/assets/card-template.html`、`skill/scripts/`；重跑 `render_card.py` 与 `print_card.mjs`，重打 `dist/industry-exposure-card-skill-v3.0.0*.zip`。
- V2.3：改 `skill/v2.3/` 对应文件并同步 `信息卡/Version2.3/`；重跑 `validate_card.py`，重打 `dist/industry-exposure-card-skill-v2.3.0*.zip`。
- 危机评估卡：改 `crisis/README.md`、`crisis/assets/crisis-template.html`、`crisis/scripts/render_crisis.py`；模板与渲染器必须成对修改；改完跑 `crisis/examples/case.example.json` 冒烟，并确认两个 invalid 夹具仍非零退出。
- briefing（可选工具）：改 `briefing/README.md`、`briefing/assets/briefing-template.html`、`briefing/scripts/render_briefing.py`；改完跑 `briefing/examples/case.example.json` 冒烟。
- 每个包有两种 zip：`*-vX.Y.Z.zip` 根目录带包目录，`*-flat.zip` 让 `SKILL.md` 直接在 zip 根；重打后更新 `dist/checksums.txt`。
- 升版本时同步 `skill/SKILL.md` frontmatter、`skill/manifest.json`、zip 文件名，并更新 `docs/迁移说明.md`；V2.3 对应 `skill/v2.3/manifest.json`。
