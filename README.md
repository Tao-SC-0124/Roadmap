# 产业信息卡工作区 · V3.0

默认入口是 [skill/SKILL.md](skill/SKILL.md)（V3.0）。V2.3 保留为独立包 [skill/v2.3/SKILL.md](skill/v2.3/SKILL.md)。两套规则各自完整，不混用。

## 两套独立包

| 包 | 目录 | 入口 | 模板／脚本 | 适用 |
| --- | --- | --- | --- | --- |
| **V3.0（默认）** | `skill/` | `skill/SKILL.md` | `assets/card-template.html`、`scripts/render_card.py`、`scripts/print_card.mjs` | 单页事件驱动卡：新信息→三维准入→历史对照→路演公司 |
| **V2.3（独立）** | `skill/v2.3/` | `skill/v2.3/SKILL.md` | `assets/skeleton-template.html`、`scripts/validate_card.py`、`config.example.yaml` | named_research（不再进每日跑）、跌幅榜×S/A 节点、B+C 准入 |

V2.3 包的平台 skill 名为 `industry-exposure-card-v23`，V3.0 为 `industry-exposure-card`，两者可并装。

**切换规则**：

- 用户没有明确说 V2.3 时，一律按 V3.0 执行。
- 用户明确说“按 V2.3”“复现 V2.3”时，只读 `skill/v2.3/SKILL.md` 及其 `references/`，不要套用 V3.0 的三维评分，也不要把 V2.3 的 B+C 准入套到 V3.0 卡上。
- V3.0 的样卡与数据在 `信息卡/Version3.0/`；V2.3 的业务规范在 `信息卡/Version2.3/`。

## 每日跑的 3 张产物

用户 8:30 在会话里说「跑」时，一次产出：

| 数量 | 产物 | 规则 |
| --- | --- | --- |
| 2 | V3.0 产业卡 | `skill/`（新信息→三维准入→历史对照→路演公司） |
| 1 | **危机评估卡** | `crisis/README.md`（最大利空→杀逻辑/杀业绩/杀估值→敞口与机会评估） |

危机卡的核心：系统性悲观消化后，买入有想象空间的敞口；杀逻辑不出机会，杀估值和杀业绩才可能有机会。**每个敞口都必须落到具体个股**：每条敞口至少一只个股，每只个股至少挂一个敞口。`briefing/` 时间表保留为可选工具，不再进每日跑。

## 目录

| 路径 | 放什么 | 进 git |
| --- | --- | --- |
| `skill/` | V3.0 当前包：SKILL、模板、references、render/print 脚本 | 是 |
| `skill/v2.3/` | V2.3 独立包：SKILL、config、references、skeleton、validate 脚本 | 是 |
| `信息卡/Version3.0/` | V3.0 样卡、案例数据、打印 PDF 样板 | 是 |
| `信息卡/Version2.3/` | V2.3 业务规范、变更登记、示例卡 | 是 |
| `crisis/` | 危机评估卡：规则、模板、渲染器、字段示例 | 是 |
| `briefing/` | 可选的时间表工具：规则、模板、渲染器、字段示例 | 是 |
| `正式卡/YYYYMMDD/` | 正式 HTML；V3.0、V2.3 与危机卡都写这里 | **否** |
| `待打印PDF/YYYYMMDD/` | 由正式卡转出的打印 PDF | **否** |
| `报告评审记录/` | PDF 引擎、inbox/outbox、历史评审、`.state/` | 部分 |
| `research/` | 行情/K 线/筛选缓存 | **否** |
| `dist/` | V3.0、V2.3 上传 zip 与 `checksums.txt` | zip 否，checksums 是 |
| `docs/` | 迁移说明与版本记录 | 是 |
| `_archive/` | 旧 zip、停用金融日历、迁移期文件 | **否** |

## 常用命令

```sh
cd /Users/zhengyuanjie/Desktop/产业信息卡skill

# V3.0：JSON → 单页 HTML
python3 skill/scripts/render_card.py 信息卡/Version3.0/案例数据.json 正式卡/YYYYMMDD/产业信息卡.html

# V3.0：HTML → A4 PDF（优先一页，必要时两页）
node skill/scripts/print_card.mjs 正式卡/YYYYMMDD/产业信息卡.html --out-dir 待打印PDF/YYYYMMDD

# V2.3：结构校验（--daily 额外检查 B≥3、C≥3、B＋C≥7）
python3 skill/v2.3/scripts/validate_card.py "正式卡/YYYYMMDD/某卡.html" --daily

# 危机评估卡：JSON → 单页 HTML（最大利空→分类→敞口→机会）
python3 crisis/scripts/render_crisis.py crisis/examples/case.example.json 正式卡/YYYYMMDD/危机评估卡-YYYY-MM-DD.html

# 四类产物统一转 PDF（按 DOM/meta 自动分流）
bash 报告评审记录/scripts/convert-any.sh --formal YYYYMMDD

# 全部正式卡
bash 报告评审记录/scripts/convert-any.sh --formal

# 分发包校验
shasum -a 256 dist/*.zip
```

## 输出约定

- 正式 HTML：`正式卡/YYYYMMDD/`；V3.0 用 `<主题>-产业信息卡-YYYY-MM-DD.html`，V2.3 用 `<敞口>-<主标的>-产业信息卡-YYYY-MM-DD.html`，危机卡用 `危机评估卡-YYYY-MM-DD.html`。
- 打印 PDF：`待打印PDF/YYYYMMDD/`；V3.0 与危机卡默认 `<文件名>-打印版.pdf`，V2.3 仍是 `<公司>-首次评审打印版-YYYYMMDD.pdf`。
- V3.0 样板：`信息卡/Version3.0/产业信息卡-V3.0.html` 与 `信息卡/Version3.0/产业信息卡-V3.0-打印版.pdf`。
- V3.0、V2.3 与危机卡都不在卡面写免责声明；来源、评分与口径按各自规则执行。

## 更新纪律

- 只改 V3.0：改 `skill/SKILL.md`、`skill/references/`、`skill/assets/card-template.html`、`skill/scripts/`。
- 只改 V2.3：改 `skill/v2.3/` 对应文件，并同步 `信息卡/Version2.3/` 规范。
- 危机卡：改 `crisis/README.md`、`crisis/assets/crisis-template.html`、`crisis/scripts/render_crisis.py`；模板与渲染器成对修改；跑 `crisis/examples/case.example.json` 冒烟，并确认两个 invalid 夹具非零退出。
- 改任一包/产线的模板、脚本或规范后，重跑对应样例：V3.0 跑 `render_card.py` 与 `print_card.mjs`；V2.3 跑 `validate_card.py`；危机卡跑 `render_crisis.py`。
- 重新打包 `dist/` 下对应 zip，并更新 `dist/checksums.txt`。
- 不擅自改规则、升版本、commit 或 push；用户明确要求才做。

## 关键链接

- V3.0 入口：[`skill/SKILL.md`](skill/SKILL.md)
- V3.0 数据字段：[`skill/references/html.md`](skill/references/html.md)
- V3.0 取证/评分：[`skill/references/research-paths.md`](skill/references/research-paths.md)
- V3.0 打印：[`skill/references/printing.md`](skill/references/printing.md)
- V3.0 样板：[`信息卡/Version3.0/产业信息卡-V3.0.html`](信息卡/Version3.0/产业信息卡-V3.0.html)
- V2.3 入口：[`skill/v2.3/SKILL.md`](skill/v2.3/SKILL.md)
- V2.3 规范：[`信息卡/Version2.3/信息卡-Version2.3-执行规范.md`](信息卡/Version2.3/信息卡-Version2.3-执行规范.md)
- 危机评估卡：[`crisis/README.md`](crisis/README.md)
- 可选时间表：[`briefing/README.md`](briefing/README.md)
- PDF 引擎：[`报告评审记录/SKILL.md`](报告评审记录/SKILL.md)
- 迁移说明：[`docs/迁移说明.md`](docs/迁移说明.md)
