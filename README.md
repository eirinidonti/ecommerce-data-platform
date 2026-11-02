# ecommerce-data-platform

This project uses the [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), a public dataset containing approximately 100,000 e-commerce orders from Brazil.

End-to-End E-commerce Data &amp; AI Platform — Built a production-style data platform implementing automated ingestion, data quality validation, PostgreSQL dimensional modelling, SQL analytics, BI reporting and machine-learning-based business prediction, with API serving, containerization and CI/CD.

Data Quaty and transformation:
Typed clean table created for customers.
Required-field completeness validated.
customer_id uniqueness validated.
customer_state length validated.
Source-to-clean value consistency validated.
Original staging data preserved.

#### Customers
- Created a typed `clean.customers` table with a primary key.
- Preserved all 99,441 customer records.
- Validated customer ID completeness and uniqueness.
- Preserved ZIP code prefixes as VARCHAR to retain leading zeros.
- Validated state code format (2 characters).
- Verified source-to-clean value consistency.
- Preserved all original customer records.

#### Products
- Created a typed `clean.products` table.
- Converted numeric attributes from TEXT to INTEGER and NUMERIC.
- Trimmed whitespace and converted empty strings to NULL.
- Preserved all 32,951 product records.
- Validated product_id completeness and uniqueness.
- Verified source-to-clean value consistency.
- Checked numeric attributes for negative values.
- Preserved missing values from the source dataset as NULL.

#### Sellers
- Created a typed `clean.sellers` table.
- Preserved all 3,095 seller records.
- Validated seller_id completeness and uniqueness.
- Validated ZIP code format (5 digits).
- Validated state code format (2 characters).
- Verified source-to-clean value consistency.
- Preserved the original staging data.

#### Category Translation
- Created a typed `clean.category_translation` table.
- Preserved all 71 category translations.
- Validated completeness and uniqueness of both category name columns.
- Verified source-to-clean value consistency.
- Identified two product categories without English translations.
- Preserved untranslated categories in the products dataset.

#### Geolocation
- Created a typed `clean.geolocation` table.
- Removed exact duplicate records while preserving distinct geographic locations.
- Preserved all 738,332 unique geolocation records.
- Used unrestricted NUMERIC precision to avoid losing coordinate precision.
- Validated latitude and longitude geographic ranges.
- Validated ZIP code and state code formats.
- Verified source-to-clean consistency.

#### Orders
- Created a typed `clean.orders` table with primary and foreign key constraints.
- Converted order timestamps from text to TIMESTAMP.
- Preserved missing timestamps as NULL values.
- Validated order ID uniqueness and customer referential integrity.
- Identified 166 cases where carrier delivery precedes purchase and 23 cases where customer delivery precedes carrier delivery.
- Preserved original timestamps without applying arbitrary corrections.
- Verified source-to-clean consistency.

#### Order Items
- Created a typed `clean.order_items` table with a composite primary key.
- Converted item identifiers to INTEGER and monetary values to NUMERIC(10, 2).
- Converted shipping limit dates to TIMESTAMP.
- Enforced foreign key relationships with orders, products, and sellers.
- Validated data completeness, uniqueness, and non-negative monetary values.
- Preserved 383 records with zero freight costs.
- Verified source-to-clean consistency.

##### Order Payments

- Created a typed `clean.order_payments` table with a composite primary key.
- Converted payment identifiers and installment counts to INTEGER.
- Converted payment values to NUMERIC(10, 2).
- Enforced foreign key relationship with orders.
- Validated payment data completeness and uniqueness.
- Enforced non-negative payment values.
- Preserved 9 records with zero payment values and 2 records with zero installments.
- Verified source-to-clean consistency.

##### Order Reviews

- Created a typed `clean.order_reviews` table with a composite primary key.
- Converted review scores to INTEGER and review timestamps to TIMESTAMP.
- Converted empty comment fields to NULL while preserving missing values.
- Enforced foreign key relationship with orders.
- Validated review score range (1?5).
- Validated review and order identifier uniqueness.
- Verified chronological consistency between review creation and answer timestamps.
- Verified source-to-clean value consistency.
- Preserved all 99,224 review records.

Use of "Brazilian E-Commerce Public Dataset by Olist" raw data
