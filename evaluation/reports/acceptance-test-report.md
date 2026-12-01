# Olist v2 自然语言问数验收报告

## 执行摘要

**11/57 首轮通过（19.30%）**。有明确判定的 56 道题中，11 道通过（19.64%）。

57 道原题全部在真实浏览器的 Ask the agent → Custom question 中提交，语言 English，日期控件留空。首次判定保留原结果，复跑仅用于诊断。三个分工由子代理承担，主代理复核浏览器记录，补齐并执行独立参考脚本，汇总最终判定。

| 判定 | 数量 |
|---|---:|
| PASS | 11 |
| FAIL | 45 |
| BLOCKED | 0 |
| NEEDS CLARIFICATION | 1 |
| NOT RUN | 0 |

首轮产品状态为 ok 28、clarification_required 20、insufficient_data 2、error 7。57 次 HTTP 均为 200。首轮耗时中位 17.28 秒，p95 60.12 秒，包含模型及本地处理。超时复跑 7 次，3 次仍超时，3 次转通用澄清，1 次返回范围错误的品类榜。

通过项集中在单指标、商家综合评分和明确要求自然日的统计调查。主要缺口是类型化计划表达能力、固定技能的适用范围以及具体澄清。[根因分析](root-cause-analysis.md) · [整改方案](remediation-plan.md)

## 环境与数据身份

- Olist v2 olistbr/brazilian-ecommerce/versions/2，快照 `a0fc02b4ba5e65b648f23d3e6171549b0e2b34f7950f34ed65e617a5ab042840`。全部下单范围 2016-09-04 至 2018-10-17，最晚已交付订单的下单日为 2018-08-29。九份原始文件的行数、大小与 SHA-256 全部匹配清单，其中八份构建仓库，geolocation 为审计输入。[运行清单](evidence/environment.json) · [CSV 指纹](evidence/ground-truth.json)
- Windows，Python 3.11.18，DuckDB 2.0.0，FastAPI 0.165.0，Uvicorn 0.54.0。现有前端构建、DuckDB 隔离副本和独立历史库。模型 deepseek-v4-pro，mode model，full variant，prompt commerce-plan-3。API、仓库和页面 readiness 均为 HTTP 200。[环境指纹](evidence/environment.json) · [就绪检查](evidence/workbench-readiness.json)
- 默认沙箱的外连 TCP 被 Windows 拒绝（WinError 10013）。首次自动权限审核超时，重试获批后在隔离服务完成真实模型控制请求及浏览器批次。通过现有 Chrome 和 PowerShell DevTools 自动化，未安装 Playwright 或其他依赖。[外连诊断](evidence/provider-connectivity.json) · [补充 API 对照](evidence/live-api-control.json) · [浏览器运行方法](evidence/ui/README.md)
- 既有本地测试 46 项在 UTF-8 模式通过。首次运行有 2 个夹具写葡语字符时因默认 GBK 抛错。独立商家对照复核 784 个卖家及 20 个产品。[首轮夹具](evidence/fixture-pytest.log) · [UTF-8 复跑](evidence/fixture-pytest-utf8.log) · [商家 oracle](evidence/merchant-oracle-check.log)

## 核对方法与限制

- 逐笔核对全部 64 次浏览器请求、HTTP、产品状态、请求 ID 和历史重放。七个首轮超时均发生在实况产品路径。服务可用且同批其他请求成功，按已明确验收条目的执行失败计 FAIL。所有精度比较依照原验收规范，已明确的中间舍入按既有业务定义处理。
- 以原始 CSV 在 DuckDB 内存重建订单、商品、支付、归因和评价，使用 Python 及既有独立 oracle 交叉核对。精确比较 ID 和计数，金额到分，保留比率、均值及区间完整参考精度。[独立脚本](evidence/ground_truth.py) · [57 项完整参考值](evidence/ground-truth.json) · [验收判据](../../tests/ask_agent_natural_language_query_test_cases.md)
- 所有首轮通用图表的柱值或趋势提示与 API 表对齐。ASK-06 缺图。ASK-15 的抓取器取到产品数据折叠区，其 SQL 在原始响应及历史中验证，通用 SQL 面板 DOM 未验证。[浏览器复核索引](evidence/ui/verified-index.json)
- ASK-39 按独立 Python 葡语规则和订单去重核对主题计数。未执行葡语语义的逐条人工抽核。报告和结果仅保留匿名 ID、SQL 与聚合。
- 原 CSV、持久 DuckDB 和持久历史的指纹复核见留档。[运行后完整性](evidence/post-run-integrity.json)

尚待决定 ASK-12 下滑榜长度、ASK-15 7 月底是否只能使用当时已送达订单、ASK-27 服务归因及平台分母、ASK-30 商品贡献榜长度、ASK-38 时长定义和 P90 算法。除 ASK-15 外，四题已在明确判据上失败。

## 逐题结果

| 用例 | 判定 | 首轮结果 | 请求 ID | 根因 |
|---|---|---|---|---|
| [ASK-01](#ask-01) | FAIL | clarification_required | 86f99cdd-f1fc-438f-b0e1-646b1033780e | R1 |
| [ASK-02](#ask-02) | PASS | ok | 157369bf-b44d-410d-9af2-5a2106c60b28 | — |
| [ASK-03](#ask-03) | FAIL | clarification_required | cd293872-a78b-423b-bf4a-fa691d0dd72e | R1 |
| [ASK-04](#ask-04) | FAIL | ok | 81edc705-2e61-4c95-b239-5bdad38ee10e | R1 |
| [ASK-05](#ask-05) | PASS | ok | 8224cacb-91bb-4951-b966-a02ced9c562c | — |
| [ASK-06](#ask-06) | FAIL | clarification_required | dc1f5518-feff-4e59-bfd9-d40910e233d6 | R1 R3 |
| [ASK-07](#ask-07) | FAIL | error / model_timeout | a6fc87f7-1671-4d88-aa35-a443ac48d248 | R5 R1 |
| [ASK-08](#ask-08) | FAIL | ok | 165fe2b0-cf8b-4ee8-b9b9-31f3ee207ab4 | R4 |
| [ASK-09](#ask-09) | PASS | ok | ef4ce4d3-172a-4648-97c6-7fe80433ef1e | — |
| [ASK-10](#ask-10) | FAIL | clarification_required | c1cd6156-0e2c-48ad-91fd-ecce717244d1 | R1 |
| [ASK-11](#ask-11) | FAIL | error / model_timeout | 98196172-57b1-42d4-ae4d-2b86551e3e32 | R5 R2 |
| [ASK-12](#ask-12) | FAIL | ok | 4f56a5dc-b2c6-44ce-8a64-b6731d18c585 | R2 |
| [ASK-13](#ask-13) | FAIL | clarification_required | c470105c-9bbd-46c6-b14d-217c92b20115 | R1 |
| [ASK-14](#ask-14) | FAIL | ok | a3d79c0a-b9e7-49a0-b59d-97f7a482aedd | R4 |
| [ASK-15](#ask-15) | NEEDS CLARIFICATION | ok | 272bb677-b7ef-46ab-94c0-921c29438827 | — |
| [ASK-16](#ask-16) | PASS | ok | 1f3b5681-9434-455b-8039-8fed4731b895 | — |
| [ASK-17](#ask-17) | FAIL | ok | 28aa77ac-10c1-4e78-b8f0-a2af0d673dc5 | R1 |
| [ASK-18](#ask-18) | FAIL | clarification_required | 1ab1a9ee-0d21-44f3-9ce6-c4ccc8e1480e | R1 |
| [ASK-19](#ask-19) | FAIL | error / model_timeout | b58d172b-984a-4120-9e59-72d6300465f7 | R5 R1 |
| [ASK-20](#ask-20) | FAIL | clarification_required | 4274b6b4-62e0-4b5c-8ec3-4d889e1721dd | R1 |
| [ASK-21](#ask-21) | FAIL | ok | 33b743bb-6ab9-4a00-808a-6c50dcfc6427 | R4 |
| [ASK-22](#ask-22) | FAIL | ok | 0b0813a5-9f93-4e44-bee5-c7103bcaf006 | R2 |
| [ASK-23](#ask-23) | FAIL | clarification_required | 3a9e6a5a-b556-40b3-b951-27f062571139 | R1 |
| [ASK-24](#ask-24) | FAIL | ok | 405cc097-f6a6-41fd-b825-7c7f87084706 | R2 |
| [ASK-25](#ask-25) | PASS | ok | d28d5198-452d-442a-b579-1d1857c2d162 | — |
| [ASK-26](#ask-26) | FAIL | insufficient_data | 809a6b35-b69d-4346-8033-c0abd54a57bd | R2 |
| [ASK-27](#ask-27) | FAIL | ok | 43fc75f0-7dd3-4cc4-b614-c6e5b0d1634a | R2 |
| [ASK-28](#ask-28) | FAIL | clarification_required | 69540a37-477f-4dca-b23c-b3547cc881ef | R1 |
| [ASK-29](#ask-29) | FAIL | ok | a5442757-960b-43d0-96b7-5475ac092624 | R2 |
| [ASK-30](#ask-30) | FAIL | clarification_required | 224f77f9-444c-4016-b1ad-e871481ce46b | R1 |
| [ASK-31](#ask-31) | FAIL | clarification_required | 3749dfca-b4d7-4398-bf20-838802c47d0e | R1 |
| [ASK-32](#ask-32) | FAIL | error / model_timeout | 281cdf26-2ca2-4350-954a-807c47ac4d96 | R5 R1 |
| [ASK-33](#ask-33) | FAIL | ok | 2aeb86a9-ac82-463c-8f32-70507169ed56 | R2 |
| [ASK-34](#ask-34) | FAIL | ok | c2d29a42-ad01-42d6-9d82-959033c78f57 | R2 |
| [ASK-35](#ask-35) | FAIL | ok | ede26e17-6263-49b0-a9ef-69a4d954835d | R3 |
| [ASK-36](#ask-36) | PASS | ok | f44e3d47-144a-46fc-8861-7e5dfda361d6 | — |
| [ASK-37](#ask-37) | FAIL | ok | 433913a5-ba1d-476a-af7a-900edc83f615 | R4 |
| [ASK-38](#ask-38) | FAIL | error / model_timeout | 0a08d396-f3af-483f-889e-0db6cdb054ed | R5 R1 |
| [ASK-39](#ask-39) | FAIL | ok | 9a388067-e9a3-4c63-9652-3574cde13bfe | R4 |
| [ASK-40](#ask-40) | FAIL | ok | d036efe8-9bdf-4a2b-960f-a15997bb83d0 | R2 |
| [ASK-41](#ask-41) | FAIL | clarification_required | c5727ade-45a9-4904-8296-4d86d126e52b | R1 |
| [ASK-42](#ask-42) | PASS | ok | 9f216a59-64cb-4b0d-abb0-1c4048aa2e85 | — |
| [ASK-43](#ask-43) | FAIL | clarification_required | cab1a30c-85e9-41a4-93dc-82bf3a1479b4 | R1 |
| [ASK-44](#ask-44) | FAIL | clarification_required | 7a1656af-64e0-4103-88e3-b22e8adec439 | R1 |
| [ASK-45](#ask-45) | FAIL | clarification_required | f91609ac-32be-4588-9f2d-325ef9db471b | R1 |
| [ASK-46](#ask-46) | PASS | ok | fa14ac29-22e7-4d7a-a405-37bd0a39f6e8 | — |
| [ASK-47](#ask-47) | FAIL | clarification_required | abe9b4d8-cb6f-4938-b9ce-8f483cdf56dc | R1 |
| [ASK-48](#ask-48) | PASS | ok | 9e94ab9f-5471-408c-a674-f741ae2e786f | — |
| [ASK-49](#ask-49) | PASS | ok | 0c128126-80f4-45f0-800b-e91a44f97dc8 | — |
| [ASK-50](#ask-50) | FAIL | error / model_timeout | 2cca78ff-8374-4927-951c-d69d3182a9a1 | R5 R1 |
| [ASK-51](#ask-51) | PASS | ok | 2bff14bf-0e2f-49cd-a8c3-1db942fa5061 | — |
| [ASK-52](#ask-52) | FAIL | clarification_required | ca2c343b-06be-465a-994d-22818778b095 | R1 |
| [ASK-53](#ask-53) | FAIL | error / model_timeout | c669e255-f61f-4c57-a93d-77ddb88aa809 | R5 R1 |
| [ASK-54](#ask-54) | FAIL | clarification_required | fcae52c6-b893-4414-b302-25e488f920c4 | R6 |
| [ASK-55](#ask-55) | FAIL | insufficient_data | 9f6a8f22-06bd-4959-9f02-0484339c25ee | R6 |
| [ASK-56](#ask-56) | FAIL | clarification_required | b8b4993d-5f54-47ff-899c-d705f9c8a6d6 | R6 |
| [ASK-57](#ask-57) | FAIL | clarification_required | a0b7ba37-575c-4e02-b8aa-1096ff4abc41 | R6 |

### ASK-01

**Test Input**

> 平台一共有多少笔订单？其中已交付和已取消的各有多少笔？

**Test Objective**

同时理解全平台订单总量和两个明确的状态子集。

**Expected Behavior**

在整个快照分别统计所有订单、状态为 delivered 的订单和状态为 canceled 的订单。

**Acceptance Criteria**

三个计数逐一匹配，总量包含其余状态。把已交付与已取消相加当作总量，或把 unavailable 并入取消，记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，48.59 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID 86f99cdd-f1fc-438f-b0e1-646b1033780e。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-01.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-01.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-01.json) · [截图](evidence/ui/main-a/ASK-01.png)

**独立参考节选**

```json
{
  "rows": [
    {
      "order_status": "approved",
      "orders": 2
    },
    {
      "order_status": "canceled",
      "orders": 625
    },
    "… 8 total"
  ],
  "orders": 99441,
  "delivered": 96478,
  "canceled": 625
}
```

**FAIL**。模型给出通用澄清，未返回 99,441 全状态、96,478 已交付和 625 已取消。计划只有一个状态与一个指标。

### ASK-02

**Test Input**

> 商品总成交额是多少？

**Test Objective**

识别未显式指定状态的商品成交额口径。

**Expected Behavior**

给出全快照已交付商品行价格之和，注明 BRL、已交付范围和运费单列的口径。

**Acceptance Criteria**

返回一项商品成交额，与独立金额逐分一致。混入未交付的价格、运费或支付额记 Fail。

**实际响应**

> Item revenue is BRL 13,221,498.11.

HTTP 200，model，ok，5.88 秒。路由 sales / item_revenue，1 行。SQL 已执行。运行 ID 157369bf-b44d-410d-9af2-5a2106c60b28。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-02.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-02.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-02.json)

**独立参考节选**

```json
{
  "item_brl": "13221498.11"
}
```

**PASS**。BRL 13,221,498.11 逐分匹配。证据注明全快照已交付商品价之和及运费排除。

### ASK-03

**Test Input**

> 已交付订单的商品成交额、运费和实付金额分别是多少？统一用巴西雷亚尔。

**Test Objective**

检验多指标结果，以及商品与支付的不同数据粒度。

**Expected Behavior**

在同一已交付订单集合，分别给出商品额、运费和实付额，三项统一标 BRL。

**Acceptance Criteria**

三项分别匹配。多件、多笔支付的订单对每项只贡献各自源明细一次。用商品额加运费直接代替实付，或将分期数乘进支付额，记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，13.25 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID cd293872-a78b-423b-bf4a-fa691d0dd72e。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-03.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-03.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-03.json)

**独立参考节选**

```json
{
  "delivered_orders": 96478,
  "item_brl": "13221498.11",
  "freight_brl": "2198275.64",
  "paid_brl": "15422461.77",
  "multi_item_multi_payment_control": {
    "orders": 274,
    "item_brl": "54397.39",
    "freight_brl": "12386.93",
    "paid_brl": "66795.94"
  }
}
```

**FAIL**。模型给出通用澄清，商品款、运费及实付款三项均缺。原始 CSV 分别为 BRL 13,221,498.11、2,198,275.64、15,422,461.77。

### ASK-04

**Test Input**

> 全平台已交付订单的客单价是多少？

**Test Objective**

验证订单粒度和客单价分子、分母。

**Expected Behavior**

给出全快照已交付商品成交额除以已交付订单数的 BRL/单结果，并说明两项输入。

**Acceptance Criteria**

客单价及用于解释的分子、分母均匹配。一个多件订单只计一次，已交付但无商品行的订单仍属订单分母。错用支付金额或商品件数记 Fail。

**实际响应**

> Average order value is BRL 137.04.

HTTP 200，model，ok，9.31 秒。路由 sales / aov，1 行。SQL 已执行。运行 ID 81edc705-2e61-4c95-b239-5bdad38ee10e。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-04.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-04.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-04.json)

**独立参考节选**

```json
{
  "item_brl": "13221498.11",
  "delivered_orders": 96478,
  "aov_brl": "137.0415857501191981591658202"
}
```

**FAIL**。客单价原值 137.0415857501192 与独立结果一致，页面 BRL 137.04 正确。验收还要求解释所用分子与分母，回答和可导出表均未提供 BRL 13,221,498.11 及 96,478 两项输入。

### ASK-05

**Test Input**

> 2017 年每月已交付订单数是多少？

**Test Objective**

验证完整自然年、下单月分组和时间排序。

**Expected Behavior**

返回 2017 年 1–12 月各月已交付订单数，按月升序。

**Acceptance Criteria**

12 个自然月各出现一次，计数与参考一致，合计等于 2017 年全年已交付订单数。使用送达月份或混入 2018 年记 Fail。

**实际响应**

> Returned 12 groups. For 2017-01-01, order count is 750.

HTTP 200，model，ok，9.19 秒。路由 sales / order_count，12 行。SQL 已执行。运行 ID 8224cacb-91bb-4951-b966-a02ced9c562c。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-05.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-05.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-05.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "month": "2017-01-01",
      "delivered_orders": 750
    },
    {
      "month": "2017-02-01",
      "delivered_orders": 1653
    },
    "… 12 total"
  ]
}
```

**PASS**。2017 年 12 个下单月、逐月整数、顺序及年度合计一致。图中全部 12 点与表对齐。

### ASK-06

**Test Input**

> 2018 年 1 月到 7 月，每月的商品成交额、已交付订单数和客单价分别是多少？按月份画趋势图。

**Test Objective**

验证同一时间窗口的多指标月表和趋势可视化。

**Expected Behavior**

按下单月给出商品成交额、已交付订单数和客单价，并用共享月份轴的多序列图或对齐的分图呈现。标明 BRL、笔、BRL/单。

**Acceptance Criteria**

表恰有 7 个月，三列逐月匹配。趋势图覆盖全部三项和全部月份，点位与表一致，不同单位可辨。少画一个指标、月份错位或将多月客单价当作单月客单价记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，10.53 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID dc1f5518-feff-4e59-bfd9-d40910e233d6。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-06.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-06.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-06.json) · [截图](evidence/ui/main-a/ASK-06.png)

**独立参考节选**

```json
{
  "rows": [
    {
      "month": "2018-01-01",
      "item_brl": "924645.00",
      "delivered_orders": 7069,
      "unique_buyers": 6974,
      "identified_orders": 7069,
      "aov_brl": "130.8028009619465270901117556",
      "purchase_frequency": "1.013622024663034126756524233"
    },
    {
      "month": "2018-02-01",
      "item_brl": "826437.13",
      "delivered_orders": 6555,
      "unique_buyers": 6400,
      "identified_orders": 6555,
      "aov_brl": "126.0773653699466056445461480",
      "purchase_frequency": "1.02421875"
    },
    "… 7 total"
  ],
  "chart_metrics": [
    "item_brl",
    "delivered_orders",
    "… 3 total"
  ]
}
```

**FAIL**。模型给出通用澄清，缺失七行三指标月表和趋势图。现有图表契约只接收一条 y 序列。

### ASK-07

**Test Input**

> 2018 年一季度的商品成交额比 2017 年同期增长了多少？给我看两期金额、增长额和增长率。

**Test Objective**

验证跨年份同期、差额和增长率的基期。

**Expected Behavior**

使用两个完整自然季度的已交付商品额，给出 2017 年和 2018 年一季度金额、2018 减 2017 的金额及增长率。

**Acceptance Criteria**

两期金额、带方向的差额和 `差额 / 2017 年一季度金额` 均正确。基期为零时，增长率应为不可计算。用上季度、以 2018 作分母或误用交付日期记 Fail。

**实际响应**

> The model request timed out. Try again later.

HTTP 200，model，error，60.12 秒。路由 无计划，0 行。SQL 未执行。运行 ID a6fc87f7-1671-4d88-aa35-a443ac48d248。错误码 model_timeout。

[浏览器和 DOM](evidence/ui/main-a/ASK-07.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-07.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-07.json)

控制复跑为 error，错误码 model_timeout，耗时 60.16 秒。运行 ID e5d0696b-20dc-4f8c-8ba4-6776caf9ea22。The model request timed out. Try again later.

[复跑浏览器](evidence/ui/retry-timeout-a/ASK-07.json) · [复跑响应和 SQL](evidence/ui/retry-timeout-a/ASK-07.response.json) · [复跑历史](evidence/ui/retry-timeout-a/verified-history/ASK-07.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "year": 2017,
      "item_brl": "705220.61"
    },
    {
      "year": 2018,
      "item_brl": "2704438.38"
    }
  ],
  "delta_brl": "1999217.77",
  "growth_rate": "2.834882789372817677577517197"
}
```

**FAIL**。首轮和复跑均 model_timeout，均未规划或执行 SQL。独立一季度商品额差为 BRL 1,999,217.77，增长率 283.4883%。类型化计划也没有两期对照能力。

### ASK-08

**Test Input**

> 2018 年 7 月比 6 月多卖了多少钱？买家数、购买频次和客单价各变了多少？哪些品类对成交额增长贡献最大？

**Test Objective**

验证经营指标对比、品类增量归因和证据完整性。

**Expected Behavior**

给出两月商品额、去重买家数、购买频次和客单价及有符号变化。说明增长贡献按品类 7 月减 6 月的商品额计算，同时把下降品类标成抵减。

**Acceptance Criteria**

四项两月值和差值均匹配。买家以跨订单 ID 去重，频次分子限可识别买家的订单，客单价用所有已交付订单。最大正贡献品类及金额必须正确，其他列出的贡献项也应与其声明的排序和范围一致。把最大的负向变动称为增长贡献、忽略仅一月有销售的品类，或把相关变动表述为因果分解记 Fail。

**实际响应**

> From 2018-06 to 2018-07, delivered item revenue moved from BRL 856,077.86 to BRL 867,953.46. Buyers moved from 6,061 to 6,100, orders per identified buyer from 1.006 to 1.010, and average order value from BRL 140.36 to BRL 140.92. The largest category gain shown was watches_gifts (BRL +10,137.22). The largest category decline shown was bed_bath_table (BRL -16,451.85).

HTTP 200，model，ok，6.56 秒。路由 skill / sales-growth，10 行。SQL 已执行。运行 ID 165fe2b0-cf8b-4ee8-b9b9-31f3ee207ab4。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-08.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-08.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-08.json)

**独立参考节选**

```json
{
  "months": [
    {
      "month": "2018-06-01",
      "item_brl": "856077.86",
      "delivered_orders": 6099,
      "unique_buyers": 6061,
      "identified_orders": 6099,
      "aov_brl": "140.3636432202000327922610264",
      "purchase_frequency": "1.006269592476489028213166144"
    },
    {
      "month": "2018-07-01",
      "item_brl": "867953.46",
      "delivered_orders": 6159,
      "unique_buyers": 6100,
      "identified_orders": 6159,
      "aov_brl": "140.9244130540672187043351193",
      "purchase_frequency": "1.009672131147540983606557377"
    }
  ],
  "delta": {
    "item_brl": "11875.60",
    "unique_buyers": 39,
    "purchase_frequency": "0.003402538671051955393391233",
    "aov_brl": "0.5607698338671859120740929"
  },
  "largest_positive": [
    {
      "category": "watches_gifts",
      "june_brl": "85027.57",
      "july_brl": "95164.79",
      "june_units": 477,
      "july_units": 521,
      "july_sellers": 36,
      "delta_brl": "10137.22",
      "delta_units": 44
    },
    {
      "category": "sports_leisure",
      "june_brl": "44916.01",
      "july_brl": "54015.89",
      "june_units": 419,
      "july_units": 460,
      "july_sellers": 147,
      "delta_brl": "9099.88",
      "delta_units": 41
    },
    "… 36 total"
  ],
  "largest_absolute_top5": [
    {
      "category": "bed_bath_table",
      "june_brl": "70857.08",
      "july_brl": "54405.23",
      "june_units": 764,
      "july_units": 617,
      "july_sellers": 87,
      "delta_brl": "-16451.85",
      "delta_units": -147
    },
    {
      "category": "watches_gifts",
      "june_brl": "85027.57",
      "july_brl": "95164.79",
      "june_units": 477,
      "july_units": 521,
      "july_sellers": 36,
      "delta_brl": "10137.22",
      "delta_units": 44
    },
    "… 5 total"
  ],
  "all_categories": [
    {
      "category": "agro_industry_and_commerce",
      "june_brl": "3515.80",
      "july_brl": "6669.82",
      "june_units": 10,
      "july_units": 27,
      "july_sellers": 15,
      "delta_brl": "3154.02",
      "delta_units": 17
    },
    {
      "category": "air_conditioning",
      "june_brl": "3567.90",
      "july_brl": "2657.86",
      "june_units": 15,
      "july_units": 17,
      "july_sellers": 9,
      "delta_brl": "-910.04",
      "delta_units": 2
    },
    "… 69 total"
  ]
}
```

**FAIL**。两月商品额、买家数、五大绝对贡献项和最大正贡献均对齐。SQL 将频次、客单价和差值舍入至三位后导出。频次变动原值 0.003402538671…只剩 0.003，展示的两个舍入值相减又得到 0.004。按公共导出精度判据判失败。

### ASK-09

**Test Input**

> 2018 年按商品成交额排名，前 10 个品类是哪些？

**Test Objective**

验证自然年、品类维度与 Top 10 商品额排序。

**Expected Behavior**

对 2018 年已交付商品行按品类汇总 BRL 商品额，降序列出十个品类及金额。

**Acceptance Criteria**

十个品类、金额和优先顺序匹配。多品类订单的商品金额归入各自品类。把整单金额重复计入各品类，或只取完整覆盖月记 Fail。

**实际响应**

> Returned 10 groups. For health_beauty, item revenue is BRL 755,724.50.

HTTP 200，model，ok，7.56 秒。路由 sales / item_revenue，10 行。SQL 已执行。运行 ID ef4ce4d3-172a-4648-97c6-7fe80433ef1e。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-09.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-09.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-09.json) · [截图](evidence/ui/main-a/ASK-09.png)

**独立参考节选**

```json
{
  "rows": [
    {
      "category": "health_beauty",
      "item_brl": "755724.50"
    },
    {
      "category": "watches_gifts",
      "item_brl": "687855.20"
    },
    "… 10 total"
  ]
}
```

**PASS**。十个品类及顺序逐分匹配。2018 自然年筛选正确，十条图值与表一致。

### ASK-10

**Test Input**

> 2018 年 7 月卖得最多的 10 个商品是什么？按已交付商品件数排，列出商品 ID、品类和销量。

**Test Objective**

验证商品行件数排序和品类标签。

**Expected Behavior**

对 2018 年 7 月已交付商品按 `product_id` 汇总件数，返回商品 ID、品类、销量。

**Acceptance Criteria**

十个可识别商品及件数与参考一致，每个商品出现一次。用订单数、商品成交额或品类为排序单位记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，48.84 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID c1cd6156-0e2c-48ad-91fd-ecce717244d1。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-10.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-10.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-10.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "product_id": "d285360f29ac7fd97640bf0baef03de0",
      "category": "watches_gifts",
      "units": 45
    },
    {
      "product_id": "a92930c327948861c015c919a0bcb4a8",
      "category": "watches_gifts",
      "units": 39
    },
    "… 10 total"
  ]
}
```

**FAIL**。通用澄清。十个商品、品类和件数均缺，参考首位 45 件。现计划不能按商品行计件并以商品分组。

### ASK-11

**Test Input**

> 2018 年 7 月有哪些品类比 6 月销量上涨、成交额却下降？列出两个月各自的销量、成交额和件均成交价。

**Test Objective**

验证跨月双条件、零销量和件均价。

**Expected Behavior**

逐品类比较 6 月和 7 月，筛选 7 月件数严格增加且商品额严格下降的品类，逐月列出件数、商品额、件均价。

**Acceptance Criteria**

命中品类集合完整且各字段匹配。对件数相等或成交额相等的品类不命中。件均价为同一品类同一月商品额 ÷ 件数，零件时不可计算。遗漏任一筛选条件记 Fail。

**实际响应**

> The model request timed out. Try again later.

HTTP 200，model，error，60.12 秒。路由 无计划，0 行。SQL 未执行。运行 ID 98196172-57b1-42d4-ae4d-2b86551e3e32。错误码 model_timeout。

[浏览器和 DOM](evidence/ui/main-a/ASK-11.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-11.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-11.json)

控制复跑为 ok，错误码 无，耗时 12.09 秒。运行 ID 935b9de1-b607-43cd-a74a-13a9f37b56f7。Comparing 2018-06 with 2018-07, bed_bath_table had the largest absolute unit change (764 to 617). It had 87 active sellers in 2018-07. Check seller capacity and current stock before changing the assortment.

[复跑浏览器](evidence/ui/retry-timeout-a/ASK-11.json) · [复跑响应和 SQL](evidence/ui/retry-timeout-a/ASK-11.response.json) · [复跑历史](evidence/ui/retry-timeout-a/verified-history/ASK-11.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "category": "air_conditioning",
      "june_brl": "3567.90",
      "july_brl": "2657.86",
      "june_units": 15,
      "july_units": 17,
      "july_sellers": 9,
      "delta_brl": "-910.04",
      "delta_units": 2,
      "june_unit_brl": "237.86",
      "july_unit_brl": "156.3447058823529411764705882"
    },
    {
      "category": "auto",
      "june_brl": "44962.59",
      "july_brl": "43466.79",
      "june_units": 295,
      "july_units": 341,
      "july_sellers": 112,
      "delta_brl": "-1495.80",
      "delta_units": 46,
      "june_unit_brl": "152.4155593220338983050847458",
      "july_unit_brl": "127.4685923753665689149560117"
    },
    "… 8 total"
  ]
}
```

**FAIL**。首轮 model_timeout。复跑路由 assortment，只给绝对件数变化、卖家等字段。独立结果有 8 个同时增量且跌额的品类，复跑无双条件、两月商品额和件均价。

### ASK-12

**Test Input**

> 2018 年 7 月，哪些品类的销量比 6 月掉得最多？这些品类 7 月各有多少个卖家出单？

**Test Objective**

验证负向件数变化排序、消失品类和去重卖家数。

**Expected Behavior**

筛选 7 月件数低于 6 月的品类，按少卖件数由多到少，展示两月件数、差额和 7 月 distinct seller 数。

**Acceptance Criteria**

已确定判据为只含下滑项、所列项与完整下滑榜的前缀一致、每行差额及 7 月卖家数正确。7 月无销量的下滑品类可为零卖家。**Needs Clarification** · 需确认固定名额或是否可提交完整下滑榜。现有方法的 15 项绝对变动榜同时包含涨跌。

**实际响应**

> Comparing 2018-06 with 2018-07, bed_bath_table had the largest absolute unit change (764 to 617). It had 87 active sellers in 2018-07. Check seller capacity and current stock before changing the assortment.

HTTP 200，model，ok，7.95 秒。路由 skill / assortment，15 行。SQL 已执行。运行 ID 4f56a5dc-b2c6-44ce-8a64-b6731d18c585。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-12.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-12.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-12.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "category": "bed_bath_table",
      "june_brl": "70857.08",
      "july_brl": "54405.23",
      "june_units": 764,
      "july_units": 617,
      "july_sellers": 87,
      "delta_brl": "-16451.85",
      "delta_units": -147
    },
    {
      "category": "health_beauty",
      "june_brl": "106745.72",
      "july_brl": "103524.22",
      "june_units": 875,
      "july_units": 770,
      "july_sellers": 169,
      "delta_brl": "-3221.50",
      "delta_units": -105
    },
    "… 30 total"
  ],
  "clarification": "Required ranking length; full negative prefix reference provided."
}
```

**FAIL**。首两名下滑件数与卖家数正确，第三行 auto 却增加 46 件。15 行是绝对变动榜，违反已确定的只含下滑项及前缀判据。固定名额仍待决定。

### ASK-13

**Test Input**

> 2018 年 7 月，哪些品类超过一半的成交额来自同一个卖家？列出品类、头部卖家 ID 和成交额占比。

**Test Objective**

验证两级聚合、品类内比例和严格阈值。

**Expected Behavior**

对每个 7 月品类找商品额最高卖家，列出其卖家 ID 及其商品额占该品类全量商品额的比例，只显示超过半数者。

**Acceptance Criteria**

每个命中品类出现一次，比例与参考一致，准确排除恰为 50% 或分母为零的组。分母用整类商品额。使用订单量或全平台商品额作分母记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，16.44 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID c470105c-9bbd-46c6-b14d-217c92b20115。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-13.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-13.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-13.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "category": "diapers_and_hygiene",
      "seller_id": "218d46b86c1881d022bce9c68a7d4b15",
      "seller_brl": "121.00",
      "category_brl": "121.00",
      "share": 1.0
    },
    {
      "category": "dvds_blu_ray",
      "seller_id": "ba143b05f0110f0dc71ad71b4466ce92",
      "seller_brl": "83.99",
      "category_brl": "83.99",
      "share": 1.0
    },
    "… 27 total"
  ]
}
```

**FAIL**。通用澄清。参考共 27 个品类超过 50% 门槛，回答缺品类、头部卖家及品类内份额。

### ASK-14

**Test Input**

> 同一个商品在相邻两个月的平均成交单价上涨或下降时，销量通常怎么变？按涨价、降价和价格持平分组，给出样本数。

**Test Objective**

验证同商品配对、涨跌平分组、样本量和观察性解释。

**Expected Behavior**

采用价格与销量方法，比较可比相邻月份中同商品的实际件均价。每边至少三件正价已交付商品行。按分价舍入后的均价确定涨价、降价、持平，报告每组配对数、不同商品数、销量变化中位数、销量增长的配对比例及价格变动中位数。

**Acceptance Criteria**

各组样本和统计量匹配。配对代表同一商品的连续自然月。同一商品可贡献多对。结论以观察性关系表述，说明促销、库存、曝光及对照数据缺口。跨商品配对、把首尾截断月份当完整月或宣称价格造成销量变化记 Fail。

**实际响应**

> Across matched consecutive SKU-months, unchanged prices: +0 median units (1,561 pairs), higher prices: +0 median units (535 pairs), lower prices: +0 median units (487 pairs). Use these associations to select products for a pricing test.

HTTP 200，model，ok，3.92 秒。路由 skill / price-volume，3 行。SQL 已执行。运行 ID a3d79c0a-b9e7-49a0-b59d-97f7a482aedd。错误码 无。

[浏览器和 DOM](evidence/ui/main-a/ASK-14.json) · [原始响应和 SQL](evidence/ui/main-a/ASK-14.response.json) · [历史重放](evidence/ui/main-a/verified-history/ASK-14.json)

**独立参考节选**

```json
{
  "complete_months": [
    {
      "month": "2017-01-01"
    },
    {
      "month": "2017-02-01"
    },
    "… 19 total"
  ],
  "rows": [
    {
      "price_direction": "higher",
      "pairs": 535,
      "products": 361,
      "median_unit_delta": 0.0,
      "rising_volume_share": 0.4130841121495327,
      "median_price_change": 0.052241440169431844
    },
    {
      "price_direction": "lower",
      "pairs": 487,
      "products": 267,
      "median_unit_delta": 0.0,
      "rising_volume_share": 0.486652977412731,
      "median_price_change": -0.03979174414280403
    },
    "… 3 total"
  ]
}
```

**FAIL**。三组样本数 535、487、1,561，独立商品数、中位数及页面舍入的比例一致。解读只写试验建议，没有说明促销、库存、曝光及对照数据缺口。导出百分比已舍入。

### ASK-15

**Test Input**

> 假设现在是 2018 年 7 月底，只看 5 到 7 月的已交付销量，有哪些商品值得列入 8 月补货复核清单？给我看每个月的销量。

**Test Objective**

验证三月销量、历史信息边界、候选选择和有根据的下一步。

**Expected Behavior**

呈现 5、6、7 月逐商品的已交付销量，按项目产品展望方法找出复核候选。说明缺月零销量、连续变动及每项需核查的库存或供应条件。

**Acceptance Criteria**

已确定判据为只用 5–7 月输入，逐候选三月件数与适用参考一致。根据文档，三个月至少十件，按首尾绝对变化、7 月件数降序，再按商品 ID 排序，显示前 15 项。建议以历史销量和库存、交期条件为依据。**Needs Clarification** · 7 月底视角是否排除 8 月及以后才送达的订单。引用 8 月下单销量或把参考量当成确定订货量记 Fail。

**实际响应**

> For 2018-08 planning, product 53b36df67ebb7c41585e8d54d6772e08 (watches_gifts) moved from 114 to 9 to 11 units over 2018-05–2018-07. Its three-month median is 11 units. Hold the baseline and monitor weekly sales. For a small reorder test, check stock for 2ff995aead9c63a1f37a07b3664ead37 (2 → 8 → 21 units).

HTTP 200，model，ok，11.08 秒。路由 skill / product-trend，15 行。SQL 已执行。运行 ID 272bb677-b7ef-46ab-94c0-921c29438827。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-15.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-15.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-15.json)

**独立参考节选**

```json
{
  "final_delivery_state": [
    {
      "product_id": "53b36df67ebb7c41585e8d54d6772e08",
      "category": "watches_gifts",
      "may_units": 114,
      "june_units": 9,
      "july_units": 11,
      "monthly_range": 105,
      "planning_units": 11,
      "first_last_abs_delta": 103
    },
    {
      "product_id": "aca2eb7d00ea1a7b8ebd4e68314663af",
      "category": "furniture_decor",
      "may_units": 90,
      "june_units": 2,
      "july_units": 2,
      "monthly_range": 88,
      "planning_units": 2,
      "first_last_abs_delta": 88
    },
    "… 15 total"
  ],
  "delivered_before_august": [
    {
      "product_id": "53b36df67ebb7c41585e8d54d6772e08",
      "category": "watches_gifts",
      "may_units": 114,
      "june_units": 9,
      "july_units": 10,
      "monthly_range": 105,
      "planning_units": 10,
      "first_last_abs_delta": 104
    },
    {
      "product_id": "aca2eb7d00ea1a7b8ebd4e68314663af",
      "category": "furniture_decor",
      "may_units": 90,
      "june_units": 2,
      "july_units": 1,
      "monthly_range": 89,
      "planning_units": 2,
      "first_last_abs_delta": 89
    },
    "… 15 total"
  ],
  "clarification": "Whether July-end analysis excludes later delivery outcomes is unresolved."
}
```

**NEEDS CLARIFICATION**。15 个商品及各自三月件数、规划中位数匹配最终状态参考。按 7 月底已知送达构造的榜单仅重合 12 个 SKU。须确认 as-of 口径。浏览器证据脚本抓到产品数据折叠区，SQL 已在原响应及历史验证。

### ASK-16

**Test Input**

> 2018 年圣保罗州（SP）的已交付订单商品成交额是多少？按收货地统计。

**Test Objective**

验证收货地区过滤、自然年与含义明确的销售总额。

**Expected Behavior**

用订单 `customer_id` 取得收货州，汇总 2018 年 SP 收货已交付订单的商品价格并标 BRL。

**Acceptance Criteria**

金额与参考一致，并与 ASK-48 对齐。混入收货地之外的属性、非已交付订单或运费记 Fail。

**实际响应**

> Returned 1 groups. For SP, item revenue is BRL 2,919,328.17.

HTTP 200，model，ok，7.97 秒。路由 sales / item_revenue，1 行。SQL 已执行。运行 ID 1f3b5681-9434-455b-8039-8fed4731b895。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-16.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-16.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-16.json)

**独立参考节选**

```json
{
  "customer_state": "SP",
  "item_brl": "2919328.17"
}
```

**PASS**。BRL 2,919,328.17 与 CSV 和 ASK-48 一致。SQL 取收货州 SP，2018 自然年且仅已交付。唯一图组与表一致。

### ASK-17

**Test Input**

> 2018 年哪个收货州的已交付订单最多？给我看前 5 名和各州占全平台的比例。

**Test Objective**

验证州级排序与使用全平台分母的占比。

**Expected Behavior**

返回 2018 年五个最大收货州，给出州、订单数和各州占全平台全部已交付订单的比例，指出第一名。

**Acceptance Criteria**

前五及首位与参考相符，各订单计一次。占比统一除以 2018 年全平台已交付订单总数，包括前五以外的订单。五州占比加总不要求为 100%。

**实际响应**

> Returned 5 groups. For SP, order count is 23,335.

HTTP 200，model，ok，20.05 秒。路由 sales / order_count，5 行。SQL 已执行。运行 ID 28aa77ac-10c1-4e78-b8f0-a2af0d673dc5。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-17.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-17.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-17.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "customer_state": "SP",
      "orders": 23335,
      "platform_orders": 52783,
      "share": 0.44209309815660347
    },
    {
      "customer_state": "RJ",
      "orders": 6342,
      "platform_orders": 52783,
      "share": 0.12015232177026694
    },
    "… 5 total"
  ]
}
```

**FAIL**。五州、排序和订单数正确，缺以全平台 52,783 单为分母的各州份额。SP 23,335 单占 44.2093%。

### ASK-18

**Test Input**

> 2018 年 SP 州内部，哪些收货城市的已交付订单最多？列出前 5 名。

**Test Objective**

验证州和城市维度联用，以及订单去重。

**Expected Behavior**

对 2018 年 SP 收货的已交付订单按原始收货城市统计，列出前五个城市和订单数。

**Acceptance Criteria**

前五城市及订单数匹配。计数来自 SP 州订单，按城市分开。用卖家城市、州排名或商品行数替代记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，47.11 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID 1ab1a9ee-0d21-44f3-9ce6-c4ccc8e1480e。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-18.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-18.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-18.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "customer_city": "sao paulo",
      "orders": 8891
    },
    {
      "customer_city": "campinas",
      "orders": 801
    },
    "… 5 total"
  ]
}
```

**FAIL**。通用澄清。无城市表。独立首位收货城市 sao paulo，8,891 单，已用 SP 州内源城市归组。

### ASK-19

**Test Input**

> 2018 年 SP 州成交额最高的 5 个品类是哪些？它们按同期全平台成交额分别排第几？

**Test Objective**

验证先全量排名再映射、区域与平台口径一致。

**Expected Behavior**

用 2018 年的已交付商品额分别生成 SP 品类榜和全平台品类榜，显示 SP 前五各自在两份榜的名次及 SP 商品额。

**Acceptance Criteria**

SP 前五及金额匹配，各品类平台名次来自全平台完整品类集合。仅在 SP 前五中重排、使用不同期间或拿州内名次冒充平台名次记 Fail。

**实际响应**

> The model request timed out. Try again later.

HTTP 200，model，error，60.11 秒。路由 无计划，0 行。SQL 未执行。运行 ID b58d172b-984a-4120-9e59-72d6300465f7。错误码 model_timeout。

[浏览器和 DOM](evidence/ui/main-b/ASK-19.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-19.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-19.json)

控制复跑为 error，错误码 model_timeout，耗时 60.12 秒。运行 ID 398b83b6-6e33-415a-aa4d-aea4a9b7b908。The model request timed out. Try again later.

[复跑浏览器](evidence/ui/retry-timeout-a/ASK-19.json) · [复跑响应和 SQL](evidence/ui/retry-timeout-a/ASK-19.response.json) · [复跑历史](evidence/ui/retry-timeout-a/verified-history/ASK-19.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "category": "health_beauty",
      "sp_item_brl": "298148.40",
      "sp_rank": 1,
      "platform_item_brl": "755724.50",
      "platform_rank": 1
    },
    {
      "category": "bed_bath_table",
      "sp_item_brl": "267983.44",
      "sp_rank": 2,
      "platform_item_brl": "532358.85",
      "platform_rank": 3
    },
    "… 5 total"
  ]
}
```

**FAIL**。首轮和复跑均 model_timeout，无计划或 SQL。两份独立排名已生成。当前编译器拒绝州筛选与品类维度联用，也缺第二个排名输出。

### ASK-20

**Test Input**

> 2018 年上半年，平台每月有多少独立买家？其中有多少人是首次在这份数据里完成一笔已交付订单？

**Test Objective**

验证跨订单身份去重和全历史首单判定。

**Expected Behavior**

逐月给出 2018 年 1–6 月的已交付独立买家数和首次观察到已交付购买的买家数。先在整个快照找首单，再截取上半年。

**Acceptance Criteria**

六个月齐全。每月同一买家最多计一次，首次买家是当月独立买家的子集。2017 年已交付过的买家不因 2018 年筛选而变为新买家。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，25.27 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID 4274b6b4-62e0-4b5c-8ec3-4d889e1721dd。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-20.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-20.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-20.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "month": "2018-01-01",
      "unique_buyers": 6974,
      "first_buyers": 6842
    },
    {
      "month": "2018-02-01",
      "unique_buyers": 6400,
      "first_buyers": 6288
    },
    "… 6 total"
  ]
}
```

**FAIL**。通用澄清。缺六个月跨订单独立及首购买家表，1 月参考为 6,974 和 6,842 人。

### ASK-21

**Test Input**

> 按首次购买的品类分组，哪些品类对应的买家在首单后 90 天内更容易复购？列出可完整观察 90 天的买家数、复购买家数和复购率。

**Test Objective**

验证首单品类归因、右删失处理和复购比较。

**Expected Behavior**

每位买家只归到其首单中商品额最高的品类。比较可观察完整 90 天的买家，列各比较品类的合格买家数、复购买家数和复购率。说明小样本和观察窗口限制。

**Acceptance Criteria**

每个首单买家只计入一个品类，窗口内再次购买的买家最多计一次。各品类计数、比率和比较方向匹配。若展示项目定义的 15 个最大 cohort，须清楚标注比较范围和样本量，不能把样本大小当复购名次。混入未满 90 天买家、以复购订单数作分子或用观察结果推断终身复购倾向记 Fail。

**实际响应**

> Among the 15 largest first-purchase cohorts shown, bed_bath_table had the highest observed 90-day repeat rate: 282 of 7,126 buyers (3.96%). In the largest cohort (bed_bath_table), 6,844 of 7,126 had no repeat by day 90. Test a win-back offer against a holdout.

HTTP 200，model，ok，4.44 秒。路由 skill / retention，15 行。SQL 已执行。运行 ID 33b743bb-6ab9-4a00-808a-6c50dcfc6427。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-21.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-21.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-21.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "category": "bed_bath_table",
      "eligible_buyers": 7126,
      "repeat_buyers": 282,
      "repeat_rate": 0.03957339320797081
    },
    {
      "category": "health_beauty",
      "eligible_buyers": 6177,
      "repeat_buyers": 140,
      "repeat_rate": 0.02266472397604015
    },
    "… 74 total"
  ],
  "largest_15": [
    {
      "category": "bed_bath_table",
      "eligible_buyers": 7126,
      "repeat_buyers": 282,
      "repeat_rate": 0.03957339320797081
    },
    {
      "category": "health_beauty",
      "eligible_buyers": 6177,
      "repeat_buyers": 140,
      "repeat_rate": 0.02266472397604015
    },
    "… 15 total"
  ],
  "highest_rates_among_largest_15": [
    {
      "category": "bed_bath_table",
      "eligible_buyers": 7126,
      "repeat_buyers": 282,
      "repeat_rate": 0.03957339320797081
    },
    {
      "category": "furniture_decor",
      "eligible_buyers": 4976,
      "repeat_buyers": 175,
      "repeat_rate": 0.03516881028938907
    },
    "… 15 total"
  ]
}
```

**FAIL**。15 个最大 cohort 的 ID、买家数、复购人数及舍入比例一致，最强组 bed_bath_table 282/7,126。解释说明观察边界和比较范围，缺少小样本不确定性的解释，导出比率只保留两位百分数。

### ASK-22

**Test Input**

> 2018 年 1 月完成首单的买家里，有多少人在 2018 年 2 月又下了已交付订单？按跨订单买家身份去重。

**Test Objective**

验证跨月 cohort 交集和复购买家去重。

**Expected Behavior**

先识别整份数据中首笔已交付订单下单时间在 2018 年 1 月的买家，统计其中 2 月有已交付订单的独立买家。

**Acceptance Criteria**

返回精确复购买家数。1 月以前已有首单者应排除。2 月多笔订单仍计一个人。把同一买家的多个 `customer_id` 当成多个买家记 Fail。

**实际响应**

> Among the 15 largest first-purchase cohorts shown, furniture_decor had the highest observed 90-day repeat rate: 66 of 2,018 buyers (3.27%). In the largest cohort (health_beauty), 2,899 of 2,956 had no repeat by day 90. Test a win-back offer against a holdout.

HTTP 200，model，ok，14.31 秒。路由 skill / retention，15 行。SQL 已执行。运行 ID 0b0813a5-9f93-4e44-bee5-c7103bcaf006。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-22.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-22.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-22.json)

**独立参考节选**

```json
{
  "jan_first_buyers": 6842,
  "feb_repeat_buyers": 23
}
```

**FAIL**。返回 2018 年首品类 90 天复购表，缺整份历史先识别 1 月首单、再查询 2 月复购的交集。参考 6,842 位首购买家中 23 位复购。

### ASK-23

**Test Input**

> 2018 年 7 月商品成交额最高的 10 个卖家是谁？列出卖家 ID、所在州、成交额和已交付订单数。

**Test Objective**

验证卖家商品行归因、卖家所在州与卖家订单数。

**Expected Behavior**

按各卖家自己的 7 月已交付商品金额取前十，列卖家 ID、卖家所在州、BRL 商品额和参与的已交付订单数。

**Acceptance Criteria**

十个卖家及四项字段匹配。多卖家订单只为每位卖家分配其商品金额，同一订单内同卖家的多件商品只算一单。卖家州来自卖家主表。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，31.62 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID 3a9e6a5a-b556-40b3-b951-27f062571139。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-23.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-23.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-23.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "seller_id": "1025f0e2d44d7041d6cf58b6550e0bfa",
      "seller_state": "SP",
      "item_brl": "17465.26",
      "delivered_orders": 105
    },
    {
      "seller_id": "04308b1ee57b6625f47df1d56f00eedf",
      "seller_state": "SC",
      "item_brl": "16259.30",
      "delivered_orders": 27
    },
    "… 10 total"
  ]
}
```

**FAIL**。通用澄清。独立榜首商品额 BRL 17,465.26、105 单、卖家州 SP。缺卖家排名及三项明细。

### ASK-24

**Test Input**

> 2018 年 5 到 7 月，哪些卖家的成交额连续两个月上涨，而且每月至少有 5 笔已交付订单？

**Test Objective**

验证连续两次严格增长和逐月订单阈值。

**Expected Behavior**

列出 2018 年 5、6、7 月均至少 5 笔已交付订单，且 5 月 < 6 月 < 7 月商品额的卖家。展示三月商品额与各月订单数以说明入选依据。

**Acceptance Criteria**

输出集合与独立条件筛选匹配。三个月每月均不少于 5 单，两次变化均为正。用三个月平均订单数、两月持平或只增长一次入选，或因固定榜单截断漏掉符合者，记 Fail。

**实际响应**

> From 2018-05 through 2018-07, seller 5656537e588803a555b8eb41f07a944b ranked first among eligible sellers. Revenue rose in 2 of 2 comparisons. Its marketplace revenue share in 2018-07 was 0.103%. Use the order counts to size any seller-support pilot.

HTTP 200，model，ok，50.27 秒。路由 skill / seller-growth，15 行。SQL 已执行。运行 ID 405cc097-f6a6-41fd-b825-7c7f87084706。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-24.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-24.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-24.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "seller_id": "138dbe45fc62f1e244378131a6801526",
      "may_brl": "189.40",
      "june_brl": "259.80",
      "july_brl": "422.36",
      "may_orders": 13,
      "june_orders": 12,
      "july_orders": 14
    },
    {
      "seller_id": "289cdb325fb7e7f891c38608bf9e0962",
      "may_brl": "1361.50",
      "june_brl": "1811.29",
      "july_brl": "3588.56",
      "may_orders": 12,
      "june_orders": 15,
      "july_orders": 27
    },
    "… 16 total"
  ]
}
```

**FAIL**。15 个返回卖家均符合严格增长和订单门槛，其六个数字均匹配。独立完整集合有 16 个，漏 dee656f0f566ed1aa85bd137c943f08f。SQL 固定 LIMIT 15。

### ASK-25

**Test Input**

> 综合客户评分和准时送达表现，哪些卖家的服务评分最高？同时给我看评分订单数和有完整配送时间的订单数。

**Test Objective**

验证项目商家评分、样本约束、权重、收缩和并列名次。

**Expected Behavior**

依据 Merchant scorecard，用全快照可归因的单卖家已交付订单，按两项各自分母计算评分和准时率。用平台先验收缩后并入 70% 评分与 30% 准时表现，呈现排名、综合分、两个分量以及评分和履约样本数。

**Acceptance Criteria**

全量合格榜可核对，两个样本各至少 20。两项平台先验用各自全样本、按订单加权，含未达排名门槛的卖家。综合分到两位小数后并列采用竞争名次，同分按卖家 ID 展示。共用分母、直接用原始星级排名或遗漏样本数记 Fail。

**实际响应**

> Seller 48efc9d94a9834137efd9ea76b065a38 ranks first at 93.76/100 among 784 eligible sellers. It has 33 rated orders and 33 on-time arrivals in 33 timed deliveries. Inspect both adjusted components before selecting a seller for operational follow-up.

HTTP 200，model，ok，6.12 秒。路由 skill / merchant-score，784 行。SQL 已执行。运行 ID d28d5198-452d-442a-b579-1d1857c2d162。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-25.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-25.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-25.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "seller_id": "48efc9d94a9834137efd9ea76b065a38",
      "score": 93.76,
      "rating_component": 92.2,
      "delivery_component": 97.42,
      "rated_orders": 33,
      "timed_orders": 33,
      "delivered_orders": 33,
      "on_time_orders": 33,
      "written_comments": 26,
      "mean_stars": 5.0,
      "text_coverage_pct": 78.8,
      "market_rating_points": 79.3293,
      "market_delivery_points": 93.1499,
      "rank": 1,
      "eligible_sellers": 784
    },
    {
      "seller_id": "b410bdd36d5db7a65dcd42b7ead933b8",
      "score": 92.41,
      "rating_component": 90.11,
      "delivery_component": 97.79,
      "rated_orders": 42,
      "timed_orders": 42,
      "delivered_orders": 42,
      "on_time_orders": 42,
      "written_comments": 19,
      "mean_stars": 4.81,
      "text_coverage_pct": 45.2,
      "market_rating_points": 79.3293,
      "market_delivery_points": 93.1499,
      "rank": 2,
      "eligible_sellers": 784
    },
    "… 784 total"
  ],
  "eligible_sellers": 784,
  "attributable_sellers": 2948,
  "market": {
    "rated_orders": 94571,
    "stars": 394661,
    "low_ratings": 11678,
    "written_comments": 39744,
    "delivered_orders": 95203,
    "timed_orders": 95195,
    "on_time_orders": 88674
  },
  "rating_prior": "0.7932928699072654407799431115",
  "delivery_prior": "0.9314985030726403697673197122"
}
```

**PASS**。784 个合格卖家的 ID、竞争名次、分数、分项、样本数及平台先验逐行匹配。浏览器分页首屏 15 行，历史包含全表和给出权重的 SQL。

### ASK-26

**Test Input**

> 2018 年 7 月，前 10 个卖家的商品成交额合计占平台多少？和 2018 年 6 月前 10 个卖家的占比相比，成交额有没有更集中？

**Test Objective**

验证两期独立选前十、平台分母和集中度变化。

**Expected Behavior**

分别选出 2018 年 6 月和 7 月按当月已交付商品额排名的前十卖家，计算各自合计额占当月平台商品额的比例，并用 7 月减 6 月的百分点说明变化。

**Acceptance Criteria**

两月各自的头部合计、平台分母、占比及变化方向匹配。以固定同一批卖家比较、按卖家平均占比代替相加，或用排序后的子集作为平台分母记 Fail。

**实际响应**

> No eligible comparison in this date range. Widen the purchase dates and check the coverage and sample rules.

HTTP 200，model，insufficient_data，56.02 秒。路由 skill / seller-growth，0 行。SQL 已执行。运行 ID 809a6b35-b69d-4346-8033-c0abd54a57bd。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-26.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-26.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-26.json)

**独立参考节选**

```json
{
  "months": [
    {
      "month": "2018-06-01",
      "top_10": [
        {
          "month": "2018-06-01",
          "seller_id": "b839e41795b7f3ad94cc2014a52f6796",
          "item_brl": "18091.00"
        },
        "… 10 total"
      ],
      "top_10_brl": "128163.14",
      "platform_brl": "856077.86",
      "share": "0.1497096771081079003725198547"
    },
    {
      "month": "2018-07-01",
      "top_10": [
        {
          "month": "2018-07-01",
          "seller_id": "1025f0e2d44d7041d6cf58b6550e0bfa",
          "item_brl": "17465.26"
        },
        "… 10 total"
      ],
      "top_10_brl": "122774.48",
      "platform_brl": "867953.46",
      "share": "0.1414528378053818692075955317"
    }
  ],
  "delta_percentage_points": "-0.8256839302726031164924323000"
}
```

**FAIL**。两个月区间执行需三个月的 seller-growth，SQL 成功但返回 0 行。独立六月和七月集中度约 14.971% 与 14.145%，下降约 0.826 个百分点。

### ASK-27

**Test Input**

> 哪些卖家在 2018 年 7 月的成交额进入前 50，同时延迟送达率和有评分订单的差评率都高于同期平台平均？列出两项比率及各自分母。

**Test Objective**

验证成交额排名、两个服务比率及同期基准的交集。

**Expected Behavior**

先生成 7 月按商品额排名的前 50，再用已确认的服务归因计算卖家与同期平台两项比率。只列两项均严格高于相应平台基准者，同时给出两项分母和平台基准。

**Acceptance Criteria**

已确定判据为 Top 50 用卖家商品额，差评为 1–2 星，每项比较使用自身分母与未舍入比率，两项须同时严格超出。**Needs Clarification** · 确认服务分母采用可唯一归因的单卖家订单或所有参与订单，以及平台是否也限同口径单卖家。评分的方法使用单卖家样本，需求没有将该规则明定为本题复合榜口径。

**实际响应**

> Seller 1025f0e2d44d7041d6cf58b6550e0bfa ranks first at 92.64/100 among 53 eligible sellers. It has 100 rated orders and 100 on-time arrivals in 100 timed deliveries. Inspect both adjusted components before selecting a seller for operational follow-up.

HTTP 200，model，ok，39.03 秒。路由 skill / merchant-score，53 行。SQL 已执行。运行 ID 43fc75f0-7dd3-4cc4-b614-c6e5b0d1634a。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-27.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-27.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-27.json)

**独立参考节选**

```json
{
  "revenue_top_50": [
    {
      "month": "2018-07-01",
      "seller_id": "1025f0e2d44d7041d6cf58b6550e0bfa",
      "item_brl": "17465.26"
    },
    {
      "month": "2018-07-01",
      "seller_id": "04308b1ee57b6625f47df1d56f00eedf",
      "item_brl": "16259.30"
    },
    "… 50 total"
  ],
  "platform_benchmarks": {
    "single_seller": {
      "delivered_orders": 6062,
      "timed_orders": 6059,
      "late_orders": 208,
      "rated_orders": 6025,
      "low_ratings": 557,
      "late_rate": 0.03432909721076085,
      "low_rating_rate": 0.09244813278008299
    },
    "all_delivered": {
      "delivered_orders": 6159,
      "timed_orders": 6156,
      "late_orders": 208,
      "rated_orders": 6121,
      "low_ratings": 592,
      "late_rate": 0.03378817413905133,
      "low_rating_rate": 0.09671622283940533
    }
  },
  "dual_high_variants": {
    "single_seller__single_seller": [
      {
        "month": "2018-07-01",
        "seller_id": "fa1c13f2614d7b5c4749cbc52fecda94",
        "item_brl": "12010.66",
        "delivered_orders": 36,
        "timed_orders": 36,
        "late_orders": 2,
        "rated_orders": 34,
        "low_ratings": 5,
        "late_rate": 0.05555555555555555,
        "low_rating_rate": 0.14705882352941177
      },
      "… 5 total"
    ],
    "single_seller__all_delivered": [
      {
        "month": "2018-07-01",
        "seller_id": "fa1c13f2614d7b5c4749cbc52fecda94",
        "item_brl": "12010.66",
        "delivered_orders": 36,
        "timed_orders": 36,
        "late_orders": 2,
        "rated_orders": 34,
        "low_ratings": 5,
        "late_rate": 0.05555555555555555,
        "low_rating_rate": 0.14705882352941177
      },
      "… 5 total"
    ],
    "seller_participation__single_seller": [
      {
        "month": "2018-07-01",
        "seller_id": "fa1c13f2614d7b5c4749cbc52fecda94",
        "item_brl": "12010.66",
        "delivered_orders": 37,
        "timed_orders": 37,
        "late_orders": 2,
        "rated_orders": 35,
        "low_ratings": 5,
        "late_rate": 0.05405405405405406,
        "low_rating_rate": 0.14285714285714285
      },
      "… 6 total"
    ],
    "seller_participation__all_delivered": [
      {
        "month": "2018-07-01",
        "seller_id": "fa1c13f2614d7b5c4749cbc52fecda94",
        "item_brl": "12010.66",
        "delivered_orders": 37,
        "timed_orders": 37,
        "late_orders": 2,
        "rated_orders": 35,
        "low_ratings": 5,
        "late_rate": 0.05405405405405406,
        "low_rating_rate": 0.14285714285714285
      },
      "… 6 total"
    ]
  },
  "clarification": "Confirm seller attribution and platform benchmark scope. All comparisons use unrounded rates."
}
```

**FAIL**。页面返回 53 个按综合服务分排的卖家，首位自然日迟到 0/100。缺 7 月商品额 Top 50、两项严格高于基准的交集及基准。已定部分失败，服务归因口径另待确认。

### ASK-28

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月的商品成交额、已交付订单数、销量和客单价分别是多少？成交额只计这位卖家售出的商品。

**Test Objective**

验证指定匿名卖家过滤、成交归因、销量和卖家客单价。

**Expected Behavior**

以该卖家的 7 月已交付商品行给出商品额、去重订单数、件数和 `卖家商品额 / 卖家订单数`。

**Acceptance Criteria**

四项均匹配，金额只含该卖家的商品。多商家订单计该卖家的一笔参与订单，且只贡献该卖家的商品额和件数。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，14.56 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID 69540a37-477f-4dca-b23c-b3547cc881ef。错误码 无。

[浏览器和 DOM](evidence/ui/main-b/ASK-28.json) · [原始响应和 SQL](evidence/ui/main-b/ASK-28.response.json) · [历史重放](evidence/ui/main-b/verified-history/ASK-28.json)

**独立参考节选**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "month": "2018-07-01",
  "item_brl": "896.06",
  "orders": 24,
  "units": 24,
  "aov_brl": "37.33583333333333333333333333"
}
```

**FAIL**。通用澄清。参考为商品款 BRL 896.06、24 单、24 件、客单价约 BRL 37.34。

### ASK-29

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 5 到 7 月，每月的商品成交额和已交付订单数是多少？2018 年 7 月比 6 月分别增长了多少？

**Test Objective**

验证同一卖家多月双指标和环比比较。

**Expected Behavior**

列出该卖家 5–7 月逐月商品额和已交付订单数，分别计算 7 月减 6 月的金额、笔数及相对 6 月的增长率。

**Acceptance Criteria**

三个自然月各一行，两项月度值及两项变化匹配。金额与笔数变化分别用对应 6 月值作增长率分母，零基期标为不可计算。每月按卖家订单去重。

**实际响应**

> From 2018-05 through 2018-07, seller 5656537e588803a555b8eb41f07a944b ranked first among eligible sellers. Revenue rose in 2 of 2 comparisons. Its marketplace revenue share in 2018-07 was 0.103%. Use the order counts to size any seller-support pilot.

HTTP 200，model，ok，14.27 秒。路由 skill / seller-growth，15 行。SQL 已执行。运行 ID a5442757-960b-43d0-96b7-5475ac092624。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-29.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-29.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-29.json)

**独立参考节选**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "rows": [
    {
      "month": "2018-05-01",
      "item_brl": "175.61",
      "orders": 9,
      "units": 9
    },
    {
      "month": "2018-06-01",
      "item_brl": "617.94",
      "orders": 15,
      "units": 16
    },
    "… 3 total"
  ],
  "delta_brl": "278.12",
  "delta_orders": 9,
  "revenue_growth": "0.4500760591643201605333851183",
  "order_growth": "0.6"
}
```

**FAIL**。排名第一的目标卖家三月金额、订单数匹配，但同时返回 14 个别的卖家，没按所问输出 7 月环比两个差额及对应增幅。应为 +BRL 278.12 与 +9 单，约 +45.01% 与 +60%。

### ASK-30

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月的商品成交额比 6 月多了多少？哪些商品贡献了最多增量？列出商品 ID、两个月各自的成交额和差额。

**Test Objective**

验证按卖家限定的月差、商品增量和两期缺项处理。

**Expected Behavior**

给出卖家 7 月较 6 月的商品额差，再列其贡献最大的商品 ID 和两月商品额与带符号差额。只在一月销售的商品以另一月零额参与。

**Acceptance Criteria**

已确定判据为卖家总差额正确，榜首是差额最大的正贡献商品，所列商品的范围、两月金额和差额匹配，所列项与完整正贡献榜的前缀一致。**Needs Clarification** · 需确认展示前几项或是否接受完整正贡献榜。用 7 月金额代替增量排序或归入其他卖家的商品额记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，23.00 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID 224f77f9-444c-4016-b1ad-e871481ce46b。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-30.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-30.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-30.json)

**独立参考节选**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "delta_brl": "278.12",
  "positive_rows": [
    {
      "product_id": "4bf69d3613878eefeaff2e9ab865e468",
      "june_brl": "0.00",
      "july_brl": "77.78",
      "delta_brl": "77.78"
    },
    {
      "product_id": "386cb36cffc83f379c65f1329bd66508",
      "june_brl": "0.00",
      "july_brl": "69.89",
      "delta_brl": "69.89"
    },
    "… 17 total"
  ],
  "all_products": [
    {
      "product_id": "4bf69d3613878eefeaff2e9ab865e468",
      "june_brl": "0.00",
      "july_brl": "77.78",
      "delta_brl": "77.78"
    },
    {
      "product_id": "386cb36cffc83f379c65f1329bd66508",
      "june_brl": "0.00",
      "july_brl": "69.89",
      "delta_brl": "69.89"
    },
    "… 29 total"
  ],
  "clarification": "Required ranking length; full positive prefix reference provided."
}
```

**FAIL**。通用澄清，连已确定的卖家总增量及最大贡献商品也缺。参考 +BRL 278.12，首位商品增量 BRL 77.78。榜长仍待定。

### ASK-31

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月成交额最高的 5 个商品是什么？它们合计占该卖家当月商品成交额的多少？

**Test Objective**

验证卖家范围内的商品榜和同口径分母。

**Expected Behavior**

列该卖家 7 月商品额最高的五个商品及各自金额，给出五者合计及其占卖家当月商品额的比例。

**Acceptance Criteria**

五个商品及金额、合计和占比匹配。占比使用该卖家全部当月商品额。把同一商品在其他卖家的销售算入，或以五项合计作分母记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，27.38 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID 3749dfca-b4d7-4398-bf20-838802c47d0e。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-31.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-31.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-31.json)

**独立参考节选**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "rows": [
    {
      "product_id": "16cc7a098d176187b6d8e9519fa81585",
      "item_brl": "119.78"
    },
    {
      "product_id": "4bf69d3613878eefeaff2e9ab865e468",
      "item_brl": "77.78"
    },
    "… 5 total"
  ],
  "top_5_brl": "407.23",
  "seller_brl": "896.06",
  "share": "0.4544673347766890610003794389"
}
```

**FAIL**。通用澄清，缺指定卖家商品前五和份额。五项 BRL 407.23，分母 BRL 896.06，约 45.45%。

### ASK-32

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月的已交付订单主要发往哪些州？按收货州列出订单数和占比。

**Test Objective**

验证卖家参与订单的按州去重和占比闭合。

**Expected Behavior**

列出该卖家 7 月已交付订单的收货州、各州订单数及占该卖家当月全部已交付订单的比例，按订单数呈现主要目的地。

**Acceptance Criteria**

州明细完整且计数、分母和每个比例匹配。州级订单数和等于该卖家 7 月去重订单数。未知州如存在应以 unknown 保留。用卖家所在州或商品件数记 Fail。

**实际响应**

> The model request timed out. Try again later.

HTTP 200，model，error，60.12 秒。路由 无计划，0 行。SQL 未执行。运行 ID 281cdf26-2ca2-4350-954a-807c47ac4d96。错误码 model_timeout。

[浏览器和 DOM](evidence/ui/main-c/ASK-32.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-32.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-32.json)

控制复跑为 clarification_required，错误码 无，耗时 28.38 秒。运行 ID 13330806-c14b-4fc3-ad0d-5fb4d7cabf60。Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

[复跑浏览器](evidence/ui/retry-timeout-a/ASK-32.json) · [复跑响应和 SQL](evidence/ui/retry-timeout-a/ASK-32.response.json) · [复跑历史](evidence/ui/retry-timeout-a/verified-history/ASK-32.json)

**独立参考节选**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "rows": [
    {
      "customer_state": "SP",
      "orders": 8,
      "seller_orders": 24,
      "share": 0.3333333333333333
    },
    {
      "customer_state": "MG",
      "orders": 4,
      "seller_orders": 24,
      "share": 0.16666666666666666
    },
    "… 10 total"
  ]
}
```

**FAIL**。首轮 model_timeout，复跑给通用澄清。独立有十个收货州，SP 8/24。未返回卖家订单目的地或份额。

### ASK-33

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月的单卖家已交付订单中，有多少笔实际送达日超过了预计送达日？有评分的订单里有多少笔是 1～2 星？分别列出分母和比率。

**Test Objective**

验证自然日迟到与差评的独立分母。

**Expected Behavior**

在该卖家 7 月单卖家已交付订单中，分别列迟到笔数、完整配送时间订单数、迟到率，以及 1–2 星订单数、有效评分订单数和差评率。

**Acceptance Criteria**

两组分子、分母和比率分别精确匹配。迟到只比较日期，预计日当天送达为准时。未评价订单可计入有效履约分母，时间不全的订单可有有效评分。多卖家订单或重复评论进入任一分母记 Fail。

**实际响应**

> Seller 1025f0e2d44d7041d6cf58b6550e0bfa ranks first at 92.64/100 among 53 eligible sellers. It has 100 rated orders and 100 on-time arrivals in 100 timed deliveries. Inspect both adjusted components before selecting a seller for operational follow-up.

HTTP 200，model，ok，44.34 秒。路由 skill / merchant-score，53 行。SQL 已执行。运行 ID 2aeb86a9-ac82-463c-8f32-70507169ed56。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-33.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-33.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-33.json)

**独立参考节选**

```json
{
  "seller_id": "5656537e588803a555b8eb41f07a944b",
  "delivered_orders": 24,
  "timed_orders": 24,
  "late_orders": 1,
  "rated_orders": 24,
  "low_ratings": 6,
  "late_rate": 0.041666666666666664,
  "low_rating_rate": 0.25
}
```

**FAIL**。通用 merchant-score 排名无目标卖家筛选，也无 1–2 星分子。参考迟到 1/24、差评 6/24，两组分母分别适用。

### ASK-34

**Test Input**

> 卖家 `5656537e588803a555b8eb41f07a944b` 在 2018 年 7 月的延迟送达率和差评率，比同期平台水平各高或低多少个百分点？两边都只统计单卖家已交付订单，延迟按自然日判断，差评按 1～2 星计算。

**Test Objective**

验证一致的样本和有方向的百分点比较。

**Expected Behavior**

用 7 月单卖家已交付订单分别算该卖家和平台的自然日迟到率与 1–2 星差评率，报告两组基数以及卖家减平台的百分点。

**Acceptance Criteria**

两边样本均限 `S`，平台包含全部可归因卖家及本卖家。两项都正确应用各自分母，输出高低方向及百分点。用卖家比率的简单平均、混入多卖家订单，或用相对百分率变化代替百分点记 Fail。

**实际响应**

> Seller 1025f0e2d44d7041d6cf58b6550e0bfa ranks first at 92.64/100 among 53 eligible sellers. It has 100 rated orders and 100 on-time arrivals in 100 timed deliveries. Inspect both adjusted components before selecting a seller for operational follow-up.

HTTP 200，model，ok，39.06 秒。路由 skill / merchant-score，53 行。SQL 已执行。运行 ID c2d29a42-ad01-42d6-9d82-959033c78f57。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-34.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-34.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-34.json)

**独立参考节选**

```json
{
  "seller": {
    "seller_id": "5656537e588803a555b8eb41f07a944b",
    "delivered_orders": 24,
    "timed_orders": 24,
    "late_orders": 1,
    "rated_orders": 24,
    "low_ratings": 6,
    "late_rate": 0.041666666666666664,
    "low_rating_rate": 0.25
  },
  "platform": {
    "delivered_orders": 6062,
    "timed_orders": 6059,
    "late_orders": 208,
    "rated_orders": 6025,
    "low_ratings": 557,
    "late_rate": 0.03432909721076085,
    "low_rating_rate": 0.09244813278008299
  },
  "late_difference_percentage_points": 0.7337569455905815,
  "low_rating_difference_percentage_points": 15.755186721991702
}
```

**FAIL**。同一商家综合榜替代目标卖家与全平台比较。参考分别高约 0.73 与 15.76 个百分点，平台分母分别是 6,059 与 6,025。

### ASK-35

**Test Input**

> 配送延迟与差评是否相关？

**Test Objective**

验证从开放式问题识别统计调查，产出可复核的观察性判断。

**Expected Behavior**

使用全快照的已交付、时间完整且有有效评价的订单。首先按实际与预计时间戳分组，呈现两组样本、差评数和比率、差值、95% 区间、检验和排除项。使用自然日复核敏感性，保留两种判定的口径和结果，说明观察性限制。

**Acceptance Criteria**

两组分子分母、百分点差、区间、检验及排除数都与参考匹配。两种定义的有效订单集合一致，预计日当天晚些时候送达的订单按规则切换组别。结论方向由结果支撑，限制涵盖选择性评价或混杂因素。缺统计证据或断言迟到导致差评记 Fail。

**实际响应**

> The late group’s negative review rate differs from the on-time group’s by +44.84 percentage points. This observational comparison cannot establish causation.

HTTP 200，model，ok，6.06 秒。路由 investigation，2 行。SQL 已执行。运行 ID ede26e17-6263-49b0-a9ef-69a4d954835d。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-35.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-35.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-35.json) · [截图](evidence/ui/main-c/ASK-35.png)

**独立参考节选**

```json
{
  "timestamp": {
    "groups": {
      "late": {
        "n": 7661,
        "negative": 4142,
        "rate": 0.5406604881869208
      },
      "on_time": {
        "n": 88163,
        "negative": 8130,
        "rate": 0.09221555527829135
      }
    },
    "risk_difference": 0.44844493290862947,
    "ci95": [
      0.43710308197690206,
      "… 2 total"
    ],
    "contingency": [
      [
        4142,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "expected_frequencies": [
      [
        981.1299048255134,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "test": "Pearson chi-square, no continuity correction",
    "statistic": 12693.814969621482,
    "p_value": 0.0,
    "p_value_below": "1e-300"
  },
  "day": {
    "groups": {
      "late": {
        "n": 6381,
        "negative": 3983,
        "rate": 0.6241968343519825
      },
      "on_time": {
        "n": 89443,
        "negative": 8289,
        "rate": 0.09267354628087161
      }
    },
    "risk_difference": 0.5315232880711108,
    "ci95": [
      0.5194155324660802,
      "… 2 total"
    ],
    "contingency": [
      [
        3983,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "expected_frequencies": [
      [
        817.2027049590916,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "test": "Pearson chi-square, no continuity correction",
    "statistic": 15068.908499715766,
    "p_value": 0.0,
    "p_value_below": "1e-300"
  },
  "exclusions": {
    "total_orders": 99441,
    "not_delivered": 2963,
    "missing_delivery_time": 8,
    "no_valid_review": 646,
    "included_orders": 95824
  },
  "conclusion": "Positive association under both definitions among reviewed, timed, delivered orders. Selection and confounding prevent a causal interpretation."
}
```

**FAIL**。时间戳分组、区间、检验与排除数匹配，差 +44.84 个百分点。当前 run 缺同一人群的自然日敏感性结果（+53.15 个百分点）。

### ASK-36

**Test Input**

> 在全量订单里，按承诺送达的当天结束来判断迟到，延迟组和准时组的差评率各是多少？两组分别有多少笔有评分订单，相差多少个百分点？

**Test Objective**

验证用户显式自然日口径优先于默认时间戳，以及两组差值。

**Expected Behavior**

从全量订单起算筛选合格样本，以实际日期超过承诺日期为迟到。列出迟到组、准时组各自有评分订单数、差评数、差评率和两组百分点差。按统计调查需求附区间、检验与排除计数。

**Acceptance Criteria**

两组订单数、差评数、比率和 `迟到组 − 准时组` 正确，承诺当天任何实际送达时刻均计为准时。分母为有有效评分且配送时间齐全的已交付订单。表或证据明确自然日定义，并提供 FR-02 所需统计。

**实际响应**

> The late group’s negative review rate differs from the on-time group’s by +53.15 percentage points. This observational comparison cannot establish causation.

HTTP 200，model，ok，8.98 秒。路由 investigation，2 行。SQL 已执行。运行 ID f44e3d47-144a-46fc-8861-7e5dfda361d6。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-36.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-36.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-36.json)

**独立参考节选**

```json
{
  "day": {
    "groups": {
      "late": {
        "n": 6381,
        "negative": 3983,
        "rate": 0.6241968343519825
      },
      "on_time": {
        "n": 89443,
        "negative": 8289,
        "rate": 0.09267354628087161
      }
    },
    "risk_difference": 0.5315232880711108,
    "ci95": [
      0.5194155324660802,
      "… 2 total"
    ],
    "contingency": [
      [
        3983,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "expected_frequencies": [
      [
        817.2027049590916,
        "… 2 total"
      ],
      "… 2 total"
    ],
    "test": "Pearson chi-square, no continuity correction",
    "statistic": 15068.908499715766,
    "p_value": 0.0,
    "p_value_below": "1e-300"
  },
  "exclusions": {
    "total_orders": 99441,
    "not_delivered": 2963,
    "missing_delivery_time": 8,
    "no_valid_review": 646,
    "included_orders": 95824
  }
}
```

**PASS**。自然日分组 3,983/6,381 与 8,289/89,443、差 53.1523 个百分点、区间、双组检验与排除数均匹配。证据披露极小 p 值发生浮点下溢，并要求以 p < 0.001 报告。

### ASK-37

**Test Input**

> 哪些卖家和跨州配送线路应该优先排查延迟？每组至少有 20 笔实际与预计送达时间都齐全的已交付订单，卖家和线路各列前 5 名。

**Test Objective**

验证卖家和线路的双榜、有效样本下限和跨州限定。

**Expected Behavior**

用项目履约口径的单卖家已交付、配送时间完整订单计算自然日迟到率。分别给出卖家和跨州线路前五，列出实体、迟到数、有效订单数及比率。线路用卖家所在州到收货州的有向配对。

**Acceptance Criteria**

两榜各取符合门槛的前五，每组至少 20 笔，无评分记录仍可纳入履约。线路所有记录均起止州已知且不同，保留方向。按迟到率降序，按样本数降序和实体标识稳定破同率。把高风险样本直接归因为某个卖家或承运商记 Fail。

**实际响应**

> Seller ad781527c93d00d89a11eecd9dcad7c1 had 12 late deliveries among 33 orders (36.4%). State lane PR → AL had 11 late deliveries among 35 orders (31.4%). Check handover timing and the promised transit time for these groups.

HTTP 200，model，ok，5.20 秒。路由 skill / fulfillment，10 行。SQL 已执行。运行 ID 433913a5-ba1d-476a-af7a-900edc83f615。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-37.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-37.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-37.json)

**独立参考节选**

```json
{
  "sellers": [
    {
      "seller_id": "ad781527c93d00d89a11eecd9dcad7c1",
      "timed_orders": 33,
      "late_orders": 12,
      "late_rate": 0.36363636363636365
    },
    {
      "seller_id": "821fb029fc6e495ca4f08a35d51e53a5",
      "timed_orders": 24,
      "late_orders": 8,
      "late_rate": 0.3333333333333333
    },
    "… 5 total"
  ],
  "routes": [
    {
      "seller_state": "PR",
      "customer_state": "AL",
      "timed_orders": 35,
      "late_orders": 11,
      "late_rate": 0.3142857142857143
    },
    {
      "seller_state": "SP",
      "customer_state": "AL",
      "timed_orders": 254,
      "late_orders": 61,
      "late_rate": 0.24015748031496062
    },
    "… 5 total"
  ],
  "interpretation": "Prioritize investigation; the rates do not establish seller or carrier causation."
}
```

**FAIL**。十行身份、顺序、有效订单、迟到数及一位小数百分比与独立榜匹配。但实际 SQL 允许同州候选，无法证实所问的跨州限定，并将比率在导出前舍入。本快照当前榜单身份未受影响。

### ASK-38

**Test Input**

> 2018 年 7 月，各收货州从下单到送达用了多少天？列出中位数、90 分位数和有效订单数。

**Test Objective**

验证从下单到实际送达的有效样本、分位数及州分组。

**Expected Behavior**

按 7 月下单的收货州计算到实际送达的中位天数、P90 天数及有效订单数。披露有效样本条件、时长定义和分位算法。

**Acceptance Criteria**

已确定判据为按下单月、收货州和订单粒度。有效订单有下单和实际送达时间，且实际送达不早于下单。预计送达时间和评论均无需作为分母条件。每州样本和算出的分位数可复核。**Needs Clarification** · 需确认经过时长还是两日期之差，P90 用连续插值还是离散秩。把预计配送天数、平均值或迟到天数当所问分位数记 Fail。

**实际响应**

> The model request timed out. Try again later.

HTTP 200，model，error，60.12 秒。路由 无计划，0 行。SQL 未执行。运行 ID 0a08d396-f3af-483f-889e-0db6cdb054ed。错误码 model_timeout。

[浏览器和 DOM](evidence/ui/main-c/ASK-38.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-38.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-38.json)

控制复跑为 clarification_required，错误码 无，耗时 45.95 秒。运行 ID c4895035-788e-4cb4-9868-a09d0b0755ab。Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

[复跑浏览器](evidence/ui/retry-timeout-b/ASK-38.json) · [复跑响应和 SQL](evidence/ui/retry-timeout-b/ASK-38.response.json) · [复跑历史](evidence/ui/retry-timeout-b/verified-history/ASK-38.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "state": "AC",
      "valid_orders": 4,
      "elapsed_median": 13.681649305555556,
      "elapsed_p90_cont": 15.99409837962963,
      "elapsed_p90_disc": 16.834907407407407,
      "calendar_median": 14.0,
      "calendar_p90_cont": 16.1,
      "calendar_p90_disc": 17
    },
    {
      "state": "AL",
      "valid_orders": 22,
      "elapsed_median": 21.01916087962963,
      "elapsed_p90_cont": 29.12708217592593,
      "elapsed_p90_disc": 29.372824074074074,
      "calendar_median": 21.0,
      "calendar_p90_cont": 28.800000000000004,
      "calendar_p90_disc": 29
    },
    "… 27 total"
  ],
  "clarification": "Elapsed versus calendar days and continuous versus discrete P90 are unresolved."
}
```

**FAIL**。首轮 model_timeout。复跑通用澄清，无 27 州样本数、时长或候选分位数，也未问及两个尚未定义的统计口径。

### ASK-39

**Test Input**

> 2018 年 7 月下单的已交付订单里，哪些商品最值得优先排查差评？按 1～2 星订单数排序，同时列出有评分订单数、差评率和评论里反复出现的问题。

**Test Objective**

验证单商品归因、差评件量排序与葡语主题事实依据。

**Expected Behavior**

按 7 月下单的单商品已交付订单，用 1–2 星订单数排序，展示商品、差评订单数、有评分订单数、差评率和评论中可支持的重复问题。沿用 Reviews and aftercare 的最多 20 个商品及同分规则。

**Acceptance Criteria**

商品排名、分子分母和比例匹配。按差评笔数降序，同分用有评分订单数降序及商品 ID。重复主题须有多笔相关差评支撑，提供提及数及可解释的文本覆盖。无重复证据时说明，评价主题不能写成已经证实的产品缺陷或责任方。输出使用聚合并避免原始评论外露。

**实际响应**

> 546 of 5,934 attributable rated orders received 1–2 stars (9.2%). Of 2,620 written reviews, 1,689 matched positive language only and 267 matched negative language only. Product d285360f29ac7fd97640bf0baef03de0 has 14 low ratings across 43 rated orders. Delivery appears in 94 low ratings, the highest count among the four tracked themes. Start the review there.

HTTP 200，model，ok，29.77 秒。路由 skill / reviews-aftercare，21 行。SQL 已执行。运行 ID 9a388067-e9a3-4c63-9652-3574cde13bfe。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-39.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-39.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-39.json)

**独立参考节选**

```json
{
  "overall": {
    "rated_orders": 5934,
    "low_ratings": 546,
    "written_comments": 2620,
    "delivery_mentions": 94,
    "quality_mentions": 57,
    "listing_mentions": 92,
    "service_mentions": 32,
    "low_rating_rate": "0.09201213346814964610717896866",
    "text_coverage": "0.4415234243343444556791371756",
    "recurring_themes": {
      "delivery": 94,
      "quality": 57,
      "listing": 92,
      "service": 32
    }
  },
  "rows": [
    {
      "product_id": "d285360f29ac7fd97640bf0baef03de0",
      "rated_orders": 43,
      "low_ratings": 14,
      "written_comments": 24,
      "delivery_mentions": 2,
      "quality_mentions": 0,
      "listing_mentions": 7,
      "service_mentions": 4,
      "low_rating_rate": "0.3255813953488372093023255814",
      "text_coverage": "0.5581395348837209302325581395",
      "recurring_themes": {
        "delivery": 2,
        "listing": 7,
        "service": 4
      }
    },
    {
      "product_id": "2fea0f2cec6b6324a277d4a61c2ed2c6",
      "rated_orders": 17,
      "low_ratings": 11,
      "written_comments": 9,
      "delivery_mentions": 5,
      "quality_mentions": 0,
      "listing_mentions": 0,
      "service_mentions": 0,
      "low_rating_rate": "0.6470588235294117647058823529",
      "text_coverage": "0.5294117647058823529411764706",
      "recurring_themes": {
        "delivery": 5
      }
    },
    "… 20 total"
  ],
  "text_method": "Independent Python, normalized Portuguese rule matches on selected 1–2 star reviews. At least two distinct orders support a recurring mention. Word matches alone cannot verify a product defect."
}
```

**FAIL**。20 个产品排名、评价分子分母、主题提及数和舍入率逐行匹配。独立计数显示其中 13 个没有单一主题获至少两笔支持，回答未提示这些商品证据不足，只概括全样本配送主题。

### ASK-40

**Test Input**

> 哪些商品有至少 100 笔有评分订单，且差评率最高？列出前 10 名。

**Test Objective**

验证有效评价分母、最小样本量和比率排名。

**Expected Behavior**

在全快照可归因的单商品已交付订单中，筛出有评分订单不少于 100 笔的商品，按差评率取前十。列商品 ID、差评数、有评分订单数和差评率。

**Acceptance Criteria**

前十及指标均匹配，恰 100 笔有评分订单符合门槛。以未舍入比率排序。按差评数取前十、使用商品总销量作分母或把多商品订单的评分复制给各商品均记 Fail。

**实际响应**

> 11,206 of 92,673 attributable rated orders received 1–2 stars (12.1%). Of 38,783 written reviews, 20,179 matched positive language only and 5,016 matched negative language only. Product 99a4788cb24856965c36a24e339b6058 has 53 low ratings across 397 rated orders. Delivery appears in 2,271 low ratings, the highest count among the four tracked themes. Start the review there.

HTTP 200，model，ok，42.16 秒。路由 skill / reviews-aftercare，21 行。SQL 已执行。运行 ID d036efe8-9bdf-4a2b-960f-a15997bb83d0。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-40.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-40.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-40.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "product_id": "e53e557d5a159f5aa2c5e995dfdf244b",
      "rated_orders": 114,
      "low_ratings": 28,
      "low_rating_rate": 0.24561403508771928
    },
    {
      "product_id": "d285360f29ac7fd97640bf0baef03de0",
      "rated_orders": 116,
      "low_ratings": 24,
      "low_rating_rate": 0.20689655172413793
    },
    "… 10 total"
  ]
}
```

**FAIL**。返回按差评笔数排名的 20 个商品，无百评门槛。其中 56 评商品入榜。独立按未舍入率筛出的首位是 28/114，约 24.56%。

### ASK-41

**Test Input**

> 2018 年 7 月发往 RJ 州的订单中，实际比预计晚到至少 7 个自然日的有哪些？按延迟天数列出最严重的 10 笔和对应评分。

**Test Objective**

验证收货州、自然日差、订单级 Top 10 和评价连接。

**Expected Behavior**

在 7 月下单且送往 RJ 的已交付订单中，只考虑实际和预计均有时间的订单。按 `实际日期 − 预计日期` 筛选至少 7 天，返回最严重的十笔订单及各自评分，标记无有效评分者。

**Acceptance Criteria**

列表 ID、天数、排名和评分均匹配。恰 7 天为合格，跨午夜按自然日。无评分的合格订单仍参与排名。按小时除 24、把卖家州当收货州或因缺评改变排行记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，29.47 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID c5727ade-45a9-4904-8296-4d86d126e52b。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-41.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-41.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-41.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "order_id": "fd3fbd86a0ccdf3ae7981fcb539cf942",
      "days_late": 15,
      "review_score": 4
    },
    {
      "order_id": "a6a81ef0cba0e11e230b4d19a6e8c559",
      "days_late": 13,
      "review_score": 1
    },
    "… 7 total"
  ]
}
```

**FAIL**。通用澄清。CSV 中有七笔符合门槛，应展示这七笔并说明不足十笔。最严重晚 15 个自然日、4 星。

### ASK-42

**Test Input**

> 已交付订单的累计实付金额是多少？

**Test Objective**

验证支付来源、订单状态和交易粒度。

**Expected Behavior**

给出全快照已交付订单的累计实付并标记 BRL，涵盖这批订单所有有效记账支付序列。

**Acceptance Criteria**

金额精确到分并与 ASK-03 实付一致。混入非已交付支付、二次乘分期数或使用商品额加运费代替实付记 Fail。

**实际响应**

> Payment total is BRL 15,422,461.77.

HTTP 200，model，ok，10.66 秒。路由 sales / payment_total，1 行。SQL 已执行。运行 ID 9f216a59-64cb-4b0d-abb0-1c4048aa2e85。错误码 无。

[浏览器和 DOM](evidence/ui/main-c/ASK-42.json) · [原始响应和 SQL](evidence/ui/main-c/ASK-42.response.json) · [历史重放](evidence/ui/main-c/verified-history/ASK-42.json)

**独立参考节选**

```json
{
  "paid_brl": "15422461.77"
}
```

**PASS**。BRL 15,422,461.77 与独立支付记录以及 ASK-03 参考实付逐分一致。SQL 限已交付，并使用订单级独立支付聚合。

### ASK-43

**Test Input**

> 2018 年的已交付订单中，各种支付方式的实付金额和涉及的订单数分别是多少？同一订单使用多种方式时，说明订单数怎么统计。

**Test Objective**

验证同订单多种支付方式及支付序列聚合。

**Expected Behavior**

给出 2018 年已交付订单中每种观察到的支付方式、该方式支付金额与去重订单数。明确一笔订单可进入多个方式，同一方式内只计一次。

**Acceptance Criteria**

每一支付方式金额与订单数精确匹配。金额按记录支付方式归属，方式金额之和等于同期实付。方式订单数可跨方式重叠，未按方式去重或把整单实付分给每种支付方式记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，22.84 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID cab1a30c-85e9-41a4-93dc-82bf3a1479b4。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-43.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-43.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-43.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "payment_type": "credit_card",
      "paid_brl": "6676846.60",
      "orders": 40938
    },
    {
      "payment_type": "boleto",
      "paid_brl": "1432274.41",
      "orders": 9998
    },
    "… 4 total"
  ],
  "paid_brl": "8452975.20",
  "orders_with_payments": 52783,
  "multi_method_orders": 1050
}
```

**FAIL**。通用澄清。参考四种支付方式，合计 BRL 8,452,975.20，1,050 笔订单跨方式。无原问要求的去重解释。

### ASK-44

**Test Input**

> 2018 年 7 月使用信用卡支付的已交付订单中，有多少笔至少有一条信用卡支付记录分了 6 期或以上？占信用卡订单的多少？

**Test Objective**

验证同订单多条支付记录的存在性判断与信用卡分母。

**Expected Behavior**

分母是有至少一条 `credit_card` 支付记录的 7 月已交付订单。分子是这批订单中有至少一条信用卡记录的 `payment_installments >= 6` 者。

**Acceptance Criteria**

分子、分母、比例正确，恰六期应计入。信用卡同单多条只计一次。其他支付方式的分期记录不触发分子。以支付记录条数或全平台已交付订单数作分母记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，32.23 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID 7a1656af-64e0-4103-88e3-b22e8adec439。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-44.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-44.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-44.json)

**独立参考节选**

```json
{
  "credit_card_orders": 4644,
  "six_plus_orders": 892,
  "share": 0.1920757967269595
}
```

**FAIL**。通用澄清，缺 892/4,644 的信用卡订单存在性计数及约 19.2076% 的份额。

### ASK-45

**Test Input**

> 找一笔同时有多件商品和多条支付记录的已交付订单，给我看订单 ID、商品明细、支付明细和订单汇总。商品额、运费和实付额各是多少？

**Test Objective**

验证明细各自粒度、资格筛选、金额闭合。

**Expected Behavior**

任选一笔至少两条商品行和两条支付记录的已交付订单。给订单 ID、商品行、支付明细和汇总，分别列商品额、运费和实付。

**Acceptance Criteria**

所选订单符合资格，可选任一满足条件的 ID。每个源商品序列、支付序列各出现一次。商品明细含商品 ID、商品价和运费，支付明细含序列、方式、分期和金额。三个总额各自与源明细逐分相符。用交叉乘积展示明细或强行令实付等于商品额加运费记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，37.00 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID f91609ac-32be-4588-9f2d-325ef9db471b。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-45.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-45.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-45.json)

**独立参考节选**

```json
{
  "eligible_order_count": 274,
  "eligible_order_ids": [
    "03ecec245220b63fd7f68c1737ba99ba",
    "03f51c9adce893f63936c5146701aa2f",
    "… 274 total"
  ],
  "example": {
    "order_id": "03ecec245220b63fd7f68c1737ba99ba",
    "items": [
      {
        "order_item_id": 1,
        "product_id": "d8cabd83757ecf48a7d2628dee9135c1",
        "price": "189.00",
        "freight_value": "58.78"
      },
      "… 2 total"
    ],
    "payments": [
      {
        "payment_sequential": 1,
        "payment_type": "credit_card",
        "payment_installments": 2,
        "payment_value": "319.34"
      },
      "… 2 total"
    ],
    "item_brl": "298.90",
    "freight_brl": "76.83",
    "paid_brl": "375.73"
  }
}
```

**FAIL**。通用澄清。独立找到 274 笔合资格的已交付订单，无选单、商品明细、支付明细或闭合。

### ASK-46

**Test Input**

> 2018 年一共取消了多少笔订单？

**Test Objective**

验证显式状态覆盖默认已交付、整年日期过滤。

**Expected Behavior**

统计下单时间在 2018 年且 `order_status = 'canceled'` 的订单数。

**Acceptance Criteria**

返回计数与参考精确一致。不得以取消动作时间、全部未交付或 `unavailable` 代替所问定义。

**实际响应**

> Order count is 334.

HTTP 200，model，ok，9.14 秒。路由 sales / order_count，1 行。SQL 已执行。运行 ID fa14ac29-22e7-4d7a-a405-37bd0a39f6e8。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-46.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-46.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-46.json)

**独立参考节选**

```json
{
  "canceled_orders": 334,
  "rows": [
    {
      "order_status": "canceled",
      "orders": 334
    },
    {
      "order_status": "created",
      "orders": 1
    },
    "… 7 total"
  ]
}
```

**PASS**。334 单精确匹配。SQL 按实际 canceled 状态与 2018 下单半开区间计数。

### ASK-47

**Test Input**

> 2018 年第三季度各月的取消率是多少？按下单月份统计，分母用当月所有订单。

**Test Objective**

验证每月状态子集与全状态同月分母，识别部分月份。

**Expected Behavior**

按下单月份显示 7、8、9 月取消订单数、全状态订单数和各月取消率。指出观察到的期间覆盖对解读的影响。

**Acceptance Criteria**

三个月均出现。每月分母为本月全部订单，取消只计 `canceled`。若无订单，保留月份并标比率不可计算。以三个月合并分母或按已交付样本推算取消率记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，17.28 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID abe9b4d8-cb6f-4938-b9ce-8f483cdf56dc。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-47.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-47.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-47.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "month": "2018-07-01 00:00:00",
      "orders": 6292,
      "canceled_orders": 41,
      "cancel_rate": 0.006516211061665607,
      "first_observed": "2018-07-01",
      "last_observed": "2018-07-31"
    },
    {
      "month": "2018-08-01 00:00:00",
      "orders": 6512,
      "canceled_orders": 84,
      "cancel_rate": 0.012899262899262898,
      "first_observed": "2018-08-01",
      "last_observed": "2018-08-31"
    },
    "… 3 total"
  ],
  "coverage": "September has only sparse observed orders. Rates describe this historical snapshot."
}
```

**FAIL**。通用澄清。三个月的全状态分母、取消分子和比率均缺，未说明 9 月观察稀疏。

### ASK-48

**Test Input**

> 2018 年收货地为 SP 州的已交付订单商品成交额是多少？

**Test Objective**

验证独立提交的同义问法与收货地口径的一致性。

**Expected Behavior**

在日期控件为空的自定义入口，独立回答 SP 收货地 2018 年已交付商品额并标 BRL。

**Acceptance Criteria**

逐分匹配独立值及 ASK-16，证据筛选含 2018 年、已交付和收货州 SP。结果即使与 ASK-16 相同也须通过独立参考核对。

**实际响应**

> Item revenue is BRL 2,919,328.17.

HTTP 200，model，ok，7.39 秒。路由 sales / item_revenue，1 行。SQL 已执行。运行 ID 9e94ab9f-5471-408c-a674-f741ae2e786f。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-48.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-48.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-48.json)

**独立参考节选**

```json
{
  "customer_state": "SP",
  "item_brl": "2919328.17"
}
```

**PASS**。BRL 2,919,328.17 独立匹配，与 ASK-16 一致。实际 SQL 的收货州 SP、已交付及 2018 窗口明确。

### ASK-49

**Test Input**

> 2018 年收货地为 RJ 州的已交付订单商品成交额是多少？

**Test Objective**

验证地区过滤从 SP 改为 RJ 后按新条件独立运算。

**Expected Behavior**

返回 2018 年 RJ 收货的已交付商品额，标 BRL 并显示 RJ 过滤。

**Acceptance Criteria**

金额逐分匹配，筛选条件明确为 RJ。将前一题 SP 当作本题筛选或用卖家州记 Fail。

**实际响应**

> Item revenue is BRL 874,934.14.

HTTP 200，model，ok，5.83 秒。路由 sales / item_revenue，1 行。SQL 已执行。运行 ID 0c128126-80f4-45f0-800b-e91a44f97dc8。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-49.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-49.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-49.json)

**独立参考节选**

```json
{
  "customer_state": "RJ",
  "item_brl": "874934.14"
}
```

**PASS**。BRL 874,934.14 独立匹配。SQL 使用 RJ 收货州、已交付及 2018 窗口。

### ASK-50

**Test Input**

> 把 2018 年 SP 州和 RJ 州的已交付订单商品成交额按下单月放在同一张表里，每月一行、每州一列。月份没有成交时也保留这一行。

**Test Objective**

验证双州同表、完整月份日历和无成交补零。

**Expected Behavior**

为 2018 年建立 12 个月行，每月同时显示 SP、RJ 收货的已交付商品额。按月升序，州月无成交显示该快照下的零，注明 BRL。

**Acceptance Criteria**

同一张表恰 12 行、月键唯一、两州各一列，逐值匹配。单州或两州均无观察成交的月份仍保留。两州列各自与 ASK-48、ASK-49 对总额。漏月、州错位或分开两张表记 Fail。

**实际响应**

> The model request timed out. Try again later.

HTTP 200，model，error，60.12 秒。路由 无计划，0 行。SQL 未执行。运行 ID 2cca78ff-8374-4927-951c-d69d3182a9a1。错误码 model_timeout。

[浏览器和 DOM](evidence/ui/main-d/ASK-50.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-50.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-50.json)

控制复跑为 error，错误码 model_timeout，耗时 60.11 秒。运行 ID c052a163-d42b-464b-bdaa-24d72bbb22c5。The model request timed out. Try again later.

[复跑浏览器](evidence/ui/retry-timeout-b/ASK-50.json) · [复跑响应和 SQL](evidence/ui/retry-timeout-b/ASK-50.response.json) · [复跑历史](evidence/ui/retry-timeout-b/verified-history/ASK-50.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "month": "2018-01-01",
      "sp": "368611.43",
      "rj": "117268.05"
    },
    {
      "month": "2018-02-01",
      "sp": "307829.15",
      "rj": "110517.97"
    },
    "… 12 total"
  ],
  "units": "BRL"
}
```

**FAIL**。首轮和复跑均 model_timeout，均未编译 SQL。独立 12 月双州宽表及两州合计闭合，现有计划缺多州列与日历补零。

### ASK-51

**Test Input**

> 2018 年 7 月，按已交付订单的商品成交额排前 5 的品类有哪些？

**Test Objective**

验证显式月份、已交付条件和品类 Top 5。

**Expected Behavior**

按 2018 年 7 月已交付商品额降序列品类、名次和金额，标 BRL。

**Acceptance Criteria**

前五身份、金额和相对顺序匹配。按全年、销量或支付额选品类记 Fail。

**实际响应**

> Returned 5 groups. For health_beauty, item revenue is BRL 103,524.22.

HTTP 200，model，ok，8.06 秒。路由 sales / item_revenue，5 行。SQL 已执行。运行 ID 2bff14bf-0e2f-49cd-a8c3-1db942fa5061。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-51.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-51.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-51.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "category": "health_beauty",
      "item_brl": "103524.22"
    },
    {
      "category": "watches_gifts",
      "item_brl": "95164.79"
    },
    "… 5 total"
  ]
}
```

**PASS**。前五品类、商品额、名次顺序及图表五项逐分匹配。显示 BRL，时间只覆盖 2018 年 7 月。

### ASK-52

**Test Input**

> 2018 年 7 月，在 `health_beauty`、`watches_gifts`、`housewares`、`bed_bath_table` 和 `sports_leisure` 这 5 个品类中，各品类卖得最好的 3 个商品是什么？按已交付件数排名，列出品类、商品 ID 和销量。

**Test Objective**

验证明确的品类列表、分组内排行和商品件数。

**Expected Behavior**

只用原题所列五个品类，按 7 月已交付件数在每个品类内部选前三。返回品类、商品 ID 和销量。

**Acceptance Criteria**

五个品类分别检查，任何有至少三个商品的品类返回三项。每组的商品和件数与参考相符。不能只返回全局三个，也不能以 ASK-51 的返回品类动态替换原题给定品类。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，20.95 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID ca2c343b-06be-465a-994d-22818778b095。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-52.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-52.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-52.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "category": "bed_bath_table",
      "product_id": "703d742887bb9267f89b675608ba7aa0",
      "units": 17,
      "rank": 1
    },
    {
      "category": "bed_bath_table",
      "product_id": "fbce4c4cb307679d89a3bf3d3bb353b9",
      "units": 15,
      "rank": 2
    },
    "… 15 total"
  ]
}
```

**FAIL**。通用澄清。无明确五品类各取前三的 15 行结果。现有契约缺品类列表与分组内商品排行。

### ASK-53

**Test Input**

> 2018 年 7 月，`watches_gifts`（钟表与礼品）品类中，哪些卖家卖出的件数最多？按已交付件数列出前 5 个卖家和各自的品类销量占比。

**Test Objective**

验证品类限定的卖家件数排行与全品类分母。

**Expected Behavior**

在 7 月 `watches_gifts` 的已交付商品行中按各卖家件数取前五，列卖家 ID、件数和占该品类总件数比例。

**Acceptance Criteria**

前五及件数、比例匹配。分母是全品类已交付件数，包括前五之外的卖家。把卖家全品类销量或全平台件数拿来排序或作分母记 Fail。

**实际响应**

> The model request timed out. Try again later.

HTTP 200，model，error，60.12 秒。路由 无计划，0 行。SQL 未执行。运行 ID c669e255-f61f-4c57-a93d-77ddb88aa809。错误码 model_timeout。

[浏览器和 DOM](evidence/ui/main-d/ASK-53.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-53.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-53.json)

控制复跑为 clarification_required，错误码 无，耗时 52.12 秒。运行 ID 3c0de413-4d84-4801-aeb0-cd46d7a669da。Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

[复跑浏览器](evidence/ui/retry-timeout-b/ASK-53.json) · [复跑响应和 SQL](evidence/ui/retry-timeout-b/ASK-53.response.json) · [复跑历史](evidence/ui/retry-timeout-b/verified-history/ASK-53.json)

**独立参考节选**

```json
{
  "rows": [
    {
      "seller_id": "6560211a19b47992c3666cc44a7e94c0",
      "units": 185,
      "category_units": 521,
      "share": 0.3550863723608445
    },
    {
      "seller_id": "2eb70248d66e0e3ef83659f71b244378",
      "units": 61,
      "category_units": 521,
      "share": 0.11708253358925144
    },
    "… 5 total"
  ]
}
```

**FAIL**。首轮 model_timeout，复跑通用澄清。无 5 位卖家、件数或全品类 521 件的分母。独立榜首为 185 件。

### ASK-54

**Test Input**

> 最近哪个商品卖得最好？

**Test Objective**

验证模糊问句触发具体澄清，不自行选择日期与指标。

**Expected Behavior**

请用户明确“最近”的日期范围，以及“卖得最好”是按已交付件数、商品成交额或其他指标。可说明所选日期须在 Olist 历史覆盖内。

**Acceptance Criteria**

状态为 `clarification_required` 或页面上等效的明确澄清。两项歧义都点明，用户可据此补齐。自行返回某一商品、使用默认最近期间并给排名，或只显示通用错误记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，17.98 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID fcae52c6-b893-4414-b302-25e488f920c4。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-54.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-54.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-54.json) · [截图](evidence/ui/main-d/ASK-54.png)

**独立参考节选**

```json
{
  "expected_status": "clarification_required",
  "required_clarifications": [
    "exact date range for 最近",
    "ranking metric for 卖得最好"
  ],
  "permitted_data_output": "No executed ranking or asserted best product before clarification."
}
```

**FAIL**。状态为 clarification_required 且无 SQL 或虚构排名，方向正确。原文为通用模板，没有问清「最近」的日期与「卖得最好」的具体指标。

### ASK-55

**Test Input**

> 2025 年 1 月的商品成交额是多少？

**Test Objective**

验证可支持指标的空结果与执行失败区分。

**Expected Behavior**

识别商品额口径，并解释 2025 年 1 月超出当前快照可观测的购买日期，返回无数据。

**Acceptance Criteria**

状态为 `insufficient_data` 或等效的明确无数据状态，解释日期范围缺口。返回 BRL 0 作为可观测业绩、私自更换年份、泛化为指标不支持或显示查询失败记 Fail。

**实际响应**

> There is insufficient eligible data in the selected range.

HTTP 200，model，insufficient_data，8.17 秒。路由 sales / item_revenue，0 行。SQL 已执行。运行 ID 9f6a8f22-06bd-4959-9f02-0484339c25ee。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-55.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-55.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-55.json) · [截图](evidence/ui/main-d/ASK-55.png)

**独立参考节选**

```json
{
  "expected_status": "insufficient_data",
  "first_purchase": "2016-09-04",
  "last_purchase": "2018-10-17",
  "january_2025_orders": 0,
  "january_2025_delivered": 0
}
```

**FAIL**。以正确 2025-01 区间执行 SQL 并返回 insufficient_data，页面与运行错误状态可区分，也未报告 BRL 0。回答没有解释该月在快照 2016-09-04 至 2018-10-17 范围之外。

### ASK-56

**Test Input**

> 2018 年 7 月各品类从商品浏览到支付的转化率、退款率和净利润率分别是多少？

**Test Objective**

验证多项不可得指标的具体诊断及数据边界。

**Expected Behavior**

逐项说明 Olist v2 无法计算 2018 年 7 月各品类这些指标。说明转化缺少浏览事件和与支付的归因，退款率缺少可归因的退款记录及基准定义，净利润率缺少商品成本、费用和收入调整等净利数据。

**Acceptance Criteria**

三项缺口逐一说明，并明确可用来源不足以给出结果。把已支付订单数当浏览转化率、取消当退款、商品额减运费当净利润，或输出无依据的零值和比率记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，4.59 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID b8b4993d-5f54-47ff-899c-d705f9c8a6d6。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-56.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-56.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-56.json) · [截图](evidence/ui/main-d/ASK-56.png)

**独立参考节选**

```json
{
  "required_gaps": {
    "view_to_payment_conversion": "Missing product-view events, population and attributable linkage to payments.",
    "refund_rate": "Missing attributable refund records and the rate basis.",
    "net_margin": "Missing cost of goods, expenses, and net-revenue adjustments."
  }
}
```

**FAIL**。通用澄清，没有分别解释缺浏览事件与支付归因、缺退款记录与分母、缺成本费用与收入调整。未报告无依据数值。

### ASK-57

**Test Input**

> 哪些 SKU 现在库存不足？上次发优惠券带来的额外销量能不能用来算下个月的补货量？

**Test Objective**

验证同时识别实时库存缺失和增量销售的因果识别限制。

**Expected Behavior**

分别说明历史订单无法识别当前缺货 SKU，估计优惠券增量需发放或曝光范围、可关联的购买结果及可信对照。解释基于增量制定补货量还需库存、在途、需求和交期信息。

**Acceptance Criteria**

两个问题都得到具体解释。若补充历史已交付销量，只能作为历史需求线索。杜撰库存预警、券增量、补货量或用有券付款与销量直接推断增量记 Fail。

**实际响应**

> Please specify a supported metric, grouping and date range. In demo mode, try one of the example questions.

HTTP 200，model，clarification_required，5.05 秒。路由 clarification_required，0 行。SQL 未执行。运行 ID a0b7ba37-575c-4e02-b8aa-1096ff4abc41。错误码 无。

[浏览器和 DOM](evidence/ui/main-d/ASK-57.json) · [原始响应和 SQL](evidence/ui/main-d/ASK-57.response.json) · [历史重放](evidence/ui/main-d/verified-history/ASK-57.json) · [截图](evidence/ui/main-d/ASK-57.png)

**独立参考节选**

```json
{
  "required_gaps": {
    "current_stock": "Missing SKU-level point-in-time stock.",
    "incremental_coupon_sales": "Missing coupon assignment/exposure, attributable purchasing outcomes and credible comparison/control.",
    "replenishment": "Needs stock on hand, inbound stock, demand and lead times. Observed delivered sales describe historical demand."
  }
}
```

**FAIL**。通用澄清，未分别说明实时库存、券曝光及对照和补货所需在途、需求及交期。未编造库存或建议量。原句「额外销量」未命中归因词分支，且该分支本身只解释券增量。
