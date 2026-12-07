# 危机评估卡（crisis）

从「当前市场最大的利空」出发，判断它杀的是逻辑、业绩还是估值，评估受影响敞口，并回答一个问题：**人们的观点有没有可能在未来反转，我们能不能在这个敞口里赚到钱。**

它和产业卡 V3.0 是两条腿：V3.0 从新信息找景气/准入，危机卡从悲观定价找预期反转。两者都是**面向敞口建仓**，不押个股。

## 什么时候做

每天 8:30，用户说「跑」时，和 2 张 V3.0 产业卡一起完成 1 张。不设固定守护进程。

## 三条硬门槛

1. **杀逻辑不出机会。** `crisisType.primary` 为杀逻辑，或混合型里含杀逻辑时，`verdict` 只能是「观察」或「回避」。
2. **判机会必须四件套齐全。** `logicIntact=true`，且 `imagination`、`catalysts`、`falsifiers`、`unfalsifiableWindow` 都非空。
3. **不把「跌得多」当机会。** 悲观消化度要有信号支撑；没有观点反转路径，就写观察或回避。
4. **每个敞口都要落到个股。** 每条 `exposures` 至少被一只 `stocks[].exposureIds` 引用；每只个股至少挂一个敞口。渲染器会拒绝孤儿敞口。

## 字段

| 字段 | 必填 | 写法 |
| --- | --- | --- |
| `date` | 是 | 报告日，`YYYY-MM-DD` |
| `headline` | 是 | 陈述句，不含问号 |
| `summary` | 是 | 两三句，说清利空、被压的是什么、本卡结论 |
| `triggerEvent` | 是 | `text` / `date` / `refs`；date 在回看窗口内 |
| `lookbackDays` | 否 | 默认 7 天 |
| `crisisType.primary` | 是 | 杀逻辑 / 杀业绩 / 杀估值 / 混合 |
| `crisisType.secondary` | 混合必填 | 杀逻辑 / 杀业绩 / 杀估值 |
| `crisisType.note` | 是 | 一句话说清判断依据 |
| `pessimism.level` | 是 | 0–5 整数；0 = 未消化，5 = 较充分 |
| `pessimism.label` | 是 | 一句话描述，如「悲观消化中」 |
| `pessimism.signals[]` | 是 | `name` / `value` / `reading` / `refs`；取不到写「未取得」 |
| `pessimism.signals[].reading` | 是 | 消化中 / 已消化 / 未消化 / 与悲观无关 / 未取得 |
| `exposures[].id` | 是 | 敞口编号，E1、E2；每只个股用 `exposureIds` 挂靠 |
| `exposures[].chain` | 是 | 事件→业务→公司 |
| `exposures[].direction` | 是 | 利多 / 利空 / 不确定 / 分化 |
| `exposures[].type` | 是 | 直接受影响 / 间接受益 / 间接受损 / 无关 |
| `exposures[].refs` | 是 | 必须可解析 |
| `opportunity.logicIntact` | 是 | 布尔；false ⇒ 不能判机会 |
| `opportunity.viewCanChange` | 是 | 布尔；共识能否反转 |
| `opportunity.imagination[]` | 判机会必填 | `point` / `refs`；TAM、政策、技术迭代、订单能见度、渗透率 |
| `opportunity.unfalsifiableWindow` | 判机会必填 | 未来 1–2 季度，负面叙事为何短期难被证实 |
| `opportunity.catalysts[]` | 判机会必填 | `text` / `window` / `refs`；下一次什么数据或订单能证明 |
| `opportunity.falsifiers[]` | 判机会必填 | `text` / `refs`；什么会证伪 |
| `stocks[]` | 是 | `name` / `code` / `business` / `position` / `resonant` / `parallel` / `exposureIds` / `pitch` / `risk` / `refs`；exposureIds 必须挂到已有敞口 |
| `verdict` | 是 | 机会 / 观察 / 回避 |
| `positionNote` | 是 | 定性仓位（轻/中/重 + 条件），不写金额 |
| `reviewDate` | 是 | 复核日，≥ date |
| `sources[]` | 是 | `id` / `title` / `publisher` / `date`，`url` 选填 |
| `note` / `noteRefs` | 否 | 补充说明，refs 必须可解析 |

## 悲观消化度（先定性）

没有 Wind/Choice 接口时，用公开信息凑信号，逐条标 `reading`，取不到写「未取得」：

- 指数或板块回撤幅度、估值分位（有就写，没有写未取得）
- 成交额、换手、两融余额
- 涨跌家数、跌停家数、新低家数
- 新闻密度：负面报道持续天数
- 卖方下调密度
- 产业资本增持/回购、ETF 申赎

`level` 是综合判断，不是精确分数。信号越少，越要保守。

## 机会评估四问

1. **逻辑还在吗？** 需求、护城河、资质、利润路径是否被永久破坏。单季报差不是杀逻辑。
2. **观点能反转吗？** 市场现在交易的是什么叙事？什么数据/政策/订单会让它改口？
3. **有想象空间吗？** 不是故事，是下一次财报、订单或政策能验证的东西。
4. **短期不可证伪吗？** 未来 1–2 季度，负面叙事是否难被证实？同时写清什么会证伪——不可证伪不等于死钱。

## 命令

```sh
# JSON → 单页 HTML
python3 crisis/scripts/render_crisis.py crisis/examples/case.example.json \
  正式卡/YYYYMMDD/危机评估卡-YYYY-MM-DD.html

# HTML → A4 PDF（自动走通用转换，不按产业卡处理）
bash 报告评审记录/scripts/convert-any.sh --formal YYYYMMDD
```

渲染器会校验：日期与回看窗口、危机类型、杀逻辑硬门槛、判机会四件套、悲观信号、敞口、公司字段、来源引用、禁用词。

## 输出命名

- HTML：`正式卡/YYYYMMDD/危机评估卡-YYYY-MM-DD.html`
- PDF：`待打印PDF/YYYYMMDD/危机评估卡-YYYY-MM-DD-打印版.pdf`

模板带 `<meta name="industry-card-version" content="crisis-1.0">`，不含 V3.0 的 `3.0` 标记，也不含 `route / score / compare / evidence` 四个 section id，所以 `convert-any.sh` 会自动走通用 A4。

## 风险与边界

- **价值陷阱**：便宜可能是杀业绩伪装成杀估值；`logicIntact` 要真判断，别用「跌多了」代替。
- **杀业绩会漂移成杀逻辑**：分类会演化，`reviewDate` 到期必须复核，必要时升级。
- **不可证伪 = 死钱**：不写催化剂和复核日的「安全」不是安全。
- **定性仪表盘主观**：只给 0–5 与信号，不假装精确。
- **同日多个利空**：选影响面最大的作为 `triggerEvent`，其余写进 `note`，不拆多张卡。
- **无明确利空**：仍出观察卡，`triggerEvent.text` 写「本轮未发现主级利空，记录待观察信号」，不编造危机。

## 不做的事

- 不押个股，先写敞口链。
- 不写没有个股承接的敞口；每条敞口至少一只个股。
- 不写免责声明。
- 不把杀逻辑写成机会。
- 不把「跌得多」当成「悲观已消化」。
- 不写具体仓位金额，只写轻/中/重与条件。
