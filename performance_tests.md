# Performance Testing & Index Optimization

## Overview

Performance testing was conducted on the PostgreSQL analytics layer to evaluate query execution times, inspect execution plans and assess the role of database indexes in query performance.

The tests involved:

- PostgreSQL
- `EXPLAIN (ANALYZE, BUFFERS)`
- Sequential and index scans
- JOIN operations
- Aggregation queries

The objective was to examine query execution strategies, understand how indexes are used by the PostgreSQL query planner and evaluate performance across different filtering, lookup and aggregation scenarios.

## Indexes

Indexes were reviewed and created across the `clean` and `analytics` schemas to support primary key constraints, foreign key relationships and query performance.

### Primary Key and Unique Indexes

The following unique indexes were created automatically or explicitly to enforce primary key and unique constraints.

**Analytics schema**

| Table | Index | Column(s) | Purpose |
|---|---|---|---|
| `dim_customers` | `dim_customers_pkey` | `customer_id` | Primary key |
| `dim_date` | `dim_date_pkey` | `date_key` | Primary key |
| `dim_date` | `dim_date_full_date_key` | `full_date` | Unique date constraint |
| `dim_products` | `dim_products_pkey` | `product_id` | Primary key |
| `dim_sellers` | `dim_sellers_pkey` | `seller_id` | Primary key |
| `fact_order_items` | `pk_fact_order_items` | `order_id, order_item_id` | Composite primary key |
| `fact_order_payments` | `pk_fact_order_payments` | `order_id, payment_sequential` | Composite primary key |
| `fact_order_reviews` | `pk_fact_order_reviews` | `review_id, order_id` | Composite primary key |
| `dim_order_status` | `dim_order_status_pkey` | `order_status` | Primary key |
| `fact_orders` | `fact_orders_pkey` | `order_id` | Primary key |

**Clean schema**

| Table | Index | Column(s) | Purpose |
|---|---|---|---|
| `category_translation` | `category_translation_pkey` | `product_category_name` | Primary key |
| `customers` | `customers_pkey` | `customer_id` | Primary key |
| `order_items` | `pk_order_items` | `order_id, order_item_id` | Composite primary key |
| `order_payments` | `pk_order_payments` | `order_id, payment_sequential` | Composite primary key |
| `order_reviews` | `pk_order_reviews` | `review_id, order_id` | Composite primary key |
| `orders` | `orders_pkey` | `order_id` | Primary key |
| `products` | `products_pkey` | `product_id` | Primary key |
| `sellers` | `sellers_pkey` | `seller_id` | Primary key |

### Foreign Key Indexes

The following indexes were created explicitly on foreign key columns in the analytics schema to improve join and filtering performance. These indexes were defined separately from the foreign key constraints, as PostgreSQL does not automatically create indexes on referencing columns.

| Index | Column(s) | Purpose |
|---|---|---|
| `idx_fact_order_items_customer` | `customer_id` | Customer-based joins |
| `idx_fact_order_items_date` | `order_purchase_date_key` | Purchase-date filtering |
| `idx_fact_order_items_product` | `product_id` | Product-based joins |
| `idx_fact_order_items_seller` | `seller_id` | Seller-based joins |
| `idx_fact_order_payments_customer` | `customer_id` | Customer-based joins |
| `idx_fact_order_payments_date` | `order_purchase_date_key` | Purchase-date filtering |
| `idx_fact_order_reviews_customer` | `customer_id` | Customer-based joins |
| `idx_fact_order_reviews_purchase_date` | `order_purchase_date_key` | Purchase-date filtering |
| `idx_fact_order_reviews_creation_date` | `review_creation_date_key` | Review-date filtering |
| `dx_fact_orders_purchase_date_key` | `purchase_date_key` | Purchase-date filtering |

**Note:** Although the analytics schema contains 12 foreign key constraints, only 10 of the referencing columns have dedicated indexes. The order_status columns in fact_order_items and fact_orders do not have dedicated indexes.

### Additional Indexes

Additional non-unique indexes were created to improve customer lookups in the clean and analytics schemas.

| Index | Table | Column(s) | Purpose |
|---|---|---|---|
| `idx_customers_unique_id` | `clean.customers` | `customer_unique_id` | Lookup of real customers |
| `idx_fact_orders_customer_id`	| `analytics.fact_orders` | `customer_unique_id` | Customer-based filtering and lookups |

### Index Summary

| Category | Number of indexes |
|---|---:|
| Analytics primary key / unique indexes | 10 |
| Analytics foreign key indexes | 10 |
| Analytics additional indexes | 1 |
| Clean primary key / unique indexes | 8 |
| Clean additional indexes | 1 |
| **Total** | **30** |

All indexes were verified using PostgreSQL's `pg_indexes` catalog view.

## Date Filtering Performance

A query filtering order items by purchase date was tested using an index scan and a sequential scan.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT order_id, order_item_id, customer_id, product_id, price, freight_value
FROM analytics.fact_order_items
WHERE order_purchase_date_key BETWEEN 20180101 AND 20180131;
```

### Results

| Execution strategy | Execution time |
|---|---:|
| Bitmap Index Scan | 208.175 ms |
| Sequential Scan | 68.283 ms |

The index-assisted execution plan used idx_fact_order_items_date through a Bitmap Index Scan and returned 8,208 rows.

The sequential scan examined all 112,650 rows and returned the same 8,208 matching rows.

In this particular test, the sequential scan completed faster than the index-assisted execution. This demonstrates that using an index does not necessarily result in lower execution time. PostgreSQL's query planner considers factors such as data selectivity, I/O operations, and available cache when selecting an execution strategy.

The measurements are indicative and may vary depending on cache conditions and system state.

## Customer Aggregation Performance

A query calculating the number of distinct orders per customer was tested to evaluate aggregation performance on the fact_order_items table.

```sql
SELECT
    customer_id,
    COUNT(DISTINCT order_id) AS total_orders
FROM analytics.fact_order_items
GROUP BY customer_id
ORDER BY total_orders DESC
LIMIT 10;
```

The query used a sequential scan and an external merge sort.

| Metric | Result |
|---|---:|
| Rows scanned | 112,650 |
| Unique customer IDs | 98,666 |
| Execution time | 829.899 ms |
| Temporary disk usage | 8,400 kB |

The customer index was not selected by PostgreSQL because the query required processing almost the entire table.

An alternative query using `SELECT DISTINCT` followed by `COUNT(*)` was also tested. It completed in 985.673 ms and did not improve performance.

## Customer Lookup Optimization

### Initial query

A lookup using `customer_unique_id` was initially executed without an index on that column.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT customer_id
FROM clean.customers
WHERE customer_unique_id = '8d50f5eadf50201ccdcedfb9e2ac8455';
```

The execution plan used a sequential scan.

| Metric | Result |
|---|---:|
| Rows returned | 17 |
| Rows removed by filter | 99,424 |
| Execution time | 15.948 ms |

### Index creation

An index was created on `clean.customers(customer_unique_id)`.

```sql
CREATE INDEX idx_customers_unique_id
ON clean.customers (customer_unique_id);
```

### Optimized query

The same lookup was executed again.

| Metric | Before | After |
|---|---:|---:|
| Scan type | Sequential Scan | Index Scan |
| Rows returned | 17 | 17 |
| Execution time | 15.948 ms | 1.462 ms |

The execution time decreased by approximately 90.8%.

A subsequent execution confirmed that PostgreSQL continued to use idx_customers_unique_id, returning the same 17 rows in 7.595 ms. Execution times may vary depending on cache conditions and system state.

This test demonstrates how an index on a frequently filtered column can improve lookup efficiency by avoiding a full table scan.

## JOIN Optimization

A query joining `analytics.fact_order_items` with `clean.customers` was used to retrieve the number of orders belonging to a real customer.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT
    c.customer_unique_id,
    COUNT(DISTINCT f.order_id) AS total_orders
FROM analytics.fact_order_items f
JOIN clean.customers c
    ON f.customer_id = c.customer_id
WHERE c.customer_unique_id = '8d50f5eadf50201ccdcedfb9e2ac8455'
GROUP BY c.customer_unique_id;
```

### Results

| Metric | Before | After |
|---|---:|---:|
| Customer lookup | Sequential Scan | Index Scan |
| Fact table lookup | Index Scan | Index Scan |
| Execution time | 25.412 ms | 0.299 ms |

### Optimized Execution Plan

Optimized execution plan
A subsequent execution confirmed the use of the following indexes:
- `idx_customers_unique_id` to locate the customer's records.
- `idx_fact_order_items_customer` to retrieve the corresponding order items.

PostgreSQL selected the following operations:
- Nested Loop to join the customer records with the corresponding order items.
- GroupAggregate to calculate the distinct order count.

| **Metric** | **Subsequent execution** |
|---|---:|
| Execution time | 13.953 ms |
| Customer records retrieved | 17 |
| Execution plan | Index Scan + Nested Loop + GroupAggregate |

The subsequent execution confirmed that both indexes were used successfully. Execution times may vary depending on cache conditions, system state, and query planning overhead.

## Key Findings

The performance tests demonstrated that:

- Indexes significantly improve selective lookup queries.
- Indexes can improve JOIN performance when both sides of the lookup benefit from indexed access.
- Sequential scans can be more appropriate when a query needs to process most of a table.
- Sorting and aggregation can become major performance bottlenecks, particularly when intermediate data spills to disk.
- PostgreSQL's query planner selects execution strategies based on estimated query costs.

## Benchmark Considerations

The recorded execution times are indicative measurements from individual test executions.

They may be affected by:

- Database cache state.
- Shared buffer availability.
- Disk I/O.
- PostgreSQL query planner decisions.

The results should therefore not be interpreted as controlled benchmark measurements.

## Data Consistency Validation | Order Items vs Payments

A consistency check was performed to compare the total order value against the total payment value for each order.

The comparison used:

- **Order value:** Sum of product prices and freight values from `clean.order_items`.
- **Payment value:** Sum of payment values from `clean.order_payments`.
- **Tolerance:** 0.01 EUR.

### Results

| Metric | Result |
|---|---:|
| Orders compared | 98,665 |
| Orders with mismatched amounts | 303 |
| Orders with matching amounts | 98,362 |
| Mismatch rate | 0.31% |

### Investigation findings

Further investigation of the 303 mismatched orders revealed:

- 299 mismatches were associated with delivered orders.
- 2 mismatches were associated with shipped orders.
- 2 mismatches were associated with canceled orders.
- 275 mismatches involved credit card payments.
- Mismatches were observed across different payment installment counts.

The largest identified discrepancy was 182.81 EUR.

### Source-to-Clean Validation

The mismatched orders were also checked against the original staging tables.

| Validation | Result |
|---|---:|
| Mismatched orders checked | 303 |
| Item transformation differences | 0 |
| Payment transformation differences | 0 |

All 303 discrepancies were already present in the original source data. No discrepancies were introduced by the cleaning or transformation processes.

### Conclusion

The investigation confirmed that all 303 amount discrepancies were already present in the original source data and were not introduced by the ETL process.
Source-to-clean validation confirmed that no differences were introduced during item or payment transformations. The original source values were preserved without modification, and no records were excluded or adjusted to force agreement between order values and payment values.
These discrepancies are therefore documented as source-data consistency findings rather than ETL transformation errors. Further investigation would be required to determine their underlying business causes.