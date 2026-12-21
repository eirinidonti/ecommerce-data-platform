-- Dimension: dim_customers
-- Customer information for the Olist analytics warehouse.

CREATE TABLE IF NOT EXISTS analytics.dim_customers
(
    customer_id VARCHAR(50) NOT NULL,
    customer_unique_id VARCHAR(50) NOT NULL,
    customer_zip_code_prefix VARCHAR(10) NOT NULL,
    customer_city VARCHAR(100) NOT NULL,
    customer_state CHAR(2) NOT NULL,
    CONSTRAINT dim_customers_pkey PRIMARY KEY (customer_id)
);

-- Dimension: dim_date
-- Calendar dimension for time-based analysis.

CREATE TABLE IF NOT EXISTS analytics.dim_date
(
    date_key INTEGER NOT NULL,
    full_date DATE NOT NULL,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name VARCHAR(20) NOT NULL,
    day INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    day_name VARCHAR(20) NOT NULL,
    week_of_year INTEGER NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    CONSTRAINT dim_date_pkey PRIMARY KEY (date_key),
    CONSTRAINT dim_date_full_date_key UNIQUE (full_date)
);

-- Dimension: dim_order_status
-- Order status lookup dimension.

CREATE TABLE IF NOT EXISTS analytics.dim_order_status
(
    order_status VARCHAR(30) NOT NULL,
    CONSTRAINT dim_order_status_pkey PRIMARY KEY (order_status)
);

-- Dimension: dim_products
-- Product attributes and category information.

CREATE TABLE IF NOT EXISTS analytics.dim_products
(
    product_id VARCHAR(50) NOT NULL,
    product_category_name VARCHAR(100),
    product_category_name_english VARCHAR(100),
    product_name_lenght INTEGER,
    product_description_lenght INTEGER,
    product_photos_qty INTEGER,
    product_weight_g NUMERIC,
    product_length_cm NUMERIC,
    product_height_cm NUMERIC,
    product_width_cm NUMERIC,
    CONSTRAINT dim_products_pkey PRIMARY KEY (product_id)
);

-- Dimension: dim_sellers
-- Seller information for the Olist analytics warehouse.

CREATE TABLE IF NOT EXISTS analytics.dim_sellers
(
    seller_id VARCHAR(50) NOT NULL,
    seller_zip_code_prefix VARCHAR(10) NOT NULL,
    seller_city VARCHAR(100) NOT NULL,
    seller_state CHAR(2) NOT NULL,
    CONSTRAINT dim_sellers_pkey PRIMARY KEY (seller_id)
);

