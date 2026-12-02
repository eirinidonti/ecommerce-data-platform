# E-commerce Data Engineering Platform

This project uses the [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), a public dataset containing approximately 100,000 e-commerce orders from Brazil.

## About

An end-to-end E-commerce Data Engineering Platform built using the Olist Brazilian E-Commerce Public Dataset. The project implements automated data ingestion, data quality validation, data cleaning and transformation, PostgreSQL dimensional modelling, SQL analytics and interactive Power BI reporting.

## Tech Stack

| **Category** | **Technologies** |
|---|---|
| **Programming & Data Processing** | Python, SQL, pandas |
| **Database & Data Warehousing** | PostgreSQL, SQLAlchemy |
| **Business Intelligence** | Power BI, DAX, Power Query |
| **Development & Version Control** | Git, GitHub, uv, VS Code |

## Architecture

The project follows an end-to-end data engineering workflow, transforming raw e-commerce data into structured, analytics-ready datasets.

| **Layer** | **Description** |
|---|---|
| **Source Data** | Olist Brazilian E-Commerce Public Dataset |
| **Staging** | Raw data ingestion and storage into PostgreSQL |
| **Clean** | Data type standardization, cleaning, integrity constraints and data quality validation |
| **Analytics** | Dimensional data warehouse using a Fact Constellation Schema |
| **Visualization** | Interactive Power BI dashboards connected to the analytics layer |

## Data Cleaning & Transformation

### Clean Layer Tables

#### Customers (`clean.customers`)
- Created a typed `clean.customers` table with a primary key.
- Preserved all 99,441 customer records.
- Validated customer ID completeness and uniqueness.
- Preserved ZIP code prefixes as VARCHAR to retain leading zeros.
- Validated state code format (2 characters).
- Verified source-to-clean value consistency.

#### Products (`clean.products`)
- Created a typed `clean.products` table.
- Converted numeric attributes from TEXT to INTEGER and NUMERIC.
- Trimmed whitespace and converted empty strings to NULL.
- Preserved all 32,951 product records.
- Validated product_id completeness and uniqueness.
- Verified source-to-clean value consistency.
- Checked numeric attributes for negative values.
- Preserved missing values from the source dataset as NULL.

#### Sellers (`clean.sellers`)
- Created a typed `clean.sellers` table.
- Preserved all 3,095 seller records.
- Validated seller_id completeness and uniqueness.
- Validated ZIP code format (5 digits).
- Validated state code format (2 characters).
- Verified source-to-clean value consistency.

#### Category Translation (`clean.category_translation`)
- Created a typed `clean.category_translation` table.
- Preserved all 71 category translations.
- Validated completeness and uniqueness of both category name columns.
- Verified source-to-clean value consistency.
- Identified two product categories without English translations.
- Preserved untranslated categories in the products dataset.

#### Geolocation (`clean.geolocation`)
- Created a typed `clean.geolocation` table.
- Removed exact duplicate records while preserving distinct geographic locations.
- Preserved all 738,332 unique geolocation records.
- Used unrestricted NUMERIC precision to avoid losing coordinate precision.
- Validated latitude and longitude geographic ranges.
- Validated ZIP code and state code formats.
- Verified source-to-clean consistency.

#### Orders (`clean.orders`)
- Created a typed `clean.orders` table with primary and foreign key constraints.
- Converted order timestamps from text to TIMESTAMP.
- Preserved missing timestamps as NULL values.
- Validated order ID uniqueness and customer referential integrity.
- Identified 166 cases where carrier delivery precedes purchase and 23 cases where customer delivery precedes carrier delivery.
- Preserved original timestamps without applying arbitrary corrections.
- Verified source-to-clean consistency.

#### Order Items (`clean.order_items`)
- Created a typed `clean.order_items` table with a composite primary key.
- Converted item identifiers to INTEGER and monetary values to NUMERIC(10, 2).
- Converted shipping limit dates to TIMESTAMP.
- Enforced foreign key relationships with orders, products and sellers.
- Validated data completeness, uniqueness, and non-negative monetary values.
- Preserved 383 records with zero freight costs.
- Verified source-to-clean consistency.

#### Order Payments (`clean.order_payments`)

- Created a typed `clean.order_payments` table with a composite primary key.
- Converted payment identifiers and installment counts to INTEGER.
- Converted payment values to NUMERIC(10, 2).
- Enforced foreign key relationship with orders.
- Validated payment data completeness and uniqueness.
- Enforced non-negative payment values.
- Preserved 9 records with zero payment values and 2 records with zero installments.
- Verified source-to-clean consistency.

#### Order Reviews (`clean.order_reviews`)

- Created a typed `clean.order_reviews` table with a composite primary key.
- Converted review scores to INTEGER and review timestamps to TIMESTAMP.
- Converted empty and whitespace-only comment fields to NULL.
- Enforced foreign key relationship with orders.
- Validated review score range (1-5).
- Validated review and order identifier uniqueness.
- Verified chronological consistency between review creation and answer timestamps.
- Verified source-to-clean value consistency.
- Preserved all 99,224 review records.

## Data Warehouse & Analytics Layer

Built a PostgreSQL dimensional data warehouse on top of the clean layer, using a Fact Constellation Schema with multiple fact tables sharing common dimensions. The analytics layer provides a structured foundation for SQL-based analysis and Power BI reporting.

### Dimension Tables

#### Customers (`analytics.dim_customers`)
- Created a customer dimension containing all 99,441 customer records.
- Defined `customer_id` as the primary key.
- Validated record counts and consistency against the clean layer.

#### Products (`analytics.dim_products`)
- Created a product dimension containing all 32,951 product records.
- Enriched product categories using the category translation table.
- Preserved product categories without available English translations.
- Validated record counts and consistency against the clean layer.

#### Sellers (`analytics.dim_sellers`)
- Created a seller dimension containing all 3,095 seller records.
- Defined `seller_id` as the primary key.
- Validated record counts and consistency against the clean layer.

#### Date (`analytics.dim_date`)
- Created a date dimension covering the period from 2016-09-04 to 2018-10-17.
- Generated a unique integer date key in YYYYMMDD format.
- Included calendar attributes for time-based analysis.
- Validated date range and key uniqueness.

#### Order Status (`analytics.dim_order_status`)
- Created an order status dimension containing all 8 distinct order statuses.
- Defined `order_status` as the primary key.
- Validated status completeness and consistency against the clean layer.
- Verified status coverage across all four fact tables.

### Fact Tables

#### Orders (`analytics.fact_orders`)
- Created a fact table with one row per order.
- Preserved all 99,441 order records.
- Included customer, order status, purchase and delivery timestamps.
- Added a purchase date key for time-based analysis.
- Calculated delivery duration in days and a late delivery flag.
- Linked the fact table to customer, date and order status dimensions.
- Validated record counts, referential integrity and calculated fields.

#### Order Items (`analytics.fact_order_items`)
- Created a fact table with one row per order item.
- Preserved all 112,650 order item records.
- Included product, seller, customer, order date and order status attributes.
- Linked the fact table to the relevant dimension tables.
- Validated record counts and referential integrity.

#### Order Payments (`analytics.fact_order_payments`)
- Created a fact table with one row per payment sequence within an order.
- Preserved all 103,886 payment records.
- Included customer, order date and order status attributes.
- Linked the fact table to the relevant dimension tables.
- Validated record counts and referential integrity.

#### Order Reviews (`analytics.fact_order_reviews`)
- Created a fact table with one row per review and order combination.
- Preserved all 99,224 review records.
- Included customer, order date, review creation date and order status attributes.
- Implemented separate date keys for order purchase and review creation dates.
- Linked the fact table to the relevant dimension tables.
- Validated record counts and referential integrity.

## Power BI Dashboard

An interactive Power BI dashboard connected to the PostgreSQL analytics warehouse, built on top of the processed Olist dataset. It provides insights into revenue, sales performance, product and seller performance, customer behavior and order delivery through three interactive report pages.
- [Power BI Report (.pbix)](docs/Olist_Ecommerce_Analytics_Dashboard.pbix)
- [Dashboard Documentation](docs/power_bi_dashboard.md)

### Executive Overview

![Executive Overview](docs/power_bi_images/executive_overview_power_bi_report.png)

### Product & Seller Performance

![Product & Seller Performance](docs/power_bi_images/product_seller_performance_power_bi_report.png)

### Customer & Order Insights

![Customer & Order Insights](docs/power_bi_images/customer_order_insights_power_bi_report.png)


