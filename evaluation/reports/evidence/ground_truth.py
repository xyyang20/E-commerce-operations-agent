"""Rebuild ASK-01 through ASK-57 using only the original Olist CSVs."""

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import duckdb
from scipy.stats import chi2_contingency, fisher_exact

from evaluation.kaggle_olist.oracle import Reference, group_summary
from evaluation.skill_checks.merchant_oracle import merchant_reference, source_counts


ROOT = Path(__file__).resolve().parents[3]
SELLER = '5656537e588803a555b8eb41f07a944b'
YEAR = "month BETWEEN DATE '2018-01-01' AND DATE '2018-12-01'"
JULY = "month = DATE '2018-07-01'"
JUNE_JULY = "month BETWEEN DATE '2018-06-01' AND DATE '2018-07-01'"
MAY_JULY = "month BETWEEN DATE '2018-05-01' AND DATE '2018-07-01'"
FOCUS = f"seller_id = '{SELLER}'"
KNOWN_SELLER = 'seller_id IN (SELECT seller_id FROM sellers)'
KNOWN_PRODUCT = 'product_id IN (SELECT product_id FROM products)'


def source_schema(db, directory, expected):
    files = {}
    for name, manifest in expected.items():
        path = directory / name
        with path.open('rb') as file:
            sha256 = hashlib.file_digest(file, 'sha256').hexdigest()
        with path.open(encoding='utf-8-sig', newline='') as file:
            reader = csv.reader(file)
            header = next(reader)
            rows = sum(1 for _ in reader)
        recorded = dict(sha256=sha256, rows=rows, bytes=path.stat().st_size)
        assert recorded == manifest, (name, recorded, manifest)
        files[name] = {**recorded, 'columns': header, 'matches_manifest': True}
        table = name.removeprefix('olist_').removesuffix('_dataset.csv').removesuffix('.csv')
        if table == 'geolocation':
            continue
        casts = []
        for column in header:
            if column in ('price', 'freight_value', 'payment_value'):
                casts.append(f'{column}::DECIMAL(18,2) AS {column}')
            elif column.endswith(('_timestamp', '_date')) or column in (
                'shipping_limit_date', 'order_approved_at'
            ):
                casts.append(f'{column}::TIMESTAMP AS {column}')
            elif column in ('order_item_id', 'payment_sequential', 'payment_installments', 'review_score'):
                casts.append(f'{column}::INTEGER AS {column}')
            else:
                casts.append(column)
        projection = ', '.join(casts)
        db.execute(f'''
            CREATE TABLE {table} AS
            SELECT row_number() OVER () AS source_row, {projection}
            FROM read_csv(?, header=true, all_varchar=true, parallel=false)
        ''', [str(path)])
    db.execute('''
        CREATE VIEW o AS
        SELECT a.order_id, order_status, order_purchase_timestamp AS purchased,
               date_trunc('month', order_purchase_timestamp)::DATE AS month,
               order_delivered_customer_date AS actual,
               order_estimated_delivery_date AS estimated,
               customer_state, customer_city, customer_unique_id AS buyer
        FROM orders AS a LEFT JOIN customers USING (customer_id);
        CREATE VIEW d AS SELECT * FROM o WHERE order_status = 'delivered';
        CREATE VIEW i AS
        SELECT d.*, z.order_item_id, z.seller_id, z.product_id, z.price, z.freight_value,
               coalesce(c.product_category_name_english, p.product_category_name, 'unknown') AS category
        FROM d JOIN order_items z USING (order_id)
        LEFT JOIN products p USING (product_id) LEFT JOIN product_category_name_translation c
           ON c.product_category_name = p.product_category_name;
        CREATE VIEW p AS
        SELECT d.*, z.payment_sequential, z.payment_type, z.payment_installments, z.payment_value
        FROM d JOIN order_payments z USING (order_id);
        CREATE VIEW r AS
        SELECT order_id, review_score, review_comment_title, review_comment_message
        FROM order_reviews WHERE review_score BETWEEN 1 AND 5
        QUALIFY row_number() OVER (
            PARTITION BY order_id ORDER BY review_answer_timestamp DESC NULLS LAST,
            review_creation_date DESC NULLS LAST, review_id ASC NULLS LAST, source_row
        ) = 1;
        CREATE VIEW t AS
        SELECT *, actual::DATE > estimated::DATE AS late_day, actual > estimated AS late_timestamp
        FROM d WHERE actual IS NOT NULL AND estimated IS NOT NULL;
        CREATE VIEW s AS
        SELECT z.order_id, min(seller_id) AS seller_id
        FROM order_items z LEFT JOIN sellers a USING (seller_id)
        GROUP BY z.order_id HAVING count(*) = count(a.seller_id) AND count(DISTINCT seller_id) = 1;
        CREATE VIEW k AS
        SELECT z.order_id, min(product_id) AS product_id
        FROM order_items z LEFT JOIN products a USING (product_id)
        GROUP BY z.order_id HAVING count(*) = count(a.product_id) AND count(DISTINCT product_id) = 1;
        CREATE VIEW item_order AS
        SELECT order_id, sum(price) AS item_brl, sum(freight_value) AS freight_brl
        FROM order_items GROUP BY order_id;
        CREATE VIEW payment_order AS
        SELECT order_id, sum(payment_value) AS paid_brl FROM order_payments GROUP BY order_id;
        CREATE VIEW delivery_order AS
        SELECT d.*, coalesce(item_brl, 0) AS item_brl,
               coalesce(freight_brl, 0) AS freight_brl, coalesce(paid_brl, 0) AS paid_brl
        FROM d LEFT JOIN item_order USING (order_id) LEFT JOIN payment_order USING (order_id);
        CREATE VIEW buyers_first AS
        SELECT buyer, order_id, purchased, month FROM d
        WHERE buyer IS NOT NULL AND purchased IS NOT NULL
        QUALIFY row_number() OVER (PARTITION BY buyer ORDER BY purchased, order_id) = 1;
        CREATE VIEW seller_participation AS
        SELECT DISTINCT order_id, seller_id FROM i
        WHERE seller_id IN (SELECT seller_id FROM sellers);
        CREATE VIEW service_order AS
        SELECT d.*, t.late_day, r.review_score FROM d
        LEFT JOIN t USING (order_id) LEFT JOIN r USING (order_id);
    ''')
    return files


def ratio(value, divisor):
    return Decimal(value) / Decimal(divisor) if divisor else None


def sql_rows(db, sql, args=None):
    result = db.execute(sql, args or [])
    columns = [col[0] for col in result.description]
    return [dict(zip(columns, row)) for row in result.fetchall()]


def product_feedback(db):
    population = sql_rows(db, f"""
        SELECT product_id, review_score, review_comment_title, review_comment_message
        FROM d JOIN k USING(order_id) JOIN r USING(order_id) WHERE {JULY}
    """)
    themes = {
        'delivery': r'\b(entrega\w*|atras\w*|demor\w*|prazo\w*|transportadora\w*|correios|frete)\b',
        'quality': r'\b(qualidade|defeit\w*|quebrad\w*|danificad\w*|avariad\w*|fragil|estragad\w*|nao funciona\w*)\b',
        'listing': r'\b(descricao|anuncio|anunciad\w*|foto\w*|diferente|errad[oa]s?)\b',
        'service': r'\b(atendimento|suporte|atendente\w*|contato|sac|resposta|responde\w*)\b',
    }
    products = {}
    market = Counter()
    for review in population:
        counts = products.setdefault(review['product_id'], Counter())
        counts['rated_orders'] += 1
        body = ' '.join(review[key] or '' for key in ('review_comment_title', 'review_comment_message'))
        counts['written_comments'] += bool(body.strip())
        if review['review_score'] not in (1, 2):
            continue
        counts['low_ratings'] += 1
        folded = unicodedata.normalize('NFKD', body.lower())
        folded = ''.join(c for c in folded if not unicodedata.combining(c))
        words = re.sub(r'[^a-z]+', ' ', folded)
        for key, pattern in themes.items():
            counts[f'{key}_mentions'] += bool(re.search(pattern, words))

    def summarize(counts):
        fields = ('rated_orders', 'low_ratings', 'written_comments', *(f'{key}_mentions' for key in themes))
        return {key: counts[key] for key in fields} | {
            'low_rating_rate': ratio(counts['low_ratings'], counts['rated_orders']),
            'text_coverage': ratio(counts['written_comments'], counts['rated_orders']),
            'recurring_themes': {key: counts[f'{key}_mentions'] for key in themes if counts[f'{key}_mentions'] >= 2},
        }

    for counts in products.values():
        market.update(counts)
    ranked = sorted(products, key=lambda key: (-products[key]['low_ratings'], -products[key]['rated_orders'], key))
    return {
        'overall': summarize(market),
        'rows': [{'product_id': key, **summarize(products[key])} for key in ranked[:20]],
        'text_method': 'Independent Python, normalized Portuguese rule matches on selected 1–2 star reviews. At least two distinct orders support a recurring mention. Word matches alone cannot verify a product defect.',
    }


def order_detail(db):
    ids = sql_rows(db, """
        SELECT order_id FROM i GROUP BY order_id HAVING count(*) >= 2
        INTERSECT SELECT order_id FROM p GROUP BY order_id HAVING count(*) >= 2
        ORDER BY order_id
    """)
    order_id = ids[0]['order_id']
    items = sql_rows(db, 'SELECT order_item_id, product_id, price, freight_value FROM i WHERE order_id = ? ORDER BY order_item_id', [order_id])
    payments = sql_rows(db, 'SELECT payment_sequential, payment_type, payment_installments, payment_value FROM p WHERE order_id = ? ORDER BY payment_sequential', [order_id])
    return {
        'eligible_order_count': len(ids),
        'eligible_order_ids': [row['order_id'] for row in ids],
        'example': {
            'order_id': order_id, 'items': items, 'payments': payments,
            'item_brl': sum(row['price'] for row in items),
            'freight_brl': sum(row['freight_value'] for row in items),
            'paid_brl': sum(row['payment_value'] for row in payments),
        },
    }


def numeric_references(db, raw):
    def sql(query):
        return sql_rows(db, query)

    def one(query):
        return sql(query)[0]

    answers = {}

    def put(number, **data):
        answers[f'ASK-{number:02}'] = data

    totals = one('''SELECT count(*) AS delivered_orders, sum(item_brl) AS item_brl,
                    sum(freight_brl) AS freight_brl, sum(paid_brl) AS paid_brl
                    FROM delivery_order''')
    status = sql('SELECT order_status, count(*) AS orders FROM o GROUP BY order_status ORDER BY order_status')
    put(1, rows=status, orders=sum(row['orders'] for row in status),
        delivered=totals['delivered_orders'], canceled=next(row['orders'] for row in status if row['order_status'] == 'canceled'))
    put(2, item_brl=totals['item_brl'])
    fanout_control = one('''
        WITH multi_items AS (
            SELECT order_id FROM i GROUP BY order_id HAVING count(*) >= 2
        ), multi_payments AS (
            SELECT order_id FROM p GROUP BY order_id HAVING count(*) >= 2
        )
        SELECT count(*) AS orders, sum(item_brl) AS item_brl,
               sum(freight_brl) AS freight_brl, sum(paid_brl) AS paid_brl
        FROM delivery_order JOIN multi_items USING (order_id) JOIN multi_payments USING (order_id)
    ''')
    put(3, **totals, multi_item_multi_payment_control=fanout_control)
    put(4, item_brl=totals['item_brl'], delivered_orders=totals['delivered_orders'],
        aov_brl=ratio(totals['item_brl'], totals['delivered_orders']))
    put(5, rows=sql('''
        SELECT month, count(*) AS delivered_orders FROM d
        WHERE month BETWEEN DATE '2017-01-01' AND DATE '2017-12-01' GROUP BY month ORDER BY month
    '''))
    monthly = sql(f'''
        SELECT month, sum(item_brl) AS item_brl, count(*) AS delivered_orders,
               count(DISTINCT buyer) AS unique_buyers, count(buyer) AS identified_orders
        FROM delivery_order WHERE {YEAR} GROUP BY month ORDER BY month
    ''')
    for row in monthly:
        row['aov_brl'] = ratio(row['item_brl'], row['delivered_orders'])
        row['purchase_frequency'] = ratio(row['identified_orders'], row['unique_buyers'])
    put(6, rows=monthly[:7], chart_metrics=['item_brl', 'delivered_orders', 'aov_brl'])
    quarters = sql('''
        SELECT year(month) AS year, sum(price) AS item_brl FROM i
        WHERE year(month) IN (2017,2018) AND quarter(month)=1 GROUP BY year ORDER BY year
    ''')
    diff = quarters[1]['item_brl'] - quarters[0]['item_brl']
    put(7, rows=quarters, delta_brl=diff, growth_rate=ratio(diff, quarters[0]['item_brl']))
    category_comparison = sql(f'''
        SELECT category,
          coalesce(sum(price) FILTER (WHERE NOT ({JULY})), 0) AS june_brl,
          coalesce(sum(price) FILTER (WHERE {JULY}), 0) AS july_brl,
          count(*) FILTER (WHERE NOT ({JULY})) AS june_units,
          count(*) FILTER (WHERE {JULY}) AS july_units,
          count(DISTINCT seller_id) FILTER (WHERE {JULY}) AS july_sellers,
          july_brl - june_brl AS delta_brl, july_units - june_units AS delta_units
        FROM i WHERE {JUNE_JULY} GROUP BY category ORDER BY category
    ''')
    june, july = monthly[5:7]
    delta = {key: july[key] - june[key] for key in ('item_brl', 'unique_buyers', 'purchase_frequency', 'aov_brl')}
    assert sum(row['delta_brl'] for row in category_comparison) == delta['item_brl']
    put(8, months=[june, july], delta=delta,
        largest_positive=sorted((r for r in category_comparison if r['delta_brl'] > 0),
                               key=lambda r: (-r['delta_brl'], r['category'])),
        largest_absolute_top5=sorted(category_comparison, key=lambda r: (-abs(r['delta_brl']), r['category']))[:5],
        all_categories=category_comparison)
    put(9, rows=sql(f'SELECT category, sum(price) AS item_brl FROM i WHERE {YEAR} GROUP BY category ORDER BY item_brl DESC, category LIMIT 10'))
    put(10, rows=sql(f'''SELECT product_id, category, count(*) AS units FROM i WHERE {JULY} AND {KNOWN_PRODUCT}
                         GROUP BY product_id, category ORDER BY units DESC, product_id LIMIT 10'''))
    inverse = [r for r in category_comparison if r['delta_units'] > 0 and r['delta_brl'] < 0]
    put(11, rows=[{**r, 'june_unit_brl': ratio(r['june_brl'], r['june_units']),
                   'july_unit_brl': ratio(r['july_brl'], r['july_units'])} for r in inverse])
    put(12, rows=sorted((r for r in category_comparison if r['delta_units'] < 0),
                       key=lambda r: (r['delta_units'], r['category'])),
        clarification='Required ranking length; full negative prefix reference provided.')
    put(13, rows=sql(f'''
        WITH category_total AS (SELECT category, sum(price) AS category_brl FROM i WHERE {JULY} GROUP BY category),
        seller_total AS (
            SELECT category, seller_id, sum(price) AS seller_brl FROM i
            WHERE {JULY} AND {KNOWN_SELLER} GROUP BY category, seller_id
            QUALIFY row_number() OVER (PARTITION BY category ORDER BY seller_brl DESC, seller_id) = 1
        )
        SELECT *, seller_brl / category_brl AS share FROM seller_total JOIN category_total USING (category)
        WHERE category_brl > 0 AND seller_brl * 2 > category_brl ORDER BY share DESC, category
    '''))
    complete_months = sql('''
        WITH extent AS (SELECT min(purchased::DATE) AS first_day, max(purchased::DATE) AS last_day FROM d)
        SELECT month FROM d CROSS JOIN extent WHERE month >= first_day AND last_day(month) <= last_day
        GROUP BY month HAVING count(*) FILTER (WHERE day(purchased) <= 7) > 0
           AND count(*) FILTER (WHERE last_day(purchased)::DATE - purchased::DATE <= 6) > 0
        ORDER BY month
    ''')
    month_list = ', '.join(f"DATE '{row['month']}'" for row in complete_months)
    put(14, complete_months=complete_months, rows=sql(f'''
        WITH prices AS (
            SELECT product_id, month, count(*) AS units,
              ((2 * sum(price * 100)::HUGEINT + count(*)) // (2 * count(*))) / 100.0 AS cents_rounded_brl
            FROM i WHERE price > 0 AND {KNOWN_PRODUCT} AND month IN ({month_list})
            GROUP BY product_id, month HAVING count(*) >= 3
        ), pairs AS (
            SELECT a.product_id,
                CASE WHEN b.cents_rounded_brl > a.cents_rounded_brl THEN 'higher'
                     WHEN b.cents_rounded_brl < a.cents_rounded_brl THEN 'lower' ELSE 'unchanged' END AS price_direction,
                b.units - a.units AS unit_delta,
                (b.cents_rounded_brl - a.cents_rounded_brl)/a.cents_rounded_brl AS price_change
            FROM prices a JOIN prices b ON b.product_id=a.product_id AND b.month=a.month+INTERVAL '1 month'
        )
        SELECT price_direction, count(*) AS pairs, count(DISTINCT product_id) AS products,
               median(unit_delta) AS median_unit_delta, avg((unit_delta > 0)::INTEGER) AS rising_volume_share,
               median(price_change) AS median_price_change
        FROM pairs GROUP BY price_direction ORDER BY price_direction
    '''))
    def outlook(extra_filter='true'):
        return sql(f'''
        SELECT product_id, category,
          count(*) FILTER (WHERE month=DATE '2018-05-01') AS may_units,
          count(*) FILTER (WHERE month=DATE '2018-06-01') AS june_units,
          count(*) FILTER (WHERE {JULY}) AS july_units,
          greatest(may_units,june_units,july_units)-least(may_units,june_units,july_units) AS monthly_range,
          may_units+june_units+july_units-greatest(may_units,june_units,july_units)-least(may_units,june_units,july_units) AS planning_units,
          abs(july_units-may_units) AS first_last_abs_delta
        FROM i WHERE {MAY_JULY} AND {KNOWN_PRODUCT} AND ({extra_filter})
        GROUP BY product_id, category HAVING count(*) >= 10
        ORDER BY first_last_abs_delta DESC, july_units DESC, product_id LIMIT 15
        ''')
    put(15, final_delivery_state=outlook(), delivered_before_august=outlook("actual < TIMESTAMP '2018-08-01'"),
        clarification='Whether July-end analysis excludes later delivery outcomes is unresolved.')
    for number, state in ((16, 'SP'), (48, 'SP'), (49, 'RJ')):
        value = one(f"SELECT sum(price) AS item_brl FROM i WHERE {YEAR} AND customer_state = '{state}'")
        assert value == one(f"SELECT sum(item_brl) AS item_brl FROM delivery_order WHERE {YEAR} AND customer_state = '{state}'")
        put(number, customer_state=state, **value)
    put(17, rows=sql(f'''
        SELECT coalesce(customer_state,'unknown') AS customer_state, count(*) AS orders,
               sum(count(*)) OVER ()::BIGINT AS platform_orders, orders/platform_orders AS share
        FROM d WHERE {YEAR} GROUP BY 1 ORDER BY orders DESC, customer_state LIMIT 5
    '''))
    put(18, rows=sql(f'''
        SELECT customer_city, count(*) AS orders FROM d WHERE {YEAR} AND customer_state='SP'
        AND customer_city IS NOT NULL GROUP BY customer_city ORDER BY orders DESC, customer_city LIMIT 5
    '''))
    put(19, rows=sql(f'''
        WITH platform AS (
            SELECT category, sum(price) AS platform_item_brl,
               rank() OVER (ORDER BY platform_item_brl DESC) AS platform_rank
            FROM i WHERE {YEAR} GROUP BY category
        ), sp AS (
            SELECT category, sum(price) AS sp_item_brl, rank() OVER (ORDER BY sp_item_brl DESC) AS sp_rank
            FROM i WHERE {YEAR} AND customer_state='SP' GROUP BY category
        )
        SELECT * FROM sp JOIN platform USING (category) ORDER BY sp_rank, category LIMIT 5
    '''))
    put(20, rows=sql('''
        WITH first_counts AS (SELECT month, count(*) AS first_buyers FROM buyers_first GROUP BY month)
        SELECT d.month, count(DISTINCT buyer) AS unique_buyers, first_buyers
        FROM d JOIN first_counts USING (month) WHERE d.month BETWEEN DATE '2018-01-01' AND DATE '2018-06-01'
        GROUP BY d.month, first_buyers ORDER BY d.month
    '''))
    cohorts = sql('''
        WITH first_category AS (
            SELECT i.order_id, category, sum(price) AS item_brl FROM buyers_first JOIN i USING (order_id)
            GROUP BY i.order_id, category
            QUALIFY row_number() OVER (PARTITION BY i.order_id ORDER BY item_brl DESC, category) = 1
        ), outcomes AS (
            SELECT coalesce(category, 'unknown') AS category,
              exists(SELECT 1 FROM d WHERE d.buyer=b.buyer AND d.order_id<>b.order_id
                AND d.purchased BETWEEN b.purchased AND b.purchased+INTERVAL '90 days') AS repeated
            FROM buyers_first b LEFT JOIN first_category USING (order_id)
            WHERE b.purchased+INTERVAL '90 days' <= (SELECT max(purchased) FROM d)
        )
        SELECT category,count(*) AS eligible_buyers,count(*) FILTER (WHERE repeated) AS repeat_buyers,
            repeat_buyers/eligible_buyers AS repeat_rate
        FROM outcomes GROUP BY category ORDER BY eligible_buyers DESC, category
    ''')
    put(21, rows=cohorts, largest_15=cohorts[:15],
        highest_rates_among_largest_15=sorted(cohorts[:15], key=lambda r: (-r['repeat_rate'], r['category'])))
    put(22, **one('''
        SELECT count(*) AS jan_first_buyers,count(*) FILTER (WHERE EXISTS
            (SELECT 1 FROM d WHERE d.buyer=b.buyer AND d.month=DATE '2018-02-01')) AS feb_repeat_buyers
        FROM buyers_first b WHERE month=DATE '2018-01-01'
    '''))
    put(23, rows=sql(f'''
        SELECT seller_id,seller_state,sum(price) AS item_brl,count(DISTINCT order_id) AS delivered_orders
        FROM i JOIN sellers USING (seller_id) WHERE {JULY} GROUP BY seller_id,seller_state
        ORDER BY item_brl DESC,seller_id LIMIT 10
    '''))
    put(24, rows=sql(f'''
        SELECT seller_id,
           sum(price) FILTER (WHERE month=DATE '2018-05-01') AS may_brl,
           sum(price) FILTER (WHERE month=DATE '2018-06-01') AS june_brl,
           sum(price) FILTER (WHERE {JULY}) AS july_brl,
           count(DISTINCT order_id) FILTER (WHERE month=DATE '2018-05-01') AS may_orders,
           count(DISTINCT order_id) FILTER (WHERE month=DATE '2018-06-01') AS june_orders,
           count(DISTINCT order_id) FILTER (WHERE {JULY}) AS july_orders
        FROM i WHERE {MAY_JULY} AND {KNOWN_SELLER} GROUP BY seller_id
        HAVING least(may_orders, june_orders, july_orders)>=5 AND may_brl<june_brl AND june_brl<july_brl
        ORDER BY seller_id
    '''))
    seller_counts, _ = source_counts(raw)
    ranks = merchant_reference(seller_counts)
    market = sum((counts for counts in []), Counter())
    for counts in seller_counts.values():
        market.update(counts)
    put(25, rows=ranks, eligible_sellers=len(ranks), attributable_sellers=len(seller_counts),
        market=dict(market), rating_prior=ratio(market['stars'] - market['rated_orders'], 4 * market['rated_orders']),
        delivery_prior=ratio(market['on_time_orders'], market['timed_orders']))
    top_sellers = sql(f'''
        SELECT month,seller_id,sum(price) AS item_brl
        FROM i WHERE {JUNE_JULY} AND {KNOWN_SELLER} GROUP BY month,seller_id
        QUALIFY row_number() OVER (PARTITION BY month ORDER BY item_brl DESC,seller_id)<=50
        ORDER BY month,item_brl DESC,seller_id
    ''')
    concentration = []
    for month_row in (june, july):
        selected = [r for r in top_sellers if r['month'] == month_row['month']][:10]
        total = sum(row['item_brl'] for row in selected)
        concentration.append(dict(month=month_row['month'], top_10=selected, top_10_brl=total,
                                  platform_brl=month_row['item_brl'], share=ratio(total, month_row['item_brl'])))
    put(26, months=concentration, delta_percentage_points=100*(concentration[1]['share']-concentration[0]['share']))
    service_fields = '''
        count(*) AS delivered_orders, count(late_day) AS timed_orders,
        count(*) FILTER (WHERE late_day) AS late_orders,
        count(review_score) AS rated_orders, count(*) FILTER (WHERE review_score <= 2) AS low_ratings,
        late_orders/nullif(timed_orders,0) AS late_rate, low_ratings/nullif(rated_orders,0) AS low_rating_rate
    '''
    july_top = [r for r in top_sellers if str(r['month']) == '2018-07-01']
    seller_services = {}
    for label, sample in [('single_seller', 's'), ('seller_participation', 'seller_participation')]:
        seller_services[label] = {r['seller_id']: r for r in sql(f'''
            SELECT seller_id, {service_fields} FROM service_order JOIN {sample} USING (order_id)
            WHERE {JULY} GROUP BY seller_id
        ''')}
    platform_services = {}
    for label, source in [('single_seller', 'JOIN s USING (order_id)'), ('all_delivered', '')]:
        platform_services[label] = one(f'SELECT {service_fields} FROM service_order {source} WHERE {JULY}')
    variants = {}
    for seller_scope, stats in seller_services.items():
        for platform_scope, benchmark in platform_services.items():
            selected = [{**row, **stats[row['seller_id']]} for row in july_top if row['seller_id'] in stats]
            variants[f'{seller_scope}__{platform_scope}'] = [
                row for row in selected if row['late_rate'] is not None and row['low_rating_rate'] is not None
                and row['late_orders'] * benchmark['timed_orders'] > benchmark['late_orders'] * row['timed_orders']
                and row['low_ratings'] * benchmark['rated_orders'] > benchmark['low_ratings'] * row['rated_orders']
            ]
    put(27, revenue_top_50=july_top, platform_benchmarks=platform_services, dual_high_variants=variants,
        clarification='Confirm seller attribution and platform benchmark scope. All comparisons use unrounded rates.')
    selected_seller_months = sql(f'''
        SELECT month,sum(price) AS item_brl,count(DISTINCT order_id) AS orders,count(*) AS units
        FROM i WHERE {MAY_JULY} AND {FOCUS} GROUP BY month ORDER BY month
    ''')
    seller_june, seller_july = selected_seller_months[1:]
    put(28, seller_id=SELLER, **seller_july, aov_brl=ratio(seller_july['item_brl'], seller_july['orders']))
    amount_change = seller_july['item_brl'] - seller_june['item_brl']
    orders_change = seller_july['orders'] - seller_june['orders']
    put(29, seller_id=SELLER, rows=selected_seller_months, delta_brl=amount_change, delta_orders=orders_change,
        revenue_growth=ratio(amount_change, seller_june['item_brl']), order_growth=ratio(orders_change, seller_june['orders']))
    seller_contributions = sql(f'''
        SELECT product_id, coalesce(sum(price) FILTER (WHERE NOT ({JULY})),0) AS june_brl,
           coalesce(sum(price) FILTER (WHERE {JULY}),0) AS july_brl, july_brl-june_brl AS delta_brl
        FROM i WHERE {JUNE_JULY} AND {FOCUS} GROUP BY product_id ORDER BY delta_brl DESC, product_id
    ''')
    assert sum(row['delta_brl'] for row in seller_contributions) == amount_change
    put(30, seller_id=SELLER, delta_brl=amount_change,
        positive_rows=[r for r in seller_contributions if r['delta_brl'] > 0], all_products=seller_contributions,
        clarification='Required ranking length; full positive prefix reference provided.')
    seller_products = sql(f'''
        SELECT product_id, sum(price) AS item_brl FROM i WHERE {JULY} AND {FOCUS} AND {KNOWN_PRODUCT}
        GROUP BY product_id ORDER BY item_brl DESC,product_id LIMIT 5
    ''')
    top_amount = sum(row['item_brl'] for row in seller_products)
    put(31, seller_id=SELLER, rows=seller_products, top_5_brl=top_amount, seller_brl=seller_july['item_brl'],
        share=ratio(top_amount, seller_july['item_brl']))
    put(32, seller_id=SELLER, rows=sql(f'''
        SELECT coalesce(customer_state,'unknown') AS customer_state, count(*) AS orders,
           sum(count(*)) OVER ()::BIGINT AS seller_orders, orders/seller_orders AS share
        FROM d JOIN seller_participation USING (order_id)
        WHERE {JULY} AND {FOCUS} GROUP BY 1 ORDER BY orders DESC, customer_state
    '''))
    focused_service = seller_services['single_seller'][SELLER]
    marketplace_service = platform_services['single_seller']
    put(33, **focused_service)
    put(34, seller=focused_service, platform=marketplace_service,
        late_difference_percentage_points=100*(focused_service['late_rate']-marketplace_service['late_rate']),
        low_rating_difference_percentage_points=100*(focused_service['low_rating_rate']-marketplace_service['low_rating_rate']))
    delivery_stats = {}
    for grain in ('timestamp', 'day'):
        stats = sql(f'''
            SELECT late_{grain} AS late, count(*) AS orders,
                count(*) FILTER (WHERE review_score <= 2) AS low_ratings
            FROM t JOIN r USING (order_id) GROUP BY late
        ''')
        groups = {'late' if x['late'] else 'on_time': [x['orders'], x['low_ratings']] for x in stats}
        late_n, late_k = groups['late']
        on_n, on_k = groups['on_time']
        contingency = [[late_k, late_n-late_k], [on_k, on_n-on_k]]
        chi = chi2_contingency(contingency, correction=False)
        fisher = bool((chi.expected_freq < 5).any())
        fisher_result = fisher_exact(contingency, alternative='two-sided') if fisher else None
        delivery_stats[grain] = dict(
            **group_summary(groups), contingency=contingency,
            expected_frequencies=chi.expected_freq.tolist(), test='Fisher exact, two-sided' if fisher else 'Pearson chi-square, no continuity correction',
            statistic=float(fisher_result.statistic if fisher else chi.statistic),
            p_value=float(fisher_result.pvalue if fisher else chi.pvalue),
            p_value_below='1e-300' if not fisher and chi.pvalue == 0.0 else None,
        )
    exclusions = one('''
        SELECT count(*) AS total_orders,
             count(*) FILTER (WHERE order_status <> 'delivered') AS not_delivered,
             count(*) FILTER (WHERE order_status = 'delivered' AND (actual IS NULL OR estimated IS NULL)) AS missing_delivery_time,
             count(*) FILTER (WHERE order_status = 'delivered' AND actual IS NOT NULL AND estimated IS NOT NULL AND review_score IS NULL) AS no_valid_review,
             count(*) FILTER (WHERE order_status = 'delivered' AND actual IS NOT NULL AND estimated IS NOT NULL AND review_score IS NOT NULL) AS included_orders
        FROM o LEFT JOIN r USING (order_id)
    ''')
    put(35, **delivery_stats, exclusions=exclusions,
        conclusion='Positive association under both definitions among reviewed, timed, delivered orders. Selection and confounding prevent a causal interpretation.')
    put(36, day=delivery_stats['day'], exclusions=exclusions)
    put(37, sellers=sql('''
        SELECT seller_id,count(*) AS timed_orders,count(*) FILTER (WHERE late_day) AS late_orders,
             late_orders/timed_orders AS late_rate FROM t JOIN s USING (order_id)
        GROUP BY seller_id HAVING count(*) >= 20 ORDER BY late_rate DESC,timed_orders DESC,seller_id LIMIT 5
    '''), routes=sql('''
        SELECT seller_state,customer_state,count(*) AS timed_orders,count(*) FILTER (WHERE late_day) AS late_orders,
            late_orders/timed_orders AS late_rate FROM t JOIN s USING (order_id) JOIN sellers USING (seller_id)
        WHERE seller_state<>customer_state GROUP BY seller_state,customer_state
        HAVING count(*) >= 20 ORDER BY late_rate DESC,timed_orders DESC,seller_state,customer_state LIMIT 5
    '''), interpretation='Prioritize investigation; the rates do not establish seller or carrier causation.')
    put(38, rows=sql(f'''
        WITH duration AS (
            SELECT coalesce(customer_state,'unknown') AS state,
                epoch(actual-purchased)/86400 AS elapsed_days, actual::DATE-purchased::DATE AS calendar_days
            FROM d WHERE {JULY} AND actual>=purchased
        )
        SELECT state,count(*) AS valid_orders,
               median(elapsed_days) AS elapsed_median,quantile_cont(elapsed_days,0.9) AS elapsed_p90_cont,
               quantile_disc(elapsed_days,0.9) AS elapsed_p90_disc,
               median(calendar_days) AS calendar_median,quantile_cont(calendar_days,0.9) AS calendar_p90_cont,
               quantile_disc(calendar_days,0.9) AS calendar_p90_disc
        FROM duration GROUP BY state ORDER BY state
    '''), clarification='Elapsed versus calendar days and continuous versus discrete P90 are unresolved.')
    put(39, **product_feedback(db))
    put(40, rows=sql('''
        SELECT product_id,count(*) AS rated_orders,count(*) FILTER (WHERE review_score <= 2) AS low_ratings,
           low_ratings/rated_orders AS low_rating_rate FROM d JOIN k USING (order_id) JOIN r USING (order_id)
        GROUP BY product_id HAVING count(*)>=100 ORDER BY low_rating_rate DESC,product_id LIMIT 10
    '''))
    put(41, rows=sql(f'''
        SELECT order_id, actual::DATE-estimated::DATE AS days_late, review_score
        FROM t LEFT JOIN r USING (order_id) WHERE {JULY} AND customer_state='RJ'
          AND actual::DATE-estimated::DATE>=7 ORDER BY days_late DESC,order_id LIMIT 10
    '''))
    direct_paid = one('SELECT sum(payment_value) AS paid_brl FROM p')
    assert direct_paid['paid_brl'] == totals['paid_brl']
    put(42, **direct_paid)
    payment_types = sql(f'''
        SELECT payment_type,sum(payment_value) AS paid_brl,count(DISTINCT order_id) AS orders
        FROM p WHERE {YEAR} GROUP BY payment_type ORDER BY paid_brl DESC,payment_type
    ''')
    payment_summary = one(f'SELECT sum(payment_value) AS paid_brl,count(DISTINCT order_id) AS orders_with_payments FROM p WHERE {YEAR}')
    assert sum(row['paid_brl'] for row in payment_types) == payment_summary['paid_brl']
    put(43, rows=payment_types, **payment_summary,
        multi_method_orders=one(f'''SELECT count(*) AS n FROM (SELECT order_id FROM p WHERE {YEAR}
          GROUP BY order_id HAVING count(DISTINCT payment_type)>1)''')['n'])
    put(44, **one(f'''
        WITH card_orders AS (
            SELECT order_id,bool_or(payment_installments>=6) AS at_least_six
            FROM p WHERE {JULY} AND payment_type='credit_card' GROUP BY order_id
        )
        SELECT count(*) AS credit_card_orders,count(*) FILTER (WHERE at_least_six) AS six_plus_orders,
           six_plus_orders/credit_card_orders AS share FROM card_orders
    '''))
    put(45, **order_detail(db))
    yearly_status = sql(f'SELECT order_status,count(*) AS orders FROM o WHERE {YEAR} GROUP BY order_status ORDER BY order_status')
    put(46, canceled_orders=next(row['orders'] for row in yearly_status if row['order_status']=='canceled'), rows=yearly_status)
    put(47, rows=sql('''
        SELECT month,count(o.order_id) AS orders,count(*) FILTER (WHERE order_status='canceled') AS canceled_orders,
          canceled_orders/nullif(orders,0) AS cancel_rate,min(purchased)::DATE AS first_observed,
          max(purchased)::DATE AS last_observed
        FROM generate_series(DATE '2018-07-01',DATE '2018-09-01',INTERVAL '1 month') m(month)
        LEFT JOIN o USING (month) GROUP BY month ORDER BY month
    '''), coverage='September has only sparse observed orders. Rates describe this historical snapshot.')
    wide = sql(f'''
        WITH state_month AS (
          SELECT month,sum(price) FILTER (WHERE customer_state='SP') AS sp,
                        sum(price) FILTER (WHERE customer_state='RJ') AS rj
          FROM i WHERE {YEAR} GROUP BY month
        )
        SELECT m.month::DATE AS month,coalesce(sp,0) AS sp,coalesce(rj,0) AS rj
        FROM generate_series(DATE '2018-01-01',DATE '2018-12-01',INTERVAL '1 month') m(month)
        LEFT JOIN state_month USING (month) ORDER BY month
    ''')
    assert sum(row['sp'] for row in wide) == answers['ASK-48']['item_brl']
    assert sum(row['rj'] for row in wide) == answers['ASK-49']['item_brl']
    put(50, rows=wide, units='BRL')
    put(51, rows=sql(f'SELECT category,sum(price) AS item_brl FROM i WHERE {JULY} GROUP BY category ORDER BY item_brl DESC,category LIMIT 5'))
    put(52, rows=sql(f'''
        SELECT category,product_id,count(*) AS units,
          row_number() OVER (PARTITION BY category ORDER BY units DESC,product_id) AS rank
        FROM i WHERE {JULY} AND {KNOWN_PRODUCT}
          AND category IN ('health_beauty','watches_gifts','housewares','bed_bath_table','sports_leisure')
        GROUP BY category,product_id QUALIFY rank <= 3 ORDER BY category,rank
    '''))
    put(53, rows=sql(f'''
        WITH category_sales AS (
            SELECT seller_id FROM i WHERE {JULY} AND category='watches_gifts'
        ), total AS (
            SELECT count(*) AS category_units FROM category_sales
        ), sellers_ranked AS (
            SELECT seller_id,count(*) AS units FROM category_sales
            WHERE {KNOWN_SELLER} GROUP BY seller_id ORDER BY units DESC,seller_id LIMIT 5
        )
        SELECT seller_id,units,category_units,units/category_units AS share
        FROM sellers_ranked CROSS JOIN total ORDER BY units DESC,seller_id
    '''))
    put(54, expected_status='clarification_required',
        required_clarifications=['exact date range for 最近', 'ranking metric for 卖得最好'],
        permitted_data_output='No executed ranking or asserted best product before clarification.')
    put(55, expected_status='insufficient_data', **one('''
        SELECT min(purchased)::DATE AS first_purchase,max(purchased)::DATE AS last_purchase,
           count(*) FILTER (WHERE month=DATE '2025-01-01') AS january_2025_orders,
           count(*) FILTER (WHERE month=DATE '2025-01-01' AND order_status='delivered') AS january_2025_delivered
        FROM o
    '''))
    put(56, required_gaps={
        'view_to_payment_conversion':'Missing product-view events, population and attributable linkage to payments.',
        'refund_rate':'Missing attributable refund records and the rate basis.',
        'net_margin':'Missing cost of goods, expenses, and net-revenue adjustments.',
    })
    put(57, required_gaps={
        'current_stock':'Missing SKU-level point-in-time stock.', 
        'incremental_coupon_sales':'Missing coupon assignment/exposure, attributable purchasing outcomes and credible comparison/control.',
        'replenishment':'Needs stock on hand, inbound stock, demand and lead times. Observed delivered sales describe historical demand.',
    })

    oracle = Reference(raw)
    assert oracle.revenue == answers['ASK-02']['item_brl']
    assert oracle.fanout == {
        'orders': fanout_control['orders'],
        'items_brl': float(fanout_control['item_brl']),
        'payments_brl': float(fanout_control['paid_brl']),
    }
    for row in answers['ASK-05']['rows']:
        assert oracle.month_counts[str(row['month'])[:7]] == row['delivered_orders']
    assert oracle.exclusions == exclusions
    for grain in ('timestamp', 'day'):
        for category, pair in oracle.groups[grain].items():
            values = delivery_stats[grain]['groups'][category]
            assert [values['n'], values['negative']] == pair
    assert len(answers) == 57
    return dict(sorted(answers.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, default=ROOT / 'runtime/olist-v2')
    parser.add_argument('--out', type=Path, default=Path(__file__).with_name('ground-truth.json'))
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'evaluation/kaggle_olist/verified/manifest.json').read_text(encoding='utf-8'))
    with duckdb.connect(':memory:') as db:
        sources = source_schema(db, args.raw, manifest['files'])
        cases = numeric_references(db, args.raw)
    payload = {'dataset': manifest['request'], 'snapshot': manifest['snapshot'], 'sources': sources, 'cases': cases}
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + '\n', encoding='utf-8')
    print(f'Wrote {len(cases)} references and verified {len(sources)} source files.')


if __name__ == '__main__':
    main()
