from decimal import Decimal

import duckdb
import pytest

from commerce.data import build_db
from test_warehouse import order, review, write_sources


@pytest.fixture
def warehouse(tmp_path):
    def placed(key, day, customer, **kw):
        return order(key, **kw) | dict(customer_id=customer, order_purchase_timestamp='2018-' + day)

    def item(order_id, sequence, product_id, seller_id, price):
        return dict(order_id=order_id, order_item_id=sequence, product_id=product_id,
                    seller_id=seller_id, price=price, freight_value=1)

    def pay(order_id, sequence, method, installments, amount):
        return dict(order_id=order_id, payment_sequential=sequence, payment_type=method,
                    payment_installments=installments, payment_value=amount)

    data = tmp_path / 'csv'
    write_sources(data, {
        'orders': [
            placed('A', '01-01', 'C1', delivery='2018-01-11'),
            placed('B', '01-02', 'C2', delivery='2018-01-10 23:30:00'),
            placed('C', '02-01', 'C3', delivery='2018-02-11') | {'order_estimated_delivery_date': '2018-02-10'},
            placed('D', '02-02', 'C4', delivery='2018-02-10') | {'order_estimated_delivery_date': '2018-02-10'},
            placed('E', '02-03', 'C5', delivery='2018-02-17') | {'order_estimated_delivery_date': '2018-02-10'},
            placed('F', '03-02', 'C6', delivery='2018-03-04') | {'order_estimated_delivery_date': '2018-03-05'},
            placed('G', '03-03', 'C1', status='canceled'),
            placed('H', '02-04', 'C6', delivery=None),
        ],
        'customers': [dict(customer_id='C' + str(i), customer_unique_id='buyer' + str(j), customer_state=state)
                      for i, j, state in [(1,1,'SP'), (2,2,'RJ'), (3,1,'SP'), (4,3,'RJ'), (5,1,'SP'), (6,4,'RJ')]],
        'products': [dict(product_id='P', product_category_name='books'),
                     dict(product_id='Q', product_category_name='art'),
                     dict(product_id='R', product_category_name='art')],
        'sellers': [dict(seller_id='S', seller_state='SP'), dict(seller_id='T', seller_state='RJ')],
        'order_items': [item(*row) for row in [
            ('A', 1, 'P', 'S', 10), ('A', 2, 'P', 'S', 10), ('B', 1, 'Q', 'T', 20),
            ('C', 1, 'P', 'S', 12), ('C', 2, 'R', 'S', 12), ('D', 1, 'Q', 'T', 2),
            ('D', 2, 'Q', 'T', 2), ('D', 3, 'Q', 'T', 2), ('E', 1, 'P', 'S', 4),
            ('E', 2, 'P', 'T', 8), ('F', 1, 'P', 'S', 45), ('G', 1, 'P', 'S', 1000),
            ('H', 1, 'P', 'T', 2),
        ]],
        'order_payments': [pay(*row) for row in [
            ('A', 1, 'credit_card', 6, 10), ('A', 2, 'credit_card', 1, 9), ('A', 3, 'voucher', 1, 3),
            ('C', 1, 'credit_card', 1, 15), ('C', 2, 'voucher', 6, 11),
            ('D', 1, 'credit_card', 6, 3), ('D', 2, 'credit_card', 6, 6),
            ('G', 1, 'credit_card', 6, 1001),
        ]],
        'order_reviews': [review('A', 5), review('C', 4), review('C', 2, 'b', '2018-02-15'),
                          review('D', 1), review('H', 2)],
    })
    path = tmp_path / 'fixture.duckdb'
    build_db(data, path, 'fixture')
    return path


def query(db, name, arguments=None, start='2018-02-01', end='2018-03-01'):
    from commerce.advanced_analytics import OPERATIONS

    assert name in OPERATIONS, f'{name} is not available to the typed planner'
    model, compile_sql, _ = OPERATIONS[name]
    sql, evidence = compile_sql(model.model_validate(arguments or {}), start, end)
    assert evidence['grain']
    with duckdb.connect(str(db), read_only=True) as connection:
        result = connection.execute(sql)
        columns = [col[0] for col in result.description]
        return [dict(zip(columns, row)) for row in result.fetchall()]


def test_changed_category_revenue_and_units_use_same_two_complete_months(warehouse):
    rows = query(warehouse, 'category_change', {'change': 'units_up_revenue_down'})
    assert [row['category'] for row in rows] == ['art']
    row = rows[0]
    assert (row['prior_units'], row['units'], row['item_revenue']) == (1, 4, Decimal('18.00'))
    assert row['unit_price'] == 4.5


def test_category_concentration_is_strict_and_ranks_use_destination_state(warehouse):
    concentrated = query(warehouse, 'category_seller_concentration', {'minimum_share': .5})
    assert [(row['category'], row['seller_id']) for row in concentrated] == [('art', 'S'), ('books', 'S')]
    ranks = query(warehouse, 'regional_category_rank', {'state': 'RJ', 'limit': 1})
    assert [(row['category'], row['region_rank'], row['platform_rank']) for row in ranks] == [('art', 1, 2)]


def test_buyer_activity_uses_first_observed_delivered_purchase(warehouse):
    activity = query(warehouse, 'buyer_activity')
    assert [(r['unique_buyers'], r['first_buyers']) for r in activity] == [(3, 2)]
    cohort = query(warehouse, 'buyer_cohort', {'cohort_start': '2018-01-01', 'cohort_end': '2018-02-01'})
    assert [(r['cohort_buyers'], r['repeat_buyers']) for r in cohort] == [(2, 1)]


def test_seller_month_comparisons_and_concentration(warehouse):
    growth = query(warehouse, 'seller_growth', {'seller_id': 'S'}, '2018-01-01', '2018-04-01')
    assert [r['item_revenue'] for r in growth] == [20, 28, 45]
    assert growth[-1]['revenue_change'] == 17
    steady = query(warehouse, 'seller_growth', {'minimum_orders': 1}, '2018-01-01', '2018-04-01')
    assert [(r['seller_id'], r['months_with_growth']) for r in steady] == [('S', 2)]
    ranks = query(warehouse, 'seller_concentration', {'limit': 1}, '2018-01-01', '2018-03-01')
    assert [r['top_seller_revenue'] for r in ranks] == [20, 28]
    assert ranks[1]['share_change_pp'] == pytest.approx(100 * (28 / 44 - 20 / 40))


def test_seller_product_mix_and_destination_deduplication(warehouse):
    top = query(warehouse, 'seller_product_mix', {'seller_id': 'S', 'limit': 1})
    assert [(x['product_id'], x['item_revenue'], x['top_share']) for x in top] == [
        ('P', 16, pytest.approx(16/28))]
    contributors = query(warehouse, 'seller_product_mix', {'seller_id': 'S', 'mode': 'contribution'})
    assert [(x['product_id'], x['revenue_change'], x['seller_revenue_change']) for x in contributors] == [('R', 12, 8)]
    locations = query(warehouse, 'seller_destination_mix', {'seller_id': 'S'})
    assert [(x['state'], x['orders'], x['seller_orders'], x['share']) for x in locations] == [('SP', 2, 2, 1.0)]


def test_seller_product_contribution_preserves_net_change_without_positive_products(warehouse):
    summary, = query(warehouse, 'seller_product_mix', {
        'seller_id': 'S', 'mode': 'contribution', 'comparison_start': '2018-01-01', 'comparison_end': '2018-02-01',
    }, '2018-04-01', '2018-05-01')
    assert summary['product_id'] is None and summary['seller_revenue_change'] == -20


def test_service_review_and_delivery_rates_have_independent_denominators(warehouse):
    row, = query(warehouse, 'seller_service', {'seller_id': 'T', 'benchmark': True})
    assert (row['delivered_orders'], row['timed_orders'], row['rated_orders'], row['low_ratings']) == (2, 1, 2, 2)
    assert (row['platform_timed_orders'], row['platform_rated_orders']) == (2, 3)
    assert row['late_difference_pp'] == -50
    ranks = query(warehouse, 'product_review_rate', {'minimum_reviews': 1, 'limit': 10})
    assert [(x['product_id'], x['rated_orders'], x['low_ratings']) for x in ranks] == [('P', 1, 1), ('Q', 1, 1)]


def test_delivery_quantile_supports_explicit_basis_and_keeps_unrated_late_orders(warehouse):
    durations = query(warehouse, 'delivery_duration', {'duration': 'elapsed', 'percentile_method': 'continuous'})
    assert [(x['state'], x['valid_orders']) for x in durations] == [('RJ', 1), ('SP', 2)]
    late = query(warehouse, 'late_order_details', {'state': 'SP', 'minimum_days': 7, 'limit': 10})
    assert [(x['order_id'], x['days_late'], x['review_score']) for x in late] == [('E', 7, None)]


def test_payment_method_and_installment_use_distinct_matching_orders(warehouse):
    breakdown = query(warehouse, 'payment_breakdown')
    assert [(r['payment_type'], r['payment_total'], r['orders']) for r in breakdown] == [
        ('credit_card', 24, 2), ('voucher', 11, 1)]
    installments, = query(warehouse, 'payment_installments', {'method': 'credit_card', 'minimum_installments': 6})
    assert (installments['matching_orders'], installments['method_orders'], installments['share']) == (1, 2, .5)


def test_record_reconciliation_preserves_item_and_payment_sequences(warehouse):
    rows = query(warehouse, 'order_reconciliation', start=None, end=None)
    assert {row['order_id'] for row in rows} == {'A'}
    assert [row['sequence'] for row in rows if row['record_type'] == 'item'] == [1, 2]
    assert [row['sequence'] for row in rows if row['record_type'] == 'payment'] == [1, 2, 3]
    summary, = [row for row in rows if row['record_type'] == 'total']
    assert (summary['item_revenue'], summary['freight_total'], summary['payment_total']) == (20, 2, 22)


def test_item_unit_rank_partitions_before_rank_cutoff_and_uses_full_denominator(warehouse):
    products = query(warehouse, 'item_unit_rank', {'entity': 'product', 'per_category': True, 'limit': 1})
    assert [(x['category'], x['product_id'], x['units'], x['rank']) for x in products] == [
        ('art', 'Q', 3, 1), ('books', 'P', 4, 1)]
    merchants = query(warehouse, 'item_unit_rank', {'entity': 'seller', 'categories': ['books'], 'limit': 1})
    assert [(x['seller_id'], x['units'], x['category_units'], x['share']) for x in merchants] == [
        ('S', 2, 4, .5)]


def test_operation_arguments_are_typed_and_forbid_extra_fields(warehouse):
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        query(warehouse, 'seller_concentration', {'limit': 1, 'statement': 'untrusted'})
    with pytest.raises(ValidationError):
        query(warehouse, 'late_order_details', {'state': 'xxx', 'minimum_days': 1})
    assert query(warehouse, 'seller_destination_mix', {'seller_id': "O'Neil"}) == []
