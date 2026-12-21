
-- Fact Table: fact_order_items
-- Order item-level transactional data.

CREATE TABLE IF NOT EXISTS analytics.fact_order_items
(
    order_id VARCHAR(50) NOT NULL,
    order_item_id INTEGER NOT NULL,
    product_id VARCHAR(50) NOT NULL,
    seller_id VARCHAR(50) NOT NULL,
    shipping_limit_date TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    price NUMERIC(10,2) NOT NULL,
    freight_value NUMERIC(10,2) NOT NULL,
    customer_id VARCHAR(50),
    order_purchase_date_key INTEGER,
    order_status VARCHAR(30),

    CONSTRAINT pk_fact_order_items
        PRIMARY KEY (order_id, order_item_id),

    CONSTRAINT fk_fact_order_items_customer
        FOREIGN KEY (customer_id)
        REFERENCES analytics.dim_customers (customer_id),

    CONSTRAINT fk_fact_order_items_date
        FOREIGN KEY (order_purchase_date_key)
        REFERENCES analytics.dim_date (date_key),

    CONSTRAINT fk_fact_order_items_product
        FOREIGN KEY (product_id)
        REFERENCES analytics.dim_products (product_id),

    CONSTRAINT fk_fact_order_items_seller
        FOREIGN KEY (seller_id)
        REFERENCES analytics.dim_sellers (seller_id),

    CONSTRAINT fk_fact_order_items_status
        FOREIGN KEY (order_status)
        REFERENCES analytics.dim_order_status (order_status),

    CONSTRAINT chk_fact_order_items_price
        CHECK (price >= 0),

    CONSTRAINT chk_fact_order_items_freight
        CHECK (freight_value >= 0)
);

-- Indexes

CREATE INDEX IF NOT EXISTS idx_fact_order_items_customer
    ON analytics.fact_order_items (customer_id);

CREATE INDEX IF NOT EXISTS idx_fact_order_items_date
    ON analytics.fact_order_items (order_purchase_date_key);

CREATE INDEX IF NOT EXISTS idx_fact_order_items_product
    ON analytics.fact_order_items (product_id);

CREATE INDEX IF NOT EXISTS idx_fact_order_items_seller
    ON analytics.fact_order_items (seller_id);

-- Fact Table: fact_order_payments
-- Payment-level transactional data.

CREATE TABLE IF NOT EXISTS analytics.fact_order_payments
(
    order_id VARCHAR(50) NOT NULL,
    payment_sequential INTEGER NOT NULL,
    payment_type VARCHAR(30) NOT NULL,
    payment_installments INTEGER NOT NULL,
    payment_value NUMERIC(10,2) NOT NULL,
    customer_id VARCHAR(50),
    order_purchase_date_key INTEGER,
    order_status VARCHAR(30),

    CONSTRAINT pk_fact_order_payments
        PRIMARY KEY (order_id, payment_sequential),

    CONSTRAINT fk_fact_order_payments_customer
        FOREIGN KEY (customer_id)
        REFERENCES analytics.dim_customers (customer_id),

    CONSTRAINT fk_fact_order_payments_date
        FOREIGN KEY (order_purchase_date_key)
        REFERENCES analytics.dim_date (date_key),

    CONSTRAINT chk_fact_order_payments_value
        CHECK (payment_value >= 0)
);

-- Indexes

CREATE INDEX IF NOT EXISTS idx_fact_order_payments_customer
    ON analytics.fact_order_payments (customer_id);

CREATE INDEX IF NOT EXISTS idx_fact_order_payments_date
    ON analytics.fact_order_payments (order_purchase_date_key);

-- Fact Table: fact_order_reviews
-- Customer reviews and review-related timestamps.

CREATE TABLE IF NOT EXISTS analytics.fact_order_reviews
(
    review_id VARCHAR(50) NOT NULL,
    order_id VARCHAR(50) NOT NULL,
    review_score INTEGER NOT NULL,
    review_comment_title TEXT,
    review_comment_message TEXT,
    review_creation_date TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    review_answer_timestamp TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    customer_id VARCHAR(50),
    order_purchase_date_key INTEGER,
    order_status VARCHAR(30),
    review_creation_date_key INTEGER,

    CONSTRAINT pk_fact_order_reviews
        PRIMARY KEY (review_id, order_id),

    CONSTRAINT fk_fact_order_reviews_creation_date
        FOREIGN KEY (review_creation_date_key)
        REFERENCES analytics.dim_date (date_key),

    CONSTRAINT fk_fact_order_reviews_customer
        FOREIGN KEY (customer_id)
        REFERENCES analytics.dim_customers (customer_id),

    CONSTRAINT fk_fact_order_reviews_date
        FOREIGN KEY (order_purchase_date_key)
        REFERENCES analytics.dim_date (date_key),

    CONSTRAINT chk_fact_order_reviews_score
        CHECK (review_score >= 1 AND review_score <= 5)
);

-- Indexes

CREATE INDEX IF NOT EXISTS idx_fact_order_reviews_creation_date
    ON analytics.fact_order_reviews (review_creation_date_key);

CREATE INDEX IF NOT EXISTS idx_fact_order_reviews_customer
    ON analytics.fact_order_reviews (customer_id);

CREATE INDEX IF NOT EXISTS idx_fact_order_reviews_purchase_date
    ON analytics.fact_order_reviews (order_purchase_date_key);

-- Fact Table: fact_orders
-- Order-level information and delivery performance.

CREATE TABLE IF NOT EXISTS analytics.fact_orders
(
    order_id VARCHAR(50) NOT NULL,
    customer_id VARCHAR(50),
    order_status VARCHAR(30),
    order_purchase_timestamp TIMESTAMP WITHOUT TIME ZONE,
    order_delivered_customer_date TIMESTAMP WITHOUT TIME ZONE,
    order_estimated_delivery_date TIMESTAMP WITHOUT TIME ZONE,
    purchase_date_key INTEGER,
    delivery_days INTEGER,
    is_late_delivery BOOLEAN,

    CONSTRAINT fact_orders_pkey
        PRIMARY KEY (order_id),

    CONSTRAINT fk_fact_orders_dim_date
        FOREIGN KEY (purchase_date_key)
        REFERENCES analytics.dim_date (date_key),

    CONSTRAINT fk_fact_orders_status
        FOREIGN KEY (order_status)
        REFERENCES analytics.dim_order_status (order_status)
);

-- Indexes

CREATE INDEX IF NOT EXISTS idx_fact_orders_customer_id
    ON analytics.fact_orders (customer_id);

CREATE INDEX IF NOT EXISTS idx_fact_orders_purchase_date_key
    ON analytics.fact_orders (purchase_date_key);

