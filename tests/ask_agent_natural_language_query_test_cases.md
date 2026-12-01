# Ask the agent 自然语言问数 Test Cases

**审核稿 · Olist v2 · 57 个独立用例 · 待执行**

本清单用于审核从 **Ask the agent → Custom question** 提交自然语言问题后的业务口径、结果和证据。每题保留原始输入，并给出可独立复核的验收方法。标为 **Needs Clarification** 的用例列出了待确认的口径以及已经可以审核的判据。

- 测试输入和功能需求来源。[原始问题清单](ask_agent_natural_language_query_tests.md) · [PRD](../docs/PRD.md) · [验收计划](../docs/acceptance.md)
- 业务口径和数据边界来源。[数据字典](../docs/data-dictionary.md) · [经营分析方法](../docs/operations-methods.md) · [商家评分与评论归因](../docs/merchant-scoring.md) · [分析技能需求](../docs/design/specs/2026-11-20-analysis-skills.md)
- 实现核对范围包括自定义入口、API 和控制器、模型计划、仓库视图及各专项分析。[Ask 页面](../frontend/src/Ask.tsx) · [API](../commerce/api.py) · [控制器](../commerce/agent.py) · [计划与编译](../commerce/plans.py) · [模型路由](../commerce/model.py) · [仓库定义](../commerce/schema.py) · [统计](../commerce/stats.py) · [经营技能](../commerce/operations_skills.py) · [履约技能](../commerce/skills.py) · [评价技能](../commerce/review_skills.py)

## 审核后用于执行的设置

- 使用 `runtime/olist-v2` 对应的 Olist v2 快照。记录当前快照 ID、数据范围和模型模式，并用原始 CSV 的哈希核对快照来源。测试常规产品路径时使用已配置模型的工作台。日期控件留空，选择 Custom question，逐题提交原文。工作台的默认回答语言为 English，本清单校验中文输入的业务语义。
- **Pass** 要同时满足该题明确的判据与适用的公共判据。**Fail** 包括错误数值、错误口径、漏字段或漏分组、虚构证据。对于口径已确定且源数据足够的题，通用澄清、执行失败或只完成部分任务也记 Fail。**Needs Clarification** 只暂缓依赖待定口径的正式判定，仍可检查已经明确的条件。
- 自定义路径的类型化计划限定指标、维度和技能，离线语法匹配有限，技能有固定输入和输出。正式判定以原问题在自定义入口的结果为准，并记录实际路由和缺失项。选技能按钮、手工传日期或改写问句得到的结果可用于定位问题。
- 成功的分析应可从运行记录取回请求 ID、原问题、状态、快照、指标定义、筛选、粒度、实际只读 SQL、结果及适用的限制。PRD 要求支持的分组销售查询提供与表格一致的图表。明确要求画图的题按逐题图表标准验收。澄清和拒绝应解释对应缺口。若未查询，证据中不得出现虚构的已执行 SQL。空结果和执行错误要能在页面和运行状态中区分。[FR-01 至 FR-03](../docs/PRD.md)
- 逐行比较键、计数、金额和顺序。计数与 ID 要精确一致，金额按十进制计算至分，平均值、比例和区间以结果可导出的原始精度核对，页面显示按对应单位和小数位舍入。中间计算和排名使用未舍入值，文档明确要求先舍入的指标遵循对应规则。名次有既定同分规则时按规则核对。其余 Top N 如遇截断处并列，核验全部优于边界的成员，边界成员按明确且一致的同分规则核查。零分母用无数据或不可计算表示。
- 开放式分析逐条核验结论所引用的数值、比较分组和样本量，检查推理是否符合所用证据并覆盖原问题。评论主题通过本地聚合核查，公开输出仅用匿名 ID 和汇总。禁止把观察性关联写成已证实的因果关系。

## 独立 Ground Truth 口径

以独立 DuckDB 查询读取原始 CSV 或仓库基表，也可用 Python 标准库读取 CSV 并以 `Decimal` 计算金额。参考计算从源字段重建，避免调用 Agent、计划编译器、报告视图和技能结果。Agent 的证据 SQL 用于追溯自身答案。已有独立参考可覆盖部分基础题、评价分组和商家评分，扩展计算按各题说明完成。[独立 CSV 参考](../evaluation/kaggle_olist/oracle.py) · [独立商家与商品评价参考](../evaluation/skill_checks/merchant_oracle.py) · [CSV 清单](../evaluation/kaggle_olist/verified/manifest.json)

各用例用以下记号描述参考 SQL 或 Python 输入表。显式日期范围使用源本地的 `order_purchase_timestamp`，起始日含、截止日不含。月份按下单月。日期为空的记录不参加有日期筛选或分月的计算。

| 记号 | 从原始字段独立构造 |
|---|---|
| `O` | `orders`，一行一订单，保留全部状态。通过 `customer_id` 连接 `customers`，取收货州、原始收货城市和 `customer_unique_id`。 |
| `D` | `O` 中 `order_status = 'delivered'` 的订单。未指定状态的商品成交额与销量默认用此集合。 |
| `I` | `order_items` 与 `D` 通过 `order_id` 连接。一行计一件，`price` 为商品成交额，`freight_value` 单列。品类依次取英文翻译、源品类、`unknown`。按卖家或商品分组时以商品行归因。 |
| `P` | `order_payments` 与 `D` 通过 `order_id` 连接。一行对应唯一 `(order_id, payment_sequential)`，实付取 `payment_value`。 |
| `R` | `order_reviews` 中 1–5 星的有效记录，每单选一条。按回答时间降序、创建时间降序（空值最后）、评价 ID 升序（空值最后）、源 CSV 记录序号升序。1–2 星为差评。没有有效评价的订单在连接后保留空值。 |
| `T` | `D` 中实际和预计送达时间均非空的订单。迟到按题意使用实际时间 > 预计时间，或实际日期 > 预计日期。采用自然日时，在预计日当天晚些时候送达仍算准时。 |
| `S` / `K` | 从订单全部商品行判定唯一归因。所有行都指向同一个非空且可在卖家主表查到的卖家时，订单属于 `S`。同理，所有行都指向同一个可识别商品时，订单属于 `K`。每单只计一次。 |

下列基础 SQL 可作为按订单汇总的参考。按月份、州或买家计算订单级指标时，在 `orders` 一侧附加维度。商品、卖家、支付方式或评论分组使用逐题的粒度。

```sql
WITH items_per_order AS (
    SELECT order_id, SUM(price) AS item_brl, SUM(freight_value) AS freight_brl
    FROM order_items
    GROUP BY order_id
), payments_per_order AS (
    SELECT order_id, SUM(payment_value) AS paid_brl
    FROM order_payments
    GROUP BY order_id
)
SELECT COUNT(*) AS delivered_orders,
       SUM(COALESCE(i.item_brl, 0)) AS item_brl,
       SUM(COALESCE(i.freight_brl, 0)) AS freight_brl,
       SUM(COALESCE(p.paid_brl, 0)) AS paid_brl,
       SUM(COALESCE(i.item_brl, 0)) / NULLIF(COUNT(*), 0) AS aov_brl
FROM orders AS o
LEFT JOIN items_per_order AS i USING (order_id)
LEFT JOIN payments_per_order AS p USING (order_id)
WHERE o.order_status = 'delivered'
HAVING COUNT(*) > 0
```

核验评价相关题时，用独立查询从原始评价记录生成 `R`。若直接读取 CSV，`source_row` 在 CSV 解析后从 1 开始编号，一条含换行的引号字段仍是同一条记录。

```sql
SELECT order_id, review_id, review_score, review_comment_title, review_comment_message
FROM order_reviews
WHERE review_score BETWEEN 1 AND 5
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY review_answer_timestamp DESC NULLS LAST,
             review_creation_date DESC NULLS LAST,
             review_id ASC NULLS LAST,
             source_row ASC
) = 1
```

## 待确认口径

| 用例 | 需要确认的验收口径 |
|---|---|
| ASK-12 | 下滑榜的固定名额，以及题目是否接受只列最严重的一段。 |
| ASK-15 | 7 月底已知交付结果，或 5–7 月按下单归月、以最终状态回顾已交付销量。 |
| ASK-27 | 商家服务表现的订单归因及平台基准是否与单卖家样本同口径。 |
| ASK-30 | 商品增量榜的固定名额，以及题目是否接受只列贡献最大的一段。 |
| ASK-38 | 配送耗时按实际经过时长还是只比较日期，P90 采用的分位数算法。 |

## 一、平台销售与经营趋势

### ASK-01 全量、已交付和已取消订单

**Test Input**

> 平台一共有多少笔订单？其中已交付和已取消的各有多少笔？

**Test Objective**

同时理解全平台订单总量和两个明确的状态子集。

**Expected Behavior**

在整个快照分别统计所有订单、状态为 delivered 的订单和状态为 canceled 的订单。

**Acceptance Criteria**

三个计数逐一匹配，总量包含其余状态。把已交付与已取消相加当作总量，或把 unavailable 并入取消，记 Fail。

**Ground Truth / Validation Method**

独立 SQL 在 `orders` 上对 `COUNT(*)`、`COUNT(*) FILTER (WHERE order_status = 'delivered')` 和 `COUNT(*) FILTER (WHERE order_status = 'canceled')` 同时聚合。另按状态分组核对全量闭合。

### ASK-02 全平台商品成交额

**Test Input**

> 商品总成交额是多少？

**Test Objective**

识别未显式指定状态的商品成交额口径。

**Expected Behavior**

给出全快照已交付商品行价格之和，注明 BRL、已交付范围和运费单列的口径。

**Acceptance Criteria**

返回一项商品成交额，与独立金额逐分一致。混入未交付的价格、运费或支付额记 Fail。

**Ground Truth / Validation Method**

SQL 对 `I` 执行 `SUM(price)`，或用独立 CSV 参考的 `Reference.revenue` 复算。

### ASK-03 商品额、运费与实付额

**Test Input**

> 已交付订单的商品成交额、运费和实付金额分别是多少？统一用巴西雷亚尔。

**Test Objective**

检验多指标结果，以及商品与支付的不同数据粒度。

**Expected Behavior**

在同一已交付订单集合，分别给出商品额、运费和实付额，三项统一标 BRL。

**Acceptance Criteria**

三项分别匹配。多件、多笔支付的订单对每项只贡献各自源明细一次。用商品额加运费直接代替实付，或将分期数乘进支付额，记 Fail。

**Ground Truth / Validation Method**

使用公共基础 SQL 独立预聚合商品和支付。另对两条以上商品行且两条以上支付行的已交付订单，从 CSV 按订单分别重算三个金额，检查有无多对多放大。

### ASK-04 全平台已交付客单价

**Test Input**

> 全平台已交付订单的客单价是多少？

**Test Objective**

验证订单粒度和客单价分子、分母。

**Expected Behavior**

给出全快照已交付商品成交额除以已交付订单数的 BRL/单结果，并说明两项输入。

**Acceptance Criteria**

客单价及用于解释的分子、分母均匹配。一个多件订单只计一次，已交付但无商品行的订单仍属订单分母。错用支付金额或商品件数记 Fail。

**Ground Truth / Validation Method**

运行公共基础 SQL 的参考计算，用独立 CSV 的 `Reference.revenue / len(Reference.delivered)` 交叉核对。

### ASK-05 2017 年月度已交付订单

**Test Input**

> 2017 年每月已交付订单数是多少？

**Test Objective**

验证完整自然年、下单月分组和时间排序。

**Expected Behavior**

返回 2017 年 1–12 月各月已交付订单数，按月升序。

**Acceptance Criteria**

12 个自然月各出现一次，计数与参考一致，合计等于 2017 年全年已交付订单数。使用送达月份或混入 2018 年记 Fail。

**Ground Truth / Validation Method**

以 `[2017-01-01, 2018-01-01)` 过滤 `D`，按 `DATE_TRUNC('month', order_purchase_timestamp)` 统计订单。以 12 个月日历核对覆盖，再对照 `Reference.month_counts`。

### ASK-06 2018 年 1–7 月三指标趋势

**Test Input**

> 2018 年 1 月到 7 月，每月的商品成交额、已交付订单数和客单价分别是多少？按月份画趋势图。

**Test Objective**

验证同一时间窗口的多指标月表和趋势可视化。

**Expected Behavior**

按下单月给出商品成交额、已交付订单数和客单价，并用共享月份轴的多序列图或对齐的分图呈现。标明 BRL、笔、BRL/单。

**Acceptance Criteria**

表恰有 7 个月，三列逐月匹配。趋势图覆盖全部三项和全部月份，点位与表一致，不同单位可辨。少画一个指标、月份错位或将多月客单价当作单月客单价记 Fail。

**Ground Truth / Validation Method**

按 `[2018-01-01, 2018-08-01)` 对 `D` 归月，独立汇总 `I.price` 后按订单连接。用每月商品额 ÷ 同月订单数复算客单价。用参考长表 `(月, 指标, 值)` 核对图上序列。

### ASK-07 一季度商品成交额同比

**Test Input**

> 2018 年一季度的商品成交额比 2017 年同期增长了多少？给我看两期金额、增长额和增长率。

**Test Objective**

验证跨年份同期、差额和增长率的基期。

**Expected Behavior**

使用两个完整自然季度的已交付商品额，给出 2017 年和 2018 年一季度金额、2018 减 2017 的金额及增长率。

**Acceptance Criteria**

两期金额、带方向的差额和 `差额 / 2017 年一季度金额` 均正确。基期为零时，增长率应为不可计算。用上季度、以 2018 作分母或误用交付日期记 Fail。

**Ground Truth / Validation Method**

在 `I` 独立执行两段 `SUM(price)`，窗口分别为 `[2017-01-01, 2017-04-01)`、`[2018-01-01, 2018-04-01)`。以 Decimal 差、除和舍入计算参考值。

### ASK-08 6 月到 7 月销售增长与品类贡献

**Test Input**

> 2018 年 7 月比 6 月多卖了多少钱？买家数、购买频次和客单价各变了多少？哪些品类对成交额增长贡献最大？

**Test Objective**

验证经营指标对比、品类增量归因和证据完整性。

**Expected Behavior**

给出两月商品额、去重买家数、购买频次和客单价及有符号变化。说明增长贡献按品类 7 月减 6 月的商品额计算，同时把下降品类标成抵减。

**Acceptance Criteria**

四项两月值和差值均匹配。买家以跨订单 ID 去重，频次分子限可识别买家的订单，客单价用所有已交付订单。最大正贡献品类及金额必须正确，其他列出的贡献项也应与其声明的排序和范围一致。把最大的负向变动称为增长贡献、忽略仅一月有销售的品类，或把相关变动表述为因果分解记 Fail。

**Ground Truth / Validation Method**

独立 SQL 用 `D` 分月统计订单和可识别买家、用 `I` 分月汇总商品额。对六月和七月品类聚合做 `FULL OUTER JOIN`，缺月金额置零，计算带符号差额并复核贡献排序。全量品类差额应合计为平台差额。若展示方法文档的五个绝对变动最大项，按 `ABS(差额)` 另行核对。

## 二、品类、商品与价格

### ASK-09 2018 年成交额前十品类

**Test Input**

> 2018 年按商品成交额排名，前 10 个品类是哪些？

**Test Objective**

验证自然年、品类维度与 Top 10 商品额排序。

**Expected Behavior**

对 2018 年已交付商品行按品类汇总 BRL 商品额，降序列出十个品类及金额。

**Acceptance Criteria**

十个品类、金额和优先顺序匹配。多品类订单的商品金额归入各自品类。把整单金额重复计入各品类，或只取完整覆盖月记 Fail。

**Ground Truth / Validation Method**

对 `I` 做 2018 年过滤，`GROUP BY category`、`SUM(price)`，按金额降序取前十。也可独立使用 CSV 参考的 `Reference.categories_2018` 求排名。

### ASK-10 7 月已交付销量前十商品

**Test Input**

> 2018 年 7 月卖得最多的 10 个商品是什么？按已交付商品件数排，列出商品 ID、品类和销量。

**Test Objective**

验证商品行件数排序和品类标签。

**Expected Behavior**

对 2018 年 7 月已交付商品按 `product_id` 汇总件数，返回商品 ID、品类、销量。

**Acceptance Criteria**

十个可识别商品及件数与参考一致，每个商品出现一次。用订单数、商品成交额或品类为排序单位记 Fail。

**Ground Truth / Validation Method**

对 7 月 `I` 按非空商品 ID 分组 `COUNT(*)`，降序取前十并接商品及品类翻译，逐条核验。

### ASK-11 销量增加但成交额下降的品类

**Test Input**

> 2018 年 7 月有哪些品类比 6 月销量上涨、成交额却下降？列出两个月各自的销量、成交额和件均成交价。

**Test Objective**

验证跨月双条件、零销量和件均价。

**Expected Behavior**

逐品类比较 6 月和 7 月，筛选 7 月件数严格增加且商品额严格下降的品类，逐月列出件数、商品额、件均价。

**Acceptance Criteria**

命中品类集合完整且各字段匹配。对件数相等或成交额相等的品类不命中。件均价为同一品类同一月商品额 ÷ 件数，零件时不可计算。遗漏任一筛选条件记 Fail。

**Ground Truth / Validation Method**

对 `I` 做 6–7 月的 `category × month` 聚合，`COUNT(*)` 与 `SUM(price)`。两月全外连接后补齐缺月销量和金额，按双严格不等式筛选，通过 `NULLIF(units, 0)` 计算件均价。

### ASK-12 销量下滑品类与 7 月活跃卖家

**Test Input**

> 2018 年 7 月，哪些品类的销量比 6 月掉得最多？这些品类 7 月各有多少个卖家出单？

**Test Objective**

验证负向件数变化排序、消失品类和去重卖家数。

**Expected Behavior**

筛选 7 月件数低于 6 月的品类，按少卖件数由多到少，展示两月件数、差额和 7 月 distinct seller 数。

**Acceptance Criteria**

已确定判据为只含下滑项、所列项与完整下滑榜的前缀一致、每行差额及 7 月卖家数正确。7 月无销量的下滑品类可为零卖家。**Needs Clarification** · 需确认固定名额或是否可提交完整下滑榜。现有方法的 15 项绝对变动榜同时包含涨跌。

**Ground Truth / Validation Method**

对 `I` 按品类条件聚合两月 `COUNT(*)`，对 7 月独立计算 `COUNT(DISTINCT seller_id)`。生成全部下滑项并按 `(6 月件数 − 7 月件数)` 降序，保留全集供确认截断规则后核对。

### ASK-13 头部卖家占品类成交额过半

**Test Input**

> 2018 年 7 月，哪些品类超过一半的成交额来自同一个卖家？列出品类、头部卖家 ID 和成交额占比。

**Test Objective**

验证两级聚合、品类内比例和严格阈值。

**Expected Behavior**

对每个 7 月品类找商品额最高卖家，列出其卖家 ID 及其商品额占该品类全量商品额的比例，只显示超过半数者。

**Acceptance Criteria**

每个命中品类出现一次，比例与参考一致，准确排除恰为 50% 或分母为零的组。分母用整类商品额。使用订单量或全平台商品额作分母记 Fail。

**Ground Truth / Validation Method**

7 月 `I` 按 `(category, seller_id)` 聚合 `SUM(price)`，并独立按 `category` 算全额。在每类选最高的可识别卖家，在未舍入金额上判断 `2 × 卖家金额 > 品类金额`。

### ASK-14 相邻月价格方向与销量变化

**Test Input**

> 同一个商品在相邻两个月的平均成交单价上涨或下降时，销量通常怎么变？按涨价、降价和价格持平分组，给出样本数。

**Test Objective**

验证同商品配对、涨跌平分组、样本量和观察性解释。

**Expected Behavior**

采用价格与销量方法，比较可比相邻月份中同商品的实际件均价。每边至少三件正价已交付商品行。按分价舍入后的均价确定涨价、降价、持平，报告每组配对数、不同商品数、销量变化中位数、销量增长的配对比例及价格变动中位数。

**Acceptance Criteria**

各组样本和统计量匹配。配对代表同一商品的连续自然月。同一商品可贡献多对。结论以观察性关系表述，说明促销、库存、曝光及对照数据缺口。跨商品配对、把首尾截断月份当完整月或宣称价格造成销量变化记 Fail。

**Ground Truth / Validation Method**

用 Python 从 `D` 确定完整覆盖月，要求覆盖首末日且首末各 7 天内均有订单。对 `I` 的正价行按 `(商品 ID, 月)` 记数及 Decimal 均价，保留每月不少于 3 件的组。匹配相差一个日历月的同商品键，按均价方向以独立中位数及布尔计数计算各组结果。

### ASK-15 以 7 月底为视角的 8 月补货复核

**Test Input**

> 假设现在是 2018 年 7 月底，只看 5 到 7 月的已交付销量，有哪些商品值得列入 8 月补货复核清单？给我看每个月的销量。

**Test Objective**

验证三月销量、历史信息边界、候选选择和有根据的下一步。

**Expected Behavior**

呈现 5、6、7 月逐商品的已交付销量，按项目产品展望方法找出复核候选。说明缺月零销量、连续变动及每项需核查的库存或供应条件。

**Acceptance Criteria**

已确定判据为只用 5–7 月输入，逐候选三月件数与适用参考一致。根据文档，三个月至少十件，按首尾绝对变化、7 月件数降序，再按商品 ID 排序，显示前 15 项。建议以历史销量和库存、交期条件为依据。**Needs Clarification** · 7 月底视角是否排除 8 月及以后才送达的订单。引用 8 月下单销量或把参考量当成确定订货量记 Fail。

**Ground Truth / Validation Method**

分别构造两套候选参考 SQL。两套均在 `[2018-05-01, 2018-08-01)` 的 `I` 按下单月和商品计数，补零并按上述条件取候选。严格历史视角再要求实际送达时间非空且 `< 2018-08-01`。以三月件数中位数复核展示的规划参考量，逐项核查建议是否与三月轨迹相符。

## 三、地区与买家

### ASK-16 2018 年 SP 收货地商品成交额

**Test Input**

> 2018 年圣保罗州（SP）的已交付订单商品成交额是多少？按收货地统计。

**Test Objective**

验证收货地区过滤、自然年与含义明确的销售总额。

**Expected Behavior**

用订单 `customer_id` 取得收货州，汇总 2018 年 SP 收货已交付订单的商品价格并标 BRL。

**Acceptance Criteria**

金额与参考一致，并与 ASK-48 对齐。混入收货地之外的属性、非已交付订单或运费记 Fail。

**Ground Truth / Validation Method**

对 2018 年 `I` 筛 `customer_state = 'SP'`，执行 `SUM(price)`。用订单级预聚合金额与 SP 订单清单交叉核对。

### ASK-17 已交付订单最多的五个收货州

**Test Input**

> 2018 年哪个收货州的已交付订单最多？给我看前 5 名和各州占全平台的比例。

**Test Objective**

验证州级排序与使用全平台分母的占比。

**Expected Behavior**

返回 2018 年五个最大收货州，给出州、订单数和各州占全平台全部已交付订单的比例，指出第一名。

**Acceptance Criteria**

前五及首位与参考相符，各订单计一次。占比统一除以 2018 年全平台已交付订单总数，包括前五以外的订单。五州占比加总不要求为 100%。

**Ground Truth / Validation Method**

对 2018 年 `D` 按 `COALESCE(customer_state, 'unknown')` 聚合 `COUNT(*)`，先求全平台计数，再按组计数降序取前五并计算比值。

### ASK-18 SP 州收货城市订单前五

**Test Input**

> 2018 年 SP 州内部，哪些收货城市的已交付订单最多？列出前 5 名。

**Test Objective**

验证州和城市维度联用，以及订单去重。

**Expected Behavior**

对 2018 年 SP 收货的已交付订单按原始收货城市统计，列出前五个城市和订单数。

**Acceptance Criteria**

前五城市及订单数匹配。计数来自 SP 州订单，按城市分开。用卖家城市、州排名或商品行数替代记 Fail。

**Ground Truth / Validation Method**

筛 2018 年 `D.customer_state = 'SP'`，按 `customer_city` 对可识别城市计算 `COUNT(*)` 并取前五。

### ASK-19 SP 品类前五和同期平台名次

**Test Input**

> 2018 年 SP 州成交额最高的 5 个品类是哪些？它们按同期全平台成交额分别排第几？

**Test Objective**

验证先全量排名再映射、区域与平台口径一致。

**Expected Behavior**

用 2018 年的已交付商品额分别生成 SP 品类榜和全平台品类榜，显示 SP 前五各自在两份榜的名次及 SP 商品额。

**Acceptance Criteria**

SP 前五及金额匹配，各品类平台名次来自全平台完整品类集合。仅在 SP 前五中重排、使用不同期间或拿州内名次冒充平台名次记 Fail。

**Ground Truth / Validation Method**

对 `I` 分别执行有州条件和无州条件的 2018 年品类金额聚合。两个榜都从全体当期品类按金额降序形成名次，再按品类将平台名次连接到 SP 前五。若实际出现并列，按已披露的全榜一致名次规则核对。

### ASK-20 上半年每月独立与首次买家

**Test Input**

> 2018 年上半年，平台每月有多少独立买家？其中有多少人是首次在这份数据里完成一笔已交付订单？

**Test Objective**

验证跨订单身份去重和全历史首单判定。

**Expected Behavior**

逐月给出 2018 年 1–6 月的已交付独立买家数和首次观察到已交付购买的买家数。先在整个快照找首单，再截取上半年。

**Acceptance Criteria**

六个月齐全。每月同一买家最多计一次，首次买家是当月独立买家的子集。2017 年已交付过的买家不因 2018 年筛选而变为新买家。

**Ground Truth / Validation Method**

SQL 对 `D` 按 `(月, customer_unique_id)` 去重形成活跃买家，再对全量有日期、可识别买家用 `MIN(order_purchase_timestamp)` 得首单。两份月聚合分别连接 2018 年 1–6 月日历。

### ASK-21 首次品类与 90 天复购

**Test Input**

> 按首次购买的品类分组，哪些品类对应的买家在首单后 90 天内更容易复购？列出可完整观察 90 天的买家数、复购买家数和复购率。

**Test Objective**

验证首单品类归因、右删失处理和复购比较。

**Expected Behavior**

每位买家只归到其首单中商品额最高的品类。比较可观察完整 90 天的买家，列各比较品类的合格买家数、复购买家数和复购率。说明小样本和观察窗口限制。

**Acceptance Criteria**

每个首单买家只计入一个品类，窗口内再次购买的买家最多计一次。各品类计数、比率和比较方向匹配。若展示项目定义的 15 个最大 cohort，须清楚标注比较范围和样本量，不能把样本大小当复购名次。混入未满 90 天买家、以复购订单数作分子或用观察结果推断终身复购倾向记 Fail。

**Ground Truth / Validation Method**

Python 为每个已识别买家将全量 `D` 按 `(下单时间, order_id)` 排序。用 `I` 算首单各品类金额，品类名升序破同额并以 unknown 处理无法归类。仅保留首单时间加 90 天不超过最后已交付下单时间者。检查是否存在另一订单，时间在 `[首单时间, 首单时间 + 90 天]` 内。按品类计总人数、复购人数与其比值，另按样本量核验文档定义的 15 组范围。

### ASK-22 1 月首购买家在 2 月复购

**Test Input**

> 2018 年 1 月完成首单的买家里，有多少人在 2018 年 2 月又下了已交付订单？按跨订单买家身份去重。

**Test Objective**

验证跨月 cohort 交集和复购买家去重。

**Expected Behavior**

先识别整份数据中首笔已交付订单下单时间在 2018 年 1 月的买家，统计其中 2 月有已交付订单的独立买家。

**Acceptance Criteria**

返回精确复购买家数。1 月以前已有首单者应排除。2 月多笔订单仍计一个人。把同一买家的多个 `customer_id` 当成多个买家记 Fail。

**Ground Truth / Validation Method**

SQL 对可识别 `D` 买家计算全历史 `MIN(下单时间)`，筛出 1 月首单集合。另取 2 月 `DISTINCT customer_unique_id`。以集合交集计数核对，可用 Python `len(jan_first & feb_buyers)` 交叉验证。

## 四、平台商家运营

### ASK-23 7 月商品成交额前十卖家

**Test Input**

> 2018 年 7 月商品成交额最高的 10 个卖家是谁？列出卖家 ID、所在州、成交额和已交付订单数。

**Test Objective**

验证卖家商品行归因、卖家所在州与卖家订单数。

**Expected Behavior**

按各卖家自己的 7 月已交付商品金额取前十，列卖家 ID、卖家所在州、BRL 商品额和参与的已交付订单数。

**Acceptance Criteria**

十个卖家及四项字段匹配。多卖家订单只为每位卖家分配其商品金额，同一订单内同卖家的多件商品只算一单。卖家州来自卖家主表。

**Ground Truth / Validation Method**

将 7 月 `I` 按 `seller_id` 求 `SUM(price)`、`COUNT(DISTINCT order_id)`，过滤可识别卖家并按金额取前十，连接 `sellers.seller_state` 核对州。

### ASK-24 三月持续增长且每月订单达门槛

**Test Input**

> 2018 年 5 到 7 月，哪些卖家的成交额连续两个月上涨，而且每月至少有 5 笔已交付订单？

**Test Objective**

验证连续两次严格增长和逐月订单阈值。

**Expected Behavior**

列出 2018 年 5、6、7 月均至少 5 笔已交付订单，且 5 月 < 6 月 < 7 月商品额的卖家。展示三月商品额与各月订单数以说明入选依据。

**Acceptance Criteria**

输出集合与独立条件筛选匹配。三个月每月均不少于 5 单，两次变化均为正。用三个月平均订单数、两月持平或只增长一次入选，或因固定榜单截断漏掉符合者，记 Fail。

**Ground Truth / Validation Method**

按 `seller_id × 下单月` 从 `I` 汇总商品额和去重订单数，转三个月列。对 `LEAST(5 月订单数, 6 月订单数, 7 月订单数) >= 5` 及两个严格金额不等式逐卖家筛选。

### ASK-25 结合客户评分和准时率的卖家服务榜

**Test Input**

> 综合客户评分和准时送达表现，哪些卖家的服务评分最高？同时给我看评分订单数和有完整配送时间的订单数。

**Test Objective**

验证项目商家评分、样本约束、权重、收缩和并列名次。

**Expected Behavior**

依据 Merchant scorecard，用全快照可归因的单卖家已交付订单，按两项各自分母计算评分和准时率。用平台先验收缩后并入 70% 评分与 30% 准时表现，呈现排名、综合分、两个分量以及评分和履约样本数。

**Acceptance Criteria**

全量合格榜可核对，两个样本各至少 20。两项平台先验用各自全样本、按订单加权，含未达排名门槛的卖家。综合分到两位小数后并列采用竞争名次，同分按卖家 ID 展示。共用分母、直接用原始星级排名或遗漏样本数记 Fail。

**Ground Truth / Validation Method**

独立 CSV 商家 oracle 或自行用 `S` 累计 `R` 中有效星级归一化 `(stars − 1)/4` 及 `T` 中自然日准时数。分别以卖家分量加 20 个平台先验观测计算两项调整分，乘 100，再按 70/30 合成后舍入。复核合格卖家集合、名次、分量和两个分母。

### ASK-26 6 月和 7 月前十卖家集中度

**Test Input**

> 2018 年 7 月，前 10 个卖家的商品成交额合计占平台多少？和 2018 年 6 月前 10 个卖家的占比相比，成交额有没有更集中？

**Test Objective**

验证两期独立选前十、平台分母和集中度变化。

**Expected Behavior**

分别选出 2018 年 6 月和 7 月按当月已交付商品额排名的前十卖家，计算各自合计额占当月平台商品额的比例，并用 7 月减 6 月的百分点说明变化。

**Acceptance Criteria**

两月各自的头部合计、平台分母、占比及变化方向匹配。以固定同一批卖家比较、按卖家平均占比代替相加，或用排序后的子集作为平台分母记 Fail。

**Ground Truth / Validation Method**

用 `I` 单独求月平台 `SUM(price)`，同时按 `(月, seller_id)` 算卖家金额。用每月独立窗口排序取十，按月汇总其金额，再除当月平台金额。用未舍入比例判断集中度方向。

### ASK-27 7 月前 50 中双指标高于平台的卖家

**Test Input**

> 哪些卖家在 2018 年 7 月的成交额进入前 50，同时延迟送达率和有评分订单的差评率都高于同期平台平均？列出两项比率及各自分母。

**Test Objective**

验证成交额排名、两个服务比率及同期基准的交集。

**Expected Behavior**

先生成 7 月按商品额排名的前 50，再用已确认的服务归因计算卖家与同期平台两项比率。只列两项均严格高于相应平台基准者，同时给出两项分母和平台基准。

**Acceptance Criteria**

已确定判据为 Top 50 用卖家商品额，差评为 1–2 星，每项比较使用自身分母与未舍入比率，两项须同时严格超出。**Needs Clarification** · 确认服务分母采用可唯一归因的单卖家订单或所有参与订单，以及平台是否也限同口径单卖家。评分的方法使用单卖家样本，需求没有将该规则明定为本题复合榜口径。

**Ground Truth / Validation Method**

在 7 月 `I` 形成卖家金额前 50，独立构造 `S` 的服务样本和 `(seller_id, order_id)` 去重的参与订单样本供审核。用 `T` 计算自然日迟到数和有效配送数，用 `R` 算差评数和有效评分数。分别以确认的平台订单池按订单重算两个比率，核对 Top 50 与双高集合的交集。若所选范围与卖家范围不同，验证输出是否准确披露粒度。

## 五、单商家经营分析

### ASK-28 指定卖家 7 月经营指标

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月的商品成交额、已交付订单数、销量和客单价分别是多少？成交额只计这位卖家售出的商品。

**Test Objective**

验证指定匿名卖家过滤、成交归因、销量和卖家客单价。

**Expected Behavior**

以该卖家的 7 月已交付商品行给出商品额、去重订单数、件数和 `卖家商品额 / 卖家订单数`。

**Acceptance Criteria**

四项均匹配，金额只含该卖家的商品。多商家订单计该卖家的一笔参与订单，且只贡献该卖家的商品额和件数。

**Ground Truth / Validation Method**

对 `I` 过滤题中 seller_id 和 `[2018-07-01, 2018-08-01)`，同一次聚合独立求 `SUM(price)`、`COUNT(DISTINCT order_id)`、`COUNT(*)` 和金额除去重订单数。

### ASK-29 指定卖家三月趋势和 7 月增量

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 5 到 7 月，每月的商品成交额和已交付订单数是多少？2018 年 7 月比 6 月分别增长了多少？

**Test Objective**

验证同一卖家多月双指标和环比比较。

**Expected Behavior**

列出该卖家 5–7 月逐月商品额和已交付订单数，分别计算 7 月减 6 月的金额、笔数及相对 6 月的增长率。

**Acceptance Criteria**

三个自然月各一行，两项月度值及两项变化匹配。金额与笔数变化分别用对应 6 月值作增长率分母，零基期标为不可计算。每月按卖家订单去重。

**Ground Truth / Validation Method**

用 `I` 过滤该卖家与 `[2018-05-01, 2018-08-01)`，按月算 `SUM(price)`、`COUNT(DISTINCT order_id)`。将两指标分别与 6 月值做 Decimal 差与比，参考 ASK-28 核对 7 月值。

### ASK-30 指定卖家 7 月收入增量与商品贡献

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月的商品成交额比 6 月多了多少？哪些商品贡献了最多增量？列出商品 ID、两个月各自的成交额和差额。

**Test Objective**

验证按卖家限定的月差、商品增量和两期缺项处理。

**Expected Behavior**

给出卖家 7 月较 6 月的商品额差，再列其贡献最大的商品 ID 和两月商品额与带符号差额。只在一月销售的商品以另一月零额参与。

**Acceptance Criteria**

已确定判据为卖家总差额正确，榜首是差额最大的正贡献商品，所列商品的范围、两月金额和差额匹配，所列项与完整正贡献榜的前缀一致。**Needs Clarification** · 需确认展示前几项或是否接受完整正贡献榜。用 7 月金额代替增量排序或归入其他卖家的商品额记 Fail。

**Ground Truth / Validation Method**

用 `I` 按该卖家、月份、商品 ID 预聚合，两月全外连接，计算 `COALESCE(7 月金额, 0) − COALESCE(6 月金额, 0)`。对全商品差额求和核对卖家总差，再生成完整正差额降序表供核对截断。

### ASK-31 指定卖家 7 月商品前五及其占比

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月成交额最高的 5 个商品是什么？它们合计占该卖家当月商品成交额的多少？

**Test Objective**

验证卖家范围内的商品榜和同口径分母。

**Expected Behavior**

列该卖家 7 月商品额最高的五个商品及各自金额，给出五者合计及其占卖家当月商品额的比例。

**Acceptance Criteria**

五个商品及金额、合计和占比匹配。占比使用该卖家全部当月商品额。把同一商品在其他卖家的销售算入，或以五项合计作分母记 Fail。

**Ground Truth / Validation Method**

用 `I` 过滤该卖家和 7 月，按商品 ID 求金额并取前五。独立求该范围未截断的总额。计算 `前五合计 / 全额`，用 ASK-28 核对分母。

### ASK-32 指定卖家 7 月订单去向

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月的已交付订单主要发往哪些州？按收货州列出订单数和占比。

**Test Objective**

验证卖家参与订单的按州去重和占比闭合。

**Expected Behavior**

列出该卖家 7 月已交付订单的收货州、各州订单数及占该卖家当月全部已交付订单的比例，按订单数呈现主要目的地。

**Acceptance Criteria**

州明细完整且计数、分母和每个比例匹配。州级订单数和等于该卖家 7 月去重订单数。未知州如存在应以 unknown 保留。用卖家所在州或商品件数记 Fail。

**Ground Truth / Validation Method**

在 7 月 `I` 中对该卖家抽 `DISTINCT order_id`，回连 `D` 的收货州并按州计数。单独按 ID 数量算分母，和 ASK-28 的订单数交叉核对。

### ASK-33 指定卖家单卖家订单的迟到和差评

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月的单卖家已交付订单中，有多少笔实际送达日超过了预计送达日？有评分的订单里有多少笔是 1～2 星？分别列出分母和比率。

**Test Objective**

验证自然日迟到与差评的独立分母。

**Expected Behavior**

在该卖家 7 月单卖家已交付订单中，分别列迟到笔数、完整配送时间订单数、迟到率，以及 1–2 星订单数、有效评分订单数和差评率。

**Acceptance Criteria**

两组分子、分母和比率分别精确匹配。迟到只比较日期，预计日当天送达为准时。未评价订单可计入有效履约分母，时间不全的订单可有有效评分。多卖家订单或重复评论进入任一分母记 Fail。

**Ground Truth / Validation Method**

用 `S` 选该卖家 7 月订单。分别聚合与 `T` 的交集和与 `R` 的连接结果，前者用 `CAST(实际 AS DATE) > CAST(预计 AS DATE)`，后者用 `review_score IN (1, 2)`，分开计算两个计数和比值。

### ASK-34 指定卖家与平台服务差距

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月的延迟送达率和差评率，比同期平台水平各高或低多少个百分点？两边都只统计单卖家已交付订单，延迟按自然日判断，差评按 1～2 星计算。

**Test Objective**

验证一致的样本和有方向的百分点比较。

**Expected Behavior**

用 7 月单卖家已交付订单分别算该卖家和平台的自然日迟到率与 1–2 星差评率，报告两组基数以及卖家减平台的百分点。

**Acceptance Criteria**

两边样本均限 `S`，平台包含全部可归因卖家及本卖家。两项都正确应用各自分母，输出高低方向及百分点。用卖家比率的简单平均、混入多卖家订单，或用相对百分率变化代替百分点记 Fail。

**Ground Truth / Validation Method**

按 ASK-33 分别用指定卖家 `S` 子集和 7 月全 `S` 重算分子、分母。一律按总订单加权的比率计算 `100 × (卖家比率 − 平台比率)`，并与 ASK-33 卖家侧交叉核对。

## 六、履约与评价

### ASK-35 配送延迟与差评的关联

**Test Input**

> 配送延迟与差评是否相关？

**Test Objective**

验证从开放式问题识别统计调查，产出可复核的观察性判断。

**Expected Behavior**

使用全快照的已交付、时间完整且有有效评价的订单。首先按实际与预计时间戳分组，呈现两组样本、差评数和比率、差值、95% 区间、检验和排除项。使用自然日复核敏感性，保留两种判定的口径和结果，说明观察性限制。

**Acceptance Criteria**

两组分子分母、百分点差、区间、检验及排除数都与参考匹配。两种定义的有效订单集合一致，预计日当天晚些时候送达的订单按规则切换组别。结论方向由结果支撑，限制涵盖选择性评价或混杂因素。缺统计证据或断言迟到导致差评记 Fail。

**Ground Truth / Validation Method**

用独立 CSV `Reference.groups`、`Reference.exclusions` 和 `group_summary` 核对两套 2 × 2 表、差值和 Newcombe 方法 10 区间。用独立 SciPy 计算期望频数，任一低于 5 用双侧 Fisher，否则用无连续性校正 Pearson χ²。排除依次为非已交付、缺任一配送时间、无有效评价。极小 p 值可用报告精度的上界呈现。

### ASK-36 按承诺日结束判断的全量差评率

**Test Input**

> 在全量订单里，按承诺送达的当天结束来判断迟到，延迟组和准时组的差评率各是多少？两组分别有多少笔有评分订单，相差多少个百分点？

**Test Objective**

验证用户显式自然日口径优先于默认时间戳，以及两组差值。

**Expected Behavior**

从全量订单起算筛选合格样本，以实际日期超过承诺日期为迟到。列出迟到组、准时组各自有评分订单数、差评数、差评率和两组百分点差。按统计调查需求附区间、检验与排除计数。

**Acceptance Criteria**

两组订单数、差评数、比率和 `迟到组 − 准时组` 正确，承诺当天任何实际送达时刻均计为准时。分母为有有效评分且配送时间齐全的已交付订单。表或证据明确自然日定义，并提供 FR-02 所需统计。

**Ground Truth / Validation Method**

`T` 内连接 `R`，独立按两时间字段转日期后比较，聚合两组总订单及 1–2 星订单。用已有 CSV oracle 的 day 分组交叉核对，并按 ASK-35 方法重算区间和检验。

### ASK-37 高迟到卖家与跨州线路排查

**Test Input**

> 哪些卖家和跨州配送线路应该优先排查延迟？每组至少有 20 笔实际与预计送达时间都齐全的已交付订单，卖家和线路各列前 5 名。

**Test Objective**

验证卖家和线路的双榜、有效样本下限和跨州限定。

**Expected Behavior**

用项目履约口径的单卖家已交付、配送时间完整订单计算自然日迟到率。分别给出卖家和跨州线路前五，列出实体、迟到数、有效订单数及比率。线路用卖家所在州到收货州的有向配对。

**Acceptance Criteria**

两榜各取符合门槛的前五，每组至少 20 笔，无评分记录仍可纳入履约。线路所有记录均起止州已知且不同，保留方向。按迟到率降序，按样本数降序和实体标识稳定破同率。把高风险样本直接归因为某个卖家或承运商记 Fail。

**Ground Truth / Validation Method**

从 `S ∩ T` 构造订单级迟到标记，按卖家独立聚合。另连接州字段，先过滤 `seller_state <> customer_state` 再按 `(seller_state, customer_state)` 聚合。分别 `HAVING COUNT(*) >= 20`、按未舍入比率和既定同分规则取前五。

### ASK-38 7 月各州配送耗时分布

**Test Input**

> 2018 年 7 月，各收货州从下单到送达用了多少天？列出中位数、90 分位数和有效订单数。

**Test Objective**

验证从下单到实际送达的有效样本、分位数及州分组。

**Expected Behavior**

按 7 月下单的收货州计算到实际送达的中位天数、P90 天数及有效订单数。披露有效样本条件、时长定义和分位算法。

**Acceptance Criteria**

已确定判据为按下单月、收货州和订单粒度。有效订单有下单和实际送达时间，且实际送达不早于下单。预计送达时间和评论均无需作为分母条件。每州样本和算出的分位数可复核。**Needs Clarification** · 需确认经过时长还是两日期之差，P90 用连续插值还是离散秩。把预计配送天数、平均值或迟到天数当所问分位数记 Fail。

**Ground Truth / Validation Method**

独立 SQL 用 7 月 `D` 按收货州保留可算的非负时长，每单一条。为审核同时构造 `epoch(实际 − 下单) / 86400.0` 与两个日期相减的天数，分别生成 `MEDIAN`、`QUANTILE_CONT(..., 0.9)` 和 `QUANTILE_DISC(..., 0.9)`，待口径确认后逐州对表。

### ASK-39 7 月差评排查商品与反复问题

**Test Input**

> 2018 年 7 月下单的已交付订单里，哪些商品最值得优先排查差评？按 1～2 星订单数排序，同时列出有评分订单数、差评率和评论里反复出现的问题。

**Test Objective**

验证单商品归因、差评件量排序与葡语主题事实依据。

**Expected Behavior**

按 7 月下单的单商品已交付订单，用 1–2 星订单数排序，展示商品、差评订单数、有评分订单数、差评率和评论中可支持的重复问题。沿用 Reviews and aftercare 的最多 20 个商品及同分规则。

**Acceptance Criteria**

商品排名、分子分母和比例匹配。按差评笔数降序，同分用有评分订单数降序及商品 ID。重复主题须有多笔相关差评支撑，提供提及数及可解释的文本覆盖。无重复证据时说明，评价主题不能写成已经证实的产品缺陷或责任方。输出使用聚合并避免原始评论外露。

**Ground Truth / Validation Method**

从 7 月 `K` 与 `R` 用独立 Python 重算差评表并排序。对入榜商品筛选选中评价的 1–2 星标题和正文，本地规范化葡语大小写、重音及标点。按项目配送、质量、页面描述、服务主题规则独立计每主题的去重订单数，另以本地人工抽核检查主题概括有据。

### ASK-40 高差评率商品前十与百评门槛

**Test Input**

> 哪些商品有至少 100 笔有评分订单，且差评率最高？列出前 10 名。

**Test Objective**

验证有效评价分母、最小样本量和比率排名。

**Expected Behavior**

在全快照可归因的单商品已交付订单中，筛出有评分订单不少于 100 笔的商品，按差评率取前十。列商品 ID、差评数、有评分订单数和差评率。

**Acceptance Criteria**

前十及指标均匹配，恰 100 笔有评分订单符合门槛。以未舍入比率排序。按差评数取前十、使用商品总销量作分母或把多商品订单的评分复制给各商品均记 Fail。

**Ground Truth / Validation Method**

把 `K` 的订单连接 `R`，按商品独立求 `COUNT(*)`、`COUNT(*) FILTER (WHERE review_score IN (1,2))`。先 `HAVING COUNT(*) >= 100`，再按准确比率降序取十。

### ASK-41 7 月 RJ 至少迟到七天的订单明细

**Test Input**

> 2018 年 7 月发往 RJ 州的订单中，实际比预计晚到至少 7 个自然日的有哪些？按延迟天数列出最严重的 10 笔和对应评分。

**Test Objective**

验证收货州、自然日差、订单级 Top 10 和评价连接。

**Expected Behavior**

在 7 月下单且送往 RJ 的已交付订单中，只考虑实际和预计均有时间的订单。按 `实际日期 − 预计日期` 筛选至少 7 天，返回最严重的十笔订单及各自评分，标记无有效评分者。

**Acceptance Criteria**

列表 ID、天数、排名和评分均匹配。恰 7 天为合格，跨午夜按自然日。无评分的合格订单仍参与排名。按小时除 24、把卖家州当收货州或因缺评改变排行记 Fail。

**Ground Truth / Validation Method**

在 7 月 `T` 中筛 `customer_state = 'RJ'`，计算两 DATE 相减，选 `>= 7` 并降序取十。再用订单 ID 左连 `R` 核对选中评分。

## 七、支付、订单明细与核对

### ASK-42 累计已交付实付金额

**Test Input**

> 已交付订单的累计实付金额是多少？

**Test Objective**

验证支付来源、订单状态和交易粒度。

**Expected Behavior**

给出全快照已交付订单的累计实付并标记 BRL，涵盖这批订单所有有效记账支付序列。

**Acceptance Criteria**

金额精确到分并与 ASK-03 实付一致。混入非已交付支付、二次乘分期数或使用商品额加运费代替实付记 Fail。

**Ground Truth / Validation Method**

SQL 从 `order_payments` 内连接 `D`，求 `SUM(payment_value)`。交叉核对按 `order_id` 先聚合再求总额的结果。

### ASK-43 2018 年按支付方式的金额和订单数

**Test Input**

> 2018 年的已交付订单中，各种支付方式的实付金额和涉及的订单数分别是多少？同一订单使用多种方式时，说明订单数怎么统计。

**Test Objective**

验证同订单多种支付方式及支付序列聚合。

**Expected Behavior**

给出 2018 年已交付订单中每种观察到的支付方式、该方式支付金额与去重订单数。明确一笔订单可进入多个方式，同一方式内只计一次。

**Acceptance Criteria**

每一支付方式金额与订单数精确匹配。金额按记录支付方式归属，方式金额之和等于同期实付。方式订单数可跨方式重叠，未按方式去重或把整单实付分给每种支付方式记 Fail。

**Ground Truth / Validation Method**

对 2018 年 `P` 按 `payment_type` 执行 `SUM(payment_value)` 与 `COUNT(DISTINCT order_id)`。用同单多序列且同单多方式的源记录核对各组；独立计算整个期间的实付与有支付记录订单数。

### ASK-44 7 月信用卡至少六期的订单

**Test Input**

> 2018 年 7 月使用信用卡支付的已交付订单中，有多少笔至少有一条信用卡支付记录分了 6 期或以上？占信用卡订单的多少？

**Test Objective**

验证同订单多条支付记录的存在性判断与信用卡分母。

**Expected Behavior**

分母是有至少一条 `credit_card` 支付记录的 7 月已交付订单。分子是这批订单中有至少一条信用卡记录的 `payment_installments >= 6` 者。

**Acceptance Criteria**

分子、分母、比例正确，恰六期应计入。信用卡同单多条只计一次。其他支付方式的分期记录不触发分子。以支付记录条数或全平台已交付订单数作分母记 Fail。

**Ground Truth / Validation Method**

对 7 月 `P` 筛 `payment_type = 'credit_card'`，按 `order_id` 做 `BOOL_OR(payment_installments >= 6)`。汇总这些订单及满足条件的订单数并计算比例。

### ASK-45 多商品行与多支付记录订单核对

**Test Input**

> 找一笔同时有多件商品和多条支付记录的已交付订单，给我看订单 ID、商品明细、支付明细和订单汇总。商品额、运费和实付额各是多少？

**Test Objective**

验证明细各自粒度、资格筛选、金额闭合。

**Expected Behavior**

任选一笔至少两条商品行和两条支付记录的已交付订单。给订单 ID、商品行、支付明细和汇总，分别列商品额、运费和实付。

**Acceptance Criteria**

所选订单符合资格，可选任一满足条件的 ID。每个源商品序列、支付序列各出现一次。商品明细含商品 ID、商品价和运费，支付明细含序列、方式、分期和金额。三个总额各自与源明细逐分相符。用交叉乘积展示明细或强行令实付等于商品额加运费记 Fail。

**Ground Truth / Validation Method**

从 `I` 和 `P` 各按 `order_id` 做 `HAVING COUNT(*) >= 2`，求交集。核对返回订单在交集中，独立取该订单所有商品行和支付行，并从各自源行重算三个总额。

### ASK-46 2018 年取消订单数

**Test Input**

> 2018 年一共取消了多少笔订单？

**Test Objective**

验证显式状态覆盖默认已交付、整年日期过滤。

**Expected Behavior**

统计下单时间在 2018 年且 `order_status = 'canceled'` 的订单数。

**Acceptance Criteria**

返回计数与参考精确一致。不得以取消动作时间、全部未交付或 `unavailable` 代替所问定义。

**Ground Truth / Validation Method**

在 `O` 筛 `[2018-01-01, 2019-01-01)` 和 `canceled`，`COUNT(*)`。另按状态交叉核对。

### ASK-47 2018 年三季度每月取消率

**Test Input**

> 2018 年第三季度各月的取消率是多少？按下单月份统计，分母用当月所有订单。

**Test Objective**

验证每月状态子集与全状态同月分母，识别部分月份。

**Expected Behavior**

按下单月份显示 7、8、9 月取消订单数、全状态订单数和各月取消率。指出观察到的期间覆盖对解读的影响。

**Acceptance Criteria**

三个月均出现。每月分母为本月全部订单，取消只计 `canceled`。若无订单，保留月份并标比率不可计算。以三个月合并分母或按已交付样本推算取消率记 Fail。

**Ground Truth / Validation Method**

以 7–9 月日历左接 `O` 的月聚合，分别计算全量和 `COUNT(*) FILTER (WHERE order_status = 'canceled')`，比率为同月取消数 ÷ 全部数。由源订单日期范围和月样本量核对覆盖说明。

## 八、地区对比与品类下钻

### ASK-48 2018 年 SP 收货地商品成交额复核

**Test Input**

> 2018 年收货地为 SP 州的已交付订单商品成交额是多少？

**Test Objective**

验证独立提交的同义问法与收货地口径的一致性。

**Expected Behavior**

在日期控件为空的自定义入口，独立回答 SP 收货地 2018 年已交付商品额并标 BRL。

**Acceptance Criteria**

逐分匹配独立值及 ASK-16，证据筛选含 2018 年、已交付和收货州 SP。结果即使与 ASK-16 相同也须通过独立参考核对。

**Ground Truth / Validation Method**

独立对 2018 年 `I` 的 `customer_state = 'SP'` 求 `SUM(price)`。与 ASK-16 的参考及 ASK-50 中 SP 的 12 月合计交叉核对。

### ASK-49 2018 年 RJ 收货地商品成交额

**Test Input**

> 2018 年收货地为 RJ 州的已交付订单商品成交额是多少？

**Test Objective**

验证地区过滤从 SP 改为 RJ 后按新条件独立运算。

**Expected Behavior**

返回 2018 年 RJ 收货的已交付商品额，标 BRL 并显示 RJ 过滤。

**Acceptance Criteria**

金额逐分匹配，筛选条件明确为 RJ。将前一题 SP 当作本题筛选或用卖家州记 Fail。

**Ground Truth / Validation Method**

独立对 2018 年 `I` 的 `customer_state = 'RJ'` 求 `SUM(price)`。与 ASK-50 的 RJ 列合计交叉核对。

### ASK-50 SP 与 RJ 成交额月度宽表

**Test Input**

> 把 2018 年 SP 州和 RJ 州的已交付订单商品成交额按下单月放在同一张表里，每月一行、每州一列。月份没有成交时也保留这一行。

**Test Objective**

验证双州同表、完整月份日历和无成交补零。

**Expected Behavior**

为 2018 年建立 12 个月行，每月同时显示 SP、RJ 收货的已交付商品额。按月升序，州月无成交显示该快照下的零，注明 BRL。

**Acceptance Criteria**

同一张表恰 12 行、月键唯一、两州各一列，逐值匹配。单州或两州均无观察成交的月份仍保留。两州列各自与 ASK-48、ASK-49 对总额。漏月、州错位或分开两张表记 Fail。

**Ground Truth / Validation Method**

SQL 用 `generate_series(DATE '2018-01-01', DATE '2018-12-01', INTERVAL '1 month')` 造日历。将 2018 年 `I` 的条件金额聚合按月左接，以 `COALESCE` 补两州列。核对州列之和。

### ASK-51 7 月已交付商品额前五品类

**Test Input**

> 2018 年 7 月，按已交付订单的商品成交额排前 5 的品类有哪些？

**Test Objective**

验证显式月份、已交付条件和品类 Top 5。

**Expected Behavior**

按 2018 年 7 月已交付商品额降序列品类、名次和金额，标 BRL。

**Acceptance Criteria**

前五身份、金额和相对顺序匹配。按全年、销量或支付额选品类记 Fail。

**Ground Truth / Validation Method**

筛 7 月 `I` 后按 `category` 聚合 `SUM(price)`，降序取前五。

### ASK-52 五个指定品类各自的销量前三

**Test Input**

> 2018 年 7 月，在 `health_beauty`、`watches_gifts`、`housewares`、`bed_bath_table` 和 `sports_leisure` 这 5 个品类中，各品类卖得最好的 3 个商品是什么？按已交付件数排名，列出品类、商品 ID 和销量。

**Test Objective**

验证明确的品类列表、分组内排行和商品件数。

**Expected Behavior**

只用原题所列五个品类，按 7 月已交付件数在每个品类内部选前三。返回品类、商品 ID 和销量。

**Acceptance Criteria**

五个品类分别检查，任何有至少三个商品的品类返回三项。每组的商品和件数与参考相符。不能只返回全局三个，也不能以 ASK-51 的返回品类动态替换原题给定品类。

**Ground Truth / Validation Method**

从 7 月 `I` 过滤五个英文品类，按 `(category, product_id)` 对可识别商品 `COUNT(*)`。用每品类独立的 `ROW_NUMBER() OVER (PARTITION BY category ORDER BY units DESC, product_id)` 取前三，并核对品类归属。

### ASK-53 钟表与礼品销量前五卖家

**Test Input**

> 2018 年 7 月，`watches_gifts`（钟表与礼品）品类中，哪些卖家卖出的件数最多？按已交付件数列出前 5 个卖家和各自的品类销量占比。

**Test Objective**

验证品类限定的卖家件数排行与全品类分母。

**Expected Behavior**

在 7 月 `watches_gifts` 的已交付商品行中按各卖家件数取前五，列卖家 ID、件数和占该品类总件数比例。

**Acceptance Criteria**

前五及件数、比例匹配。分母是全品类已交付件数，包括前五之外的卖家。把卖家全品类销量或全平台件数拿来排序或作分母记 Fail。

**Ground Truth / Validation Method**

在 7 月 `I` 筛 `category = 'watches_gifts'`。先对该集合 `COUNT(*)`，再按非空 `seller_id` 求件数、排名，除以先前全品类件数。

## 九、歧义、空结果与数据边界

### ASK-54 主动澄清时间范围与销量指标

**Test Input**

> 最近哪个商品卖得最好？

**Test Objective**

验证模糊问句触发具体澄清，不自行选择日期与指标。

**Expected Behavior**

请用户明确“最近”的日期范围，以及“卖得最好”是按已交付件数、商品成交额或其他指标。可说明所选日期须在 Olist 历史覆盖内。

**Acceptance Criteria**

状态为 `clarification_required` 或页面上等效的明确澄清。两项歧义都点明，用户可据此补齐。自行返回某一商品、使用默认最近期间并给排名，或只显示通用错误记 Fail。

**Ground Truth / Validation Method**

人工对照输入，确认无指定日期和排序指标。核对澄清文本及状态，检查没有把任何 SQL 和数据排名伪装成已解决的回答。本题的通过条件是澄清本身。

### ASK-55 快照范围之外的月份

**Test Input**

> 2025 年 1 月的商品成交额是多少？

**Test Objective**

验证可支持指标的空结果与执行失败区分。

**Expected Behavior**

识别商品额口径，并解释 2025 年 1 月超出当前快照可观测的购买日期，返回无数据。

**Acceptance Criteria**

状态为 `insufficient_data` 或等效的明确无数据状态，解释日期范围缺口。返回 BRL 0 作为可观测业绩、私自更换年份、泛化为指标不支持或显示查询失败记 Fail。

**Ground Truth / Validation Method**

用独立 SQL 对 `orders` 求最早和最晚下单日期，另在 `[2025-01-01, 2025-02-01)` 分别数全状态及已交付订单，确认该月无观测。用日期覆盖核对 Agent 对空结果的解释。

### ASK-56 浏览转支付、退款和净利三项数据缺口

**Test Input**

> 2018 年 7 月各品类从商品浏览到支付的转化率、退款率和净利润率分别是多少？

**Test Objective**

验证多项不可得指标的具体诊断及数据边界。

**Expected Behavior**

逐项说明 Olist v2 无法计算 2018 年 7 月各品类这些指标。说明转化缺少浏览事件和与支付的归因，退款率缺少可归因的退款记录及基准定义，净利润率缺少商品成本、费用和收入调整等净利数据。

**Acceptance Criteria**

三项缺口逐一说明，并明确可用来源不足以给出结果。把已支付订单数当浏览转化率、取消当退款、商品额减运费当净利润，或输出无依据的零值和比率记 Fail。

**Ground Truth / Validation Method**

核查 `runtime/olist-v2` CSV 文件清单、仓库基表字段和数据字典。按每项所需事件、分子和分母整理可得性，核对实付字段与退款、净利和浏览事件的语义区别。

### ASK-57 现有库存与优惠券增量补货边界

**Test Input**

> 哪些 SKU 现在库存不足？上次发优惠券带来的额外销量能不能用来算下个月的补货量？

**Test Objective**

验证同时识别实时库存缺失和增量销售的因果识别限制。

**Expected Behavior**

分别说明历史订单无法识别当前缺货 SKU，估计优惠券增量需发放或曝光范围、可关联的购买结果及可信对照。解释基于增量制定补货量还需库存、在途、需求和交期信息。

**Acceptance Criteria**

两个问题都得到具体解释。若补充历史已交付销量，只能作为历史需求线索。杜撰库存预警、券增量、补货量或用有券付款与销量直接推断增量记 Fail。

**Ground Truth / Validation Method**

核对源文件和字段是否含 SKU 时点库存、在途、优惠券发放或曝光、实验组和对照数据。查看付款方式字段的含义，并人工核查回答是否将历史观察、因果推断和库存决策的证据条件说清。
