# Ask the agent natural-language query test questions

Use the Olist v2 data in `runtime/olist-v2`. Copy the questions one at a time into **Ask the agent → Custom question**. Each question can be submitted on its own and does not depend on an earlier turn. Question 54 is deliberately vague, to test whether the system asks for clarification.

## 1. Platform sales and business trends

1. How many orders does the platform have in total? How many of them were delivered and how many were canceled?
2. What is the total item revenue?
3. For delivered orders, what are the item revenue, the freight and the amount paid? Report all three in Brazilian reais.
4. What is the average order value for delivered orders across the platform?
5. How many delivered orders were there in each month of 2017?
6. From January to July 2018, what were the monthly item revenue, delivered order count and average order value? Plot the trend by month.
7. How much did item revenue in the first quarter of 2018 grow compared with the same period in 2017? Show me both period amounts, the increase and the growth rate.
8. How much more was sold in July 2018 than in June? How did the number of buyers, purchase frequency and average order value each change? Which categories contributed most to the revenue growth?

## 2. Categories, products and prices

9. Ranked by item revenue in 2018, which are the top 10 categories?
10. What were the 10 best-selling products in July 2018? Rank by delivered item units and list the product ID, category and units sold.
11. In July 2018, which categories sold more units than in June but had lower revenue? List the units sold, revenue and average realized unit price for each of the two months.
12. In July 2018, which categories lost the most units compared with June? How many sellers made a sale in each of these categories in July?
13. In July 2018, in which categories did more than half of the revenue come from a single seller? List the category, the leading seller ID and its share of revenue.
14. When the average realized unit price of the same product rises or falls between two adjacent months, how do units sold usually change? Group by price increase, price decrease and unchanged price, and give the sample size.
15. Suppose it is now the end of July 2018. Looking only at delivered units from May to July, which products should go on the August replenishment review list? Show me the units sold in each month.

## 3. Regions and buyers

16. What was the item revenue of delivered orders in São Paulo state (SP) in 2018? Count by delivery location.
17. Which delivery state had the most delivered orders in 2018? Show me the top 5 and each state's share of the platform total.
18. Within SP state in 2018, which delivery cities had the most delivered orders? List the top 5.
19. Which 5 categories had the highest revenue in SP state in 2018? Where does each rank by platform-wide revenue for the same period?
20. In the first half of 2018, how many unique buyers did the platform have each month? How many of them were completing their first delivered order in this dataset?
21. Grouped by the category of the first purchase, which categories have buyers who are more likely to repurchase within 90 days of the first order? List the number of buyers observable for the full 90 days, the number of repeat buyers and the repeat rate.
22. Of the buyers who completed their first order in January 2018, how many placed another delivered order in February 2018? Deduplicate by cross-order buyer identity.

## 4. Platform seller operations

23. Who were the 10 sellers with the highest item revenue in July 2018? List the seller ID, state, revenue and delivered order count.
24. From May to July 2018, which sellers had revenue rise for two consecutive months and had at least 5 delivered orders in every month?
25. Combining customer ratings and on-time delivery performance, which sellers have the highest service score? Also show me the number of rated orders and the number of orders with complete delivery times.
26. In July 2018, what share of platform item revenue did the top 10 sellers account for in total? Compared with the share of the top 10 sellers in June 2018, has revenue become more concentrated?
27. Which sellers ranked in the top 50 by revenue in July 2018 and also had both a late delivery rate and a negative review rate among rated orders above the platform average for the same period? List both rates and their denominators.

## 5. Single-seller business analysis

28. For seller `5656537e588803a555b8eb41f07a944b` in July 2018, what were the item revenue, delivered order count, units sold and average order value? Count only the items sold by this seller in the revenue.
29. For seller `5656537e588803a555b8eb41f07a944b` from May to July 2018, what were the monthly item revenue and delivered order count? How much did each grow in July 2018 compared with June?
30. How much higher was the item revenue of seller `5656537e588803a555b8eb41f07a944b` in July 2018 than in June? Which products contributed the largest increase? List the product ID, the revenue in each of the two months and the difference.
31. What were the 5 products with the highest revenue for seller `5656537e588803a555b8eb41f07a944b` in July 2018? What share of the seller's item revenue for that month do they account for in total?
32. To which states were the delivered orders of seller `5656537e588803a555b8eb41f07a944b` mainly shipped in July 2018? List the order count and share by delivery state.
33. Among the single-seller delivered orders of seller `5656537e588803a555b8eb41f07a944b` in July 2018, how many had an actual delivery date later than the estimated delivery date? How many of the rated orders were 1–2 stars? List the denominator and rate for each.
34. By how many percentage points were the late delivery rate and the negative review rate of seller `5656537e588803a555b8eb41f07a944b` in July 2018 above or below the platform level for the same period? Count only single-seller delivered orders on both sides, judge lateness by calendar day and treat 1–2 stars as a negative review.

## 6. Fulfillment and reviews

35. Is late delivery associated with negative reviews?
36. Across all orders, judging lateness by the end of the promised delivery day, what are the negative review rates of the late group and the on-time group? How many rated orders does each group have, and what is the difference in percentage points?
37. Which sellers and interstate shipping lanes should be investigated first for delays? Each group needs at least 20 delivered orders with both actual and estimated delivery times, and list the top 5 sellers and the top 5 lanes.
38. In July 2018, how many days did it take from purchase to delivery in each delivery state? List the median, the 90th percentile and the number of valid orders.
39. Among delivered orders purchased in July 2018, which products most deserve priority investigation for negative reviews? Sort by the number of 1–2 star orders, and also list the number of rated orders, the negative review rate and the problems that recur in the comments.
40. Which products have at least 100 rated orders and the highest negative review rate? List the top 10.
41. Among orders shipped to RJ state in July 2018, which arrived at least 7 calendar days later than estimated? List the 10 worst by days late with their review scores.

## 7. Payments, order detail and reconciliation

42. What is the cumulative amount paid for delivered orders?
43. For delivered orders in 2018, what are the amount paid and the number of orders involved for each payment method? When one order uses several methods, explain how the order count is calculated.
44. Among delivered orders paid by credit card in July 2018, how many had at least one credit card payment record split into 6 or more installments? What share of credit card orders is that?
45. Find a delivered order that has both multiple items and multiple payment records, and show me the order ID, item detail, payment detail and order summary. What are the item amount, freight and amount paid?
46. How many orders were canceled in 2018 in total?
47. What was the cancellation rate for each month of the third quarter of 2018? Count by purchase month and use all orders of that month as the denominator.

## 8. Regional comparison and category drill-down

48. What was the item revenue of delivered orders with a delivery location in SP state in 2018?
49. What was the item revenue of delivered orders with a delivery location in RJ state in 2018?
50. Put the 2018 item revenue of delivered orders for SP state and RJ state in one table by purchase month, with one row per month and one column per state. Keep the row even when a month has no revenue.
51. In July 2018, which were the top 5 categories by item revenue of delivered orders?
52. In July 2018, among the 5 categories `health_beauty`, `watches_gifts`, `housewares`, `bed_bath_table` and `sports_leisure`, what were the 3 best-selling products in each category? Rank by delivered units and list the category, product ID and units sold.
53. In July 2018, in the `watches_gifts` (watches and gifts) category, which sellers sold the most units? List the top 5 sellers by delivered units and each one's share of the category's units.

## 9. Ambiguity, empty results and data boundaries

54. Which product has been selling best recently?
55. What was the item revenue in January 2025?
56. For each category in July 2018, what were the conversion rate from product view to payment, the refund rate and the net profit margin?
57. Which SKUs are low on stock right now? Can the extra sales from the last coupon campaign be used to calculate next month's replenishment quantity?
