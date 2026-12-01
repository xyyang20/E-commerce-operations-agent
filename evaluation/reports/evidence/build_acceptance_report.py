"""Verify saved browser evidence and assemble the acceptance report."""

import json
import math
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path
from statistics import median, quantiles


E = Path(__file__).resolve().parent
ROOT = E.parents[2]
UI = E / 'ui'
STATUS = {'P': 'PASS', 'F': 'FAIL', 'C': 'NEEDS CLARIFICATION'}
TICK = chr(96)


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def exact(actual, expected):
    return Decimal(str(actual)) == Decimal(str(expected))


def near(actual, expected):
    return math.isclose(actual, float(expected), rel_tol=1e-12, abs_tol=1e-12)


def compare(answers, ground, browser):
    def a(n):
        return answers[f'ASK-{n:02}']['table']

    def g(n):
        return ground[f'ASK-{n:02}']

    for n, column, key in ((2, 'item_revenue', 'item_brl'), (42, 'payment_total', 'paid_brl'),
                           (16, 'item_revenue', 'item_brl'), (48, 'item_revenue', 'item_brl'),
                           (49, 'item_revenue', 'item_brl')):
        assert len(a(n)) == 1 and exact(a(n)[0][column], g(n)[key])
    for n, state in ((16, 'SP'), (48, 'SP'), (49, 'RJ')):
        filters = answers[f'ASK-{n:02}']['evidence']['filters']
        assert filters == dict(status='delivered', start='2018-01-01', end='2019-01-01', state=state)
    assert near(a(4)[0]['aov'], g(4)['aov_brl'])
    assert [(x['month'], x['order_count']) for x in a(5)] == [(y['month'], y['delivered_orders']) for y in g(5)['rows']]
    for n in (9, 51):
        assert len(a(n)) == len(g(n)['rows'])
        assert all(x['category'] == y['category'] and exact(x['item_revenue'], y['item_brl'])
                   for x, y in zip(a(n), g(n)['rows']))
    assert a(46) == [{'order_count': g(46)['canceled_orders']}]
    assert all(browser[f'ASK-{n:02}']['chart']['comparison'] is True for n in (5, 9, 16, 17, 51))

    growth = {x['measure']: x for x in a(8)}
    for measure, key in (('Item revenue', 'item_brl'), ('Buyers', 'unique_buyers'),
                         ('Average order value', 'aov_brl'), ('Orders per buyer', 'purchase_frequency')):
        x = growth[measure]
        both = [y[key] for y in g(8)['months']] + [g(8)['delta'][key]]
        assert all(near(x[k], round(float(y), 3)) for k, y in zip(('previous_value', 'latest_value', 'change'), both))
    for x, y in zip(a(8)[5:], g(8)['largest_absolute_top5'], strict=True):
        assert x['measure'].removeprefix('Category / ') == y['category'] and exact(x['change'], y['delta_brl'])
    categories = {x['category']: x for x in g(8)['all_categories']}
    for x in a(12):
        y = categories[x['category']]
        assert [x[k] for k in ('previous_units', 'latest_units', 'unit_change', 'active_sellers')] == [
            y[k] for k in ('june_units', 'july_units', 'delta_units', 'july_sellers')]
    prices = {x['price_direction']: x for x in g(14)['rows']}
    for x in a(14):
        y = prices[x['price_direction'].lower()]
        assert [x[k] for k in ('sku_month_pairs', 'distinct_products', 'median_unit_change')] == [
            y[k] for k in ('pairs', 'products', 'median_unit_delta')]
        assert near(x['pairs_with_unit_growth_pct'], round(y['rising_volume_share'] * 100, 2))
        assert near(x['median_price_change_pct'], round(y['median_price_change'] * 100, 2))
    pkeys = ('product_id', 'first_units', 'middle_units', 'latest_units', 'planning_units')
    tkeys = ('product_id', 'may_units', 'june_units', 'july_units', 'planning_units')
    assert [[x[k] for k in pkeys] for x in a(15)] == [[x[k] for k in tkeys] for x in g(15)['final_delivery_state']]
    assert [(x['state'], x['order_count']) for x in a(17)] == [(y['customer_state'], y['orders']) for y in g(17)['rows']]
    for x, y in zip(a(21), g(21)['largest_15'], strict=True):
        assert (x['first_category'], x['buyers'], x['repeat_buyers']) == (y['category'], y['eligible_buyers'], y['repeat_buyers'])
        assert near(x['repeat_pct'], round(y['repeat_rate'] * 100, 2))
    sellers = {x['seller_id']: x for x in g(24)['rows']}
    assert len(a(24)) == 15 and set(sellers) - {x['seller_id'] for x in a(24)} == {'dee656f0f566ed1aa85bd137c943f08f'}
    for x in a(24):
        y = sellers[x['seller_id']]
        for alias, month in zip(('first', 'middle', 'latest'), ('may', 'june', 'july')):
            assert exact(x[f'{alias}_revenue'], y[f'{month}_brl']) and x[f'{alias}_orders'] == y[f'{month}_orders']
    assert len(a(25)) == len(g(25)['rows']) == 784
    assert all(all(x[k] == v for k, v in y.items()) for x, y in zip(a(25), g(25)['rows']))
    focus = next(x for x in a(29) if x['seller_id'] == g(29)['seller_id'])
    for alias, y in zip(('first', 'middle', 'latest'), g(29)['rows'], strict=True):
        assert exact(focus[f'{alias}_revenue'], y['item_brl']) and focus[f'{alias}_orders'] == y['orders']
    for n, grain in ((35, 'timestamp'), (36, 'day')):
        want = g(n)[grain]
        e = answers[f'ASK-{n:02}']['evidence']
        stat = e['statistics']
        assert e['grain'] == grain and len(a(n)) == 2
        for x in a(n):
            y = want['groups'][x['group']]
            assert x['n'] == y['n'] and x['negative'] == y['negative'] and near(x['rate'], y['rate'])
        assert stat['exclusions'] == g(n)['exclusions']
        assert near(stat['risk_difference'], want['risk_difference'])
        assert all(near(x, y) for x, y in zip(stat['ci95'], want['ci95'], strict=True))
        assert stat['test'] == 'pearson_chi2' and stat['p_value'] == want['p_value']
    ranks = [(x['seller_id'], x) for x in g(37)['sellers']] + [
        (x['seller_state'] + ' → ' + x['customer_state'], x) for x in g(37)['routes']]
    for x, (key, y) in zip(a(37), ranks, strict=True):
        assert (x['entity'], x['orders'], x['late_orders']) == (key, y['timed_orders'], y['late_orders'])
        assert near(x['late_pct'], round(y['late_rate'] * 100, 1))
    keys = ('rated_orders', 'low_ratings', 'written_comments', 'delivery_mentions', 'quality_mentions', 'listing_mentions', 'service_mentions')
    for x, y in zip(a(39), [g(39)['overall'], *g(39)['rows']], strict=True):
        assert x['product_id'] == y.get('product_id') and all(x[k] == y[k] for k in keys)
        assert near(x['low_rating_pct'], round(float(y['low_rating_rate']) * 100, 1))
    assert len(g(41)['rows']) == 7 and not a(55) and g(55)['january_2025_orders'] == 0


def excerpt(value, depth=0):
    if isinstance(value, dict):
        return {key: excerpt(item, depth + 1) for key, item in value.items()}
    if isinstance(value, list):
        limit = 2 if depth < 2 else 1
        selected = [excerpt(item, depth + 1) for item in value[:limit]]
        return selected + ([f'… {len(value)} total'] if len(value) > limit else [])
    return value


def link(path, caption):
    return f'[{caption}](evidence/ui/{str(path).replace(chr(92), "/")})'


def build():
    data = load(E / 'ground-truth.json')
    truth = data['cases']
    primary, retry, answers = {}, {}, {}
    index = load(UI / 'verified-index.json')['cases']
    for item in index:
        key = item['case_id']
        capture = load(UI / item['capture'])
        answer = load(UI / item['response'])
        assert item['http'] == 200 and item['outbound_exact_original_question'] and item['result_panel_answer_matches']
        assert item['history_exact_json'] and answer == load(UI / item['verified_history'])
        assert item['snapshot'] == data['snapshot'] and item['mode'] == 'model'
        assert capture['form'] == dict(dates=['', ''], language='en', custom=True)
        assert item['executed_sql_available'] or not answer['evidence']['sql']
        target = primary if item['capture'].startswith('main-') else retry
        assert key not in target
        target[key] = item
        if target is primary:
            answers[key] = answer
    spec = (ROOT / 'tests/ask_agent_natural_language_query_test_cases.md').read_text(encoding='utf-8')
    source = (ROOT / 'tests/ask_agent_natural_language_query_tests.md').read_text(encoding='utf-8')
    originals = re.findall(r'^\d+\. (.+)$', source, re.M)
    sections = dict(re.findall(r'^### (ASK-\d{2}) [^\n]+\n\n(.*?)(?=^#{2,3} |\Z)', spec, re.M | re.S))
    review = dict(zip(sections, load(E / 'criteria-review.json'), strict=True))
    assert len(primary) == len(sections) == len(originals) == len(truth) == 57
    assert list(sections) == sorted(primary) == sorted(truth)
    assert len(retry) == 7 and set(retry) == {k for k, item in primary.items() if item['error_code'] == 'model_timeout'}
    assert len({item['request_id'] for item in index}) == 64
    assert all(re.search(r'^> (.+)$', value, re.M).group(1) == text for value, text in zip(sections.values(), originals))
    assert all(item['sql_display_matches_payload'] for k, item in primary.items() if k != 'ASK-15')
    compare(answers, truth, primary)

    stats = Counter(STATUS[v[0]] for v in review.values())
    elapsed = [x['elapsed_ms'] / 1000 for x in primary.values()]
    p95 = quantiles(elapsed, n=20, method='inclusive')[18]
    assessed = stats['PASS'] + stats['FAIL']
    summary = f"**{stats['PASS']}/57 首轮通过（{stats['PASS']/57:.2%}）**。有明确判定的 {assessed} 道题中，{stats['PASS']} 道通过（{stats['PASS']/assessed:.2%}）。"
    doc = ['# Olist v2 自然语言问数验收报告', '', '## 执行摘要', '', summary, '',
           '57 道原题全部在真实浏览器的 Ask the agent → Custom question 中提交，语言 English，日期控件留空。首次判定保留原结果，复跑仅用于诊断。三个分工由子代理承担，主代理复核浏览器记录，补齐并执行独立参考脚本，汇总最终判定。', '',
           '| 判定 | 数量 |', '|---|---:|',
           *[f'| {status} | {stats[status]} |' for status in ('PASS', 'FAIL', 'BLOCKED', 'NEEDS CLARIFICATION', 'NOT RUN')], '',
           f'首轮产品状态为 ok 28、clarification_required 20、insufficient_data 2、error 7。57 次 HTTP 均为 200。首轮耗时中位 {median(elapsed):.2f} 秒，p95 {p95:.2f} 秒，包含模型及本地处理。超时复跑 7 次，3 次仍超时，3 次转通用澄清，1 次返回范围错误的品类榜。', '',
           '通过项集中在单指标、商家综合评分和明确要求自然日的统计调查。主要缺口是类型化计划表达能力、固定技能的适用范围以及具体澄清。[根因分析](root-cause-analysis.md) · [整改方案](remediation-plan.md)', '',
           '## 环境与数据身份', '',
           f"- Olist v2 olistbr/brazilian-ecommerce/versions/2，快照 {TICK}{data['snapshot']}{TICK}。全部下单范围 2016-09-04 至 2018-10-17，最晚已交付订单的下单日为 2018-08-29。九份原始文件的行数、大小与 SHA-256 全部匹配清单，其中八份构建仓库，geolocation 为审计输入。[运行清单](evidence/environment.json) · [CSV 指纹](evidence/ground-truth.json)",
           '- Windows，Python 3.11.18，DuckDB 2.0.0，FastAPI 0.165.0，Uvicorn 0.54.0。现有前端构建、DuckDB 隔离副本和独立历史库。模型 deepseek-v4-pro，mode model，full variant，prompt commerce-plan-3。API、仓库和页面 readiness 均为 HTTP 200。[环境指纹](evidence/environment.json) · [就绪检查](evidence/workbench-readiness.json)',
           '- 默认沙箱的外连 TCP 被 Windows 拒绝（WinError 10013）。首次自动权限审核超时，重试获批后在隔离服务完成真实模型控制请求及浏览器批次。通过现有 Chrome 和 PowerShell DevTools 自动化，未安装 Playwright 或其他依赖。[外连诊断](evidence/provider-connectivity.json) · [补充 API 对照](evidence/live-api-control.json) · [浏览器运行方法](evidence/ui/README.md)',
           '- 既有本地测试 46 项在 UTF-8 模式通过。首次运行有 2 个夹具写葡语字符时因默认 GBK 抛错。独立商家对照复核 784 个卖家及 20 个产品。[首轮夹具](evidence/fixture-pytest.log) · [UTF-8 复跑](evidence/fixture-pytest-utf8.log) · [商家 oracle](evidence/merchant-oracle-check.log)', '',
           '## 核对方法与限制', '',
           '- 逐笔核对全部 64 次浏览器请求、HTTP、产品状态、请求 ID 和历史重放。七个首轮超时均发生在实况产品路径。服务可用且同批其他请求成功，按已明确验收条目的执行失败计 FAIL。所有精度比较依照原验收规范，已明确的中间舍入按既有业务定义处理。',
           '- 以原始 CSV 在 DuckDB 内存重建订单、商品、支付、归因和评价，使用 Python 及既有独立 oracle 交叉核对。精确比较 ID 和计数，金额到分，保留比率、均值及区间完整参考精度。[独立脚本](evidence/ground_truth.py) · [57 项完整参考值](evidence/ground-truth.json) · [验收判据](../../tests/ask_agent_natural_language_query_test_cases.md)',
           '- 所有首轮通用图表的柱值或趋势提示与 API 表对齐。ASK-06 缺图。ASK-15 的抓取器取到产品数据折叠区，其 SQL 在原始响应及历史中验证，通用 SQL 面板 DOM 未验证。[浏览器复核索引](evidence/ui/verified-index.json)',
           '- ASK-39 按独立 Python 葡语规则和订单去重核对主题计数。未执行葡语语义的逐条人工抽核。报告和结果仅保留匿名 ID、SQL 与聚合。',
           '- 原 CSV、持久 DuckDB 和持久历史的指纹复核见留档。[运行后完整性](evidence/post-run-integrity.json)', '',
           '尚待决定 ASK-12 下滑榜长度、ASK-15 7 月底是否只能使用当时已送达订单、ASK-27 服务归因及平台分母、ASK-30 商品贡献榜长度、ASK-38 时长定义和 P90 算法。除 ASK-15 外，四题已在明确判据上失败。', '',
           '## 逐题结果', '',
           '| 用例 | 判定 | 首轮结果 | 请求 ID | 根因 |', '|---|---|---|---|---|']
    for key in sections:
        item = primary[key]
        verdict, causes, _ = review[key]
        runtime = item['status'] + (f" / {item['error_code']}" if item['error_code'] else '')
        doc.append(f"| [{key}](#{key.lower()}) | {STATUS[verdict]} | {runtime} | {item['request_id']} | {causes or '—'} |")
    for key, section in sections.items():
        item, r = primary[key], answers[key]
        verdict, _, assessment = review[key]
        plan = r['evidence'].get('plan') or {}
        route = ' / '.join(x for x in (item['intent'], item['skill'], plan.get('metric')) if x)
        paths = [link(item['capture'], '浏览器和 DOM'), link(item['response'], '原始响应和 SQL'), link(item['verified_history'], '历史重放')]
        screenshot = (UI / item['capture']).with_suffix('.png')
        if screenshot.is_file():
            paths.append(link(screenshot.relative_to(UI), '截图'))
        doc.extend(['', f'### {key}', '', section.split('**Ground Truth / Validation Method**')[0].strip(), '',
                    '**实际响应**', '', f"> {r['answer']}", '',
                    f"HTTP 200，model，{item['status']}，{item['elapsed_ms']/1000:.2f} 秒。路由 {route or '无计划'}，{item['row_count']} 行。SQL {'已执行' if item['executed_sql_available'] else '未执行'}。运行 ID {item['request_id']}。错误码 {item['error_code'] or '无'}。",
                    '', ' · '.join(paths), ''])
        if key in retry:
            rep = retry[key]
            alternate = load(UI / rep['response'])
            doc.extend([f"控制复跑为 {rep['status']}，错误码 {rep['error_code'] or '无'}，耗时 {rep['elapsed_ms']/1000:.2f} 秒。运行 ID {rep['request_id']}。{alternate['answer']}",
                        '', ' · '.join([link(rep['capture'], '复跑浏览器'), link(rep['response'], '复跑响应和 SQL'), link(rep['verified_history'], '复跑历史')]), ''])
        doc.extend(['**独立参考节选**', '', TICK * 3 + 'json', json.dumps(excerpt(truth[key]), ensure_ascii=False, indent=2),
                    TICK * 3, '', f'**{STATUS[verdict]}**。{assessment}'])
    (E.parent / 'acceptance-test-report.md').write_text('\n'.join(doc) + '\n', encoding='utf-8')
    print(dict(stats, first_attempts=len(primary), retries=len(retry), median_seconds=median(elapsed), p95_seconds=p95))


if __name__ == '__main__':
    build()
