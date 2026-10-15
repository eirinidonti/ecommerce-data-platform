# Data Warehouse Model

The warehouse follows a dimensional modelling approach with separate fact tables for different business processes and grains.

## Design Principles

The model separates business processes according to their natural grain:

- `fact_orders`: one row per order
- `fact_order_items`: one row per item within an order
- `fact_payments`: one row per payment record
- `fact_reviews`: one row per review record

This separation prevents double-counting when analysing orders, items, payments and reviews.

## Dimensions

### dim_customer

**Grain:** One row per `customer_id` record.

| Column | Key | Description |
|---|---|---|
| customer_key | PK | Surrogate warehouse key |
| customer_id | Business key | Source customer record identifier |
| customer_unique_id | | Identifier representing the real customer |
| zip_code_prefix | | Customer ZIP code prefix |
| city | | Customer city |
| state | | Customer state |

### dim_product

**Grain:** One row per product.

| Column | Key | Description |
|---|---|---|
| product_key | PK | Surrogate warehouse key |
| product_id | Business key | Source product identifier |
| category_name | | Original product category |
| category_name_en | | English product category |
| name_length | | Product name length |
| description_length | | Product description length |
| photos_qty | | Number of product photos |
| weight_g | | Product weight in grams |
| length_cm | | Product length |
| height_cm | | Product height |
| width_cm | | Product width |

### dim_seller

**Grain:** One row per seller.

| Column | Key | Description |
|---|---|---|
| seller_key | PK | Surrogate warehouse key |
| seller_id | Business key | Source seller identifier |
| zip_code_prefix | | Seller ZIP code prefix |
| city | | Seller city |
| state | | Seller state |

### dim_date

**Grain:** One row per calendar date.

| Column | Key | Description |
|---|---|---|
| date_key | PK | Surrogate date key |
| full_date | | Calendar date |
| year | | Year |
| quarter | | Quarter |
| month | | Month |
| month_name | | Month name |
| week | | Week number |
| day | | Day of month |
| day_of_week | | Day of week |

## Fact Tables

### fact_orders

**Grain:** One row per order.

| Column | Key | Description |
|---|---|---|
| order_id | PK | Source order identifier |
| customer_key | FK | References `dim_customer` |
| order_date_key | FK | References `dim_date` |
| order_status | | Order status |
| order_purchase_timestamp | | Order purchase timestamp |
| order_approved_at | | Order approval timestamp |
| order_delivered_carrier_date | | Carrier delivery timestamp |
| order_delivered_customer_date | | Customer delivery timestamp |
| order_estimated_delivery_date | | Estimated delivery date |

This table supports order-level metrics such as order volume, cancellation rate and delivery performance.

### fact_order_items

**Grain:** One row per item within an order.

| Column | Key | Description |
|---|---|---|
| order_item_key | PK | Surrogate warehouse key |
| order_id | | Source order identifier |
| customer_key | FK | References `dim_customer` |
| product_key | FK | References `dim_product` |
| seller_key | FK | References `dim_seller` |
| order_date_key | FK | References `dim_date` |
| order_item_id | | Source item sequence within an order |
| shipping_limit_date | | Shipping limit timestamp |
| price | | Item price |
| freight_value | | Freight value |

This is the main fact table for item-level commercial analysis.
**Uniqueness constraint:** The combination of `order_id` and `order_item_id` must be unique, ensuring that each item within an order is represented only once. Neither column is individually unique.

### fact_payments

**Grain:** One row per payment record.

| Column | Key | Description |
|---|---|---|
| payment_key | PK | Surrogate warehouse key |
| order_id | | Source order identifier |
| payment_sequential | | Payment sequence within an order |
| payment_type | | Payment method |
| payment_installments | | Number of installments |
| payment_value | | Payment amount |

Payments are kept at their natural grain because an order may contain multiple payment records.

### fact_reviews

**Grain:** One row per review record.

| Column | Key | Description |
|---|---|---|
| review_key | PK | Surrogate warehouse key |
| review_id | Business key | Source review identifier |
| order_id | | Source order identifier |
| review_score | | Review score |
| review_creation_date_key | FK | References `dim_date` |
| review_answer_date_key | FK | References `dim_date` |

Reviews are kept at their natural grain because an order may contain multiple review records.

## Key Relationships

- `dim_customer` -> `fact_orders`: one-to-many
- `dim_customer` -> `fact_order_items`: one-to-many
- `dim_product` -> `fact_order_items`: one-to-many
- `dim_seller` -> `fact_order_items`: one-to-many
- `dim_date` -> `fact_orders`: one-to-many
- `dim_date` -> `fact_order_items`: one-to-many
- `dim_date` -> `fact_reviews`: one-to-many

The `customer_key` in `fact_order_items` is derived through the relationship between the source order items and the corresponding order, which identifies the customer.

The date dimension supports time-based analysis across different business processes. Separate date keys are used for different date roles where applicable, such as order purchase date and review creation or answer date.

The payment and review tables retain their own grain. Measures from different fact tables should not be joined directly without considering their granularity, as this can multiply rows and lead to double-counting.