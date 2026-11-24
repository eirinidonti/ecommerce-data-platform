# Data Warehouse Model

The warehouse follows a dimensional modelling approach with separate fact tables for different business processes and grains.

## Design Principles

The model separates business processes according to their natural grain:

- `fact_orders`: one row per order
- `fact_order_items`: one row per item within an order
- `fact_order_payments`: one row per payment record
- `fact_order_reviews`: one row per review record

This separation prevents double-counting when analysing orders, items, payments and reviews.

## Dimensions

### dim_customers

**Grain:** One row per `customer_id`.

| Column | Key | Description |
|---|---|---|
| customer_id | PK | Source customer record identifier |
| customer_unique_id | | Identifier representing the real customer |
| customer_zip_code_prefix | | Customer ZIP code prefix |
| customer_city | | Customer city |
| customer_state | | Customer state |

### dim_products

**Grain:** One row per `product_id`.

| Column | Key | Description |
|---|---|---|
| product_id | PK | Source product identifier |
| product_category_name | | Original product category |
| product_category_name_english | | English product category |
| product_name_lenght | | Product name length |
| product_description_lenght | | Product description length |
| product_photos_qty | | Number of product photos |
| product_weight_g | | Product weight in grams |
| product_length_cm | | Product length |
| product_height_cm | | Product height |
| product_width_cm | | Product width |

### dim_sellers

**Grain:** One row per `seller_id`.

| Column | Key | Description |
|---|---|---|
| seller_id | PK | Source seller identifier |
| seller_zip_code_prefix | | Seller ZIP code prefix |
| seller_city | | Seller city |
| seller_state | | Seller state |

### dim_date

**Grain:** One row per calendar date.

| Column | Key | Description |
|---|---|---|
| date_key | PK | Date identifier |
| full_date | | Calendar date |
| year | | Year |
| quarter | | Quarter |
| month | | Month |
| month_name | | Month name |
| day | | Day of month |
| day_of_week | | Day of week |
| day_name | | Day name |
| week_of_year | |Week number of the year|
|is_weekend | |Indicates whether the date falls on a weekend|

### dim_order_status

**Grain:** One row per distinct order status.

| Column | Key | Description |
|---|---|---|
| order_status | PK | Order status identifier |

## Fact Tables

### fact_orders

**Grain:** One row per order.

| Column | Key | Description |
|---|---|---|
| order_id | PK | Source order identifier |
| customer_id |  | Source customer identifier |
| order_status | FK | References dim_order_status |
| order_purchase_timestamp | | Order purchase timestamp |
| order_delivered_customer_date | | Customer delivery timestamp |
| order_estimated_delivery_date | | Estimated delivery date |
| purchase_date_key | FK | References dim_date |
| delivery_days | | Delivery duration in days |
| is_late_delivery | | Indicates whether the order was delivered late |

This table supports order-level metrics such as order volume, cancellation rate and delivery performance.

### fact_order_items

**Grain:** One row per item within an order.

| Column | Key | Description |
|---|---|---|
| order_id | PK (composite) | Source order identifier |
| order_item_id | | PK (composite) | | Source item sequence within an order |
| product_id | FK | References dim_products |
| seller_id | FK | References dim_sellers |
| shipping_limit_date | | Shipping limit timestamp |
| price | | Item price |
| freight_value | | Freight value |
| customer_id | FK | References `dim_customers` |
| order_purchase_date_key | FK | References `dim_date` |
| order_status | FK | References `dim_order_status` |

This is the main fact table for item-level commercial analysis.

**Uniqueness constraint:** The combination of `order_id` and `order_item_id` forms the composite primary key, ensuring that each item within an order is represented only once.

### fact_order_payments

**Grain:** One row per payment record.

| Column | Key | Description |
|---|---|---|
| order_id | PK (composite) | Source order identifier |
| payment_sequential | PK (composite) | Payment sequence within an order |
| payment_type | | Payment method |
| payment_installments | | Number of installments |
| payment_value | | Payment amount |
| customer_id | FK | References dim_customers |
| order_purchase_date_key | FK | References dim_date |
| order_status | | Order status |

Payments are kept at their natural grain because an order may contain multiple payment records.

**Uniqueness constraint:** The combination of order_id and payment_sequential forms the composite primary key.

### fact_order_reviews

**Grain:** One row per review record.

| Column | Key | Description |
|---|---|---|
| review_id | PK (composite) | Source review identifier |
| order_id | PK (composite) | Source order identifier |
| review_score | | Review score |
| review_comment_title |  | Review comment tittle |
| review_comment_message |  | Review comment message |
| review_creation_date | | Review creation timestamp |
| review_answer_timestamp | | Review answer timestamp |
| customer_id | FK | References `dim_customers` |
| order_purchase_date_key | FK | References `dim_date` |
| order_status | | Order status |
| review_creation_date_key | FK | References `dim_date` |

Reviews are kept at their natural grain because an order may contain multiple review records.

**Uniqueness constraint:** The combination of review_id and order_id forms the composite primary key.

## Key Relationships

- `dim_customers` -> `fact_orders_items`: one-to-many
- `dim_customers` -> `fact_order_payments`: one-to-many
- `dim_customers` -> `fact_order_reviews`: one-to-many
- `dim_products` -> `fact_order_items`: one-to-many
- `dim_sellers` -> `fact_order_items`: one-to-many
- `dim_date` -> `fact_orders`: one-to-many
- `dim_date` -> `fact_order_items`: one-to-many
- `dim_date` -> `fact_order_payments`: one-to-many
- `dim_date` -> `fact_order_reviews`: one-to-many (purchase date and review creation date)
- `dim_order_status` -> `fact_orders`: one-to-many
- `dim_order_status` -> `fact_order_items`: one-to-many

The `customer_key` in `fact_order_items` is derived through the relationship between the source order items and the corresponding order, which identifies the customer.

The date dimension supports time-based analysis across different business processes. Separate date keys are used for different date roles where applicable, such as order purchase date and review creation or answer date.

Some fact table columns, such as customer_id in fact_orders and order_status in fact_order_payments and fact_order_reviews, are retained as attributes but do not have declared foreign key constraints in the current schema.

The payment and review tables retain their own grain. Measures from different fact tables should not be joined directly without considering their granularity, as this can multiply rows and lead to double-counting.