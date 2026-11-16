
# Power BI Dashboard

## 1. Overview

The Power BI dashboard provides an interactive business intelligence layer on top of the e-commerce data warehouse.

It transforms the processed data stored in PostgreSQL into business insights through key performance indicators (KPIs), interactive visualizations and filters.

The dashboard focuses on three main analytical areas:

- **Executive Overview:** Overall business performance, revenue, orders and customer metrics.
- **Product & Seller Performance:** Product category performance, seller revenue and sales metrics.
- **Customer & Order Insights:** Customer distribution, customer reviews and order delivery performance.

The dashboard was developed using Microsoft Power BI and connected to the PostgreSQL data warehouse.


## 2. Dashboard Structure

The dashboard consists of three analytical pages.

### 2.1 Executive Overview

Provides a high-level overview of the overall business performance.

**Key Performance Indicators:**
- Total Revenue
- Total Orders
- Average Order Value
- Delivery Rate
- Total Customers
- Average Review Score
- Cancellation Rate

**Visualizations:**
- Monthly Revenue Trend
- Orders by Status
- Monthly Orders Trend
- Top 10 Product Categories by Revenue
- Revenue by Payment Type

**Filters:**
- Year
- Order Status

### 2.2 Product & Seller Performance

Focuses on product category performance, seller activity and sales distribution.

**Key Performance Indicators:**
- Products Sold
- Active Sellers
- Average Selling Price
- Average Revenue per Seller

**Visualizations:**
- Top 10 Product Categories by Revenue
- Top 10 Sellers by Revenue
- Top 10 Product Categories by Items Sold
- Average Selling Price by Product Category

**Filters:**
- Year
- Order Status

### 2.3 Customer & Order Insights

Provides insights into customer distribution, review scores and order delivery performance.

**Key Performance Indicators:**
- Total Customers
- Average Review Score
- Average Delivery Time
- Late Delivery Rate

**Visualizations:**
- Average Delivery Time by Month
- Late Deliveries by Month
- Average Review Score by Month
- Orders by Review Score
- Customer Distribution by State

**Filters:**
- Year


## 3. Data Sources & Data Model

The Power BI dashboard uses data from the PostgreSQL e-commerce data warehouse.

**Database:** `ecommerce_dw`

**Data source:** PostgreSQL

The dashboard uses analytical tables from the `analytics` schema, including:

- `fact_order_items`
- `fact_orders`
- `fact_order_payments`
- `fact_order_reviews`
- `dim_customers`
- `dim_products`
- `dim_sellers`
- `dim_date`
- `dim_order_status`

The analytical model combines transactional facts and descriptive dimensions to support business analysis across different areas.

Additional order-level data is used to analyse delivery performance, while customer, product, seller and date dimensions support filtering and grouping across the dashboard.


## 4. KPIs & DAX Measures

The dashboard uses DAX (Data Analysis Expressions) measures to calculate key business performance indicators.

The measures are designed to support interactive analysis and respond to the selected report filters.

### 4.1 Executive Overview

| KPI | Calculation |
|---|---|
| Total Revenue | Sum of item prices and freight values |
| Total Orders | Distinct count of order IDs |
| Average Order Value | Total Revenue / Total Orders |
| Delivery Rate | Delivered Orders / Total Orders (All Statuses) |
| Total Customers | Distinct count of unique customers |
| Average Review Score | Average of review scores |
| Cancellation Rate | Cancelled Orders / Total Orders (All Statuses) |


**DAX Measures**

**Total Revenue**
```dax
Total Revenue =
SUM('analytics fact_order_items'[price])
+ SUM('analytics fact_order_items'[freight_value])
```

**Total Orders**
```dax
Total Orders =
DISTINCTCOUNT('analytics fact_order_items'[order_id])
```

**Average Order Value**
```dax
Average Order Value =
DIVIDE([Total Revenue], [Total Orders])
```


**Delivery Rate**

```dax
Delivered Orders =
CALCULATE(
    [Total Orders],
    REMOVEFILTERS('analytics fact_order_items'[order_status]),
    'analytics fact_order_items'[order_status] = "delivered"
)
```

```dax
Total Orders (All Statuses) =
CALCULATE(
    [Total Orders],
    REMOVEFILTERS('analytics fact_order_items'[order_status])
)
```

```dax
Delivery Rate =
DIVIDE(
    [Delivered Orders],
    [Total Orders (All Statuses)]
)
```

**Cancellation Rate**

```dax
Cancelled Orders =
CALCULATE(
    [Total Orders],
    REMOVEFILTERS('analytics fact_order_items'[order_status]),
    'analytics fact_order_items'[order_status] = "canceled"
)
```

```dax
Cancellation Rate =
DIVIDE(
    [Cancelled Orders],
    [Total Orders (All Statuses)]
)
```


**Total Customers**

```dax
Total Customers =
CALCULATE(
    DISTINCTCOUNT('analytics dim_customers'[customer_unique_id]),
    TREATAS(
        VALUES('analytics fact_orders'[customer_id]),
        'analytics dim_customers'[customer_id]
    )
)
```

**Average Review Score**

```dax
Average Review Score =
AVERAGE('analytics fact_order_reviews'[review_score])
```


### 4.2 Product & Seller Performance

| KPI | Calculation |
|---|---|
| Products Sold | Distinct count of product IDs |
| Active Sellers | Distinct count of seller IDs |
| Average Selling Price | Average of item prices |
| Average Revenue per Seller | Total Revenue / Active Sellers |

**DAX Measures**

**Products Sold**
```dax
Products Sold =
DISTINCTCOUNT('analytics fact_order_items'[product_id])
```

**Active Sellers**
```dax
Active Sellers =
DISTINCTCOUNT('analytics fact_order_items'[seller_id])
```

**Average Selling Price**
```dax
Average Selling Price =
AVERAGE('analytics fact_order_items'[price])
```

**Average Revenue per Seller**
```dax
Average Revenue per Seller =
DIVIDE([Total Revenue], [Active Sellers])
```



### 4.3 Customer & Order Insights

| KPI | Calculation |
|---|---|
| Total Customers | Distinct count of unique customers |
| Average Review Score | Average of review scores |
| Average Delivery Time | Average of delivery days |
| Late Delivery Rate | Late Deliveries / Delivered Orders (Delivery) |

**DAX Measures**

**Average Delivery Time**
```dax
Average Delivery Time =
AVERAGE('analytics fact_orders'[delivery_days])
```

**Late Deliveries**
```dax
Late Deliveries =
CALCULATE(
    DISTINCTCOUNT('analytics fact_orders'[order_id]),
    'analytics fact_orders'[is_late_delivery] = TRUE()
)
```

**Delivered Orders (Delivery)**
```dax
Delivered Orders (Delivery) =
CALCULATE(
    DISTINCTCOUNT('analytics fact_orders'[order_id]),
    NOT ISBLANK('analytics fact_orders'[delivery_days])
)
```

**Late Delivery Rate**
```dax
Late Delivery Rate =
DIVIDE([Late Deliveries], [Delivered Orders (Delivery)])
```


## 5. Filters & Interactions

The dashboard includes interactive slicers that allow users to explore business performance across different time periods and order statuses.

**Year Filter**

- Available across all three dashboard pages.
- Filters the data based on the selected order year.
- Updates the relevant KPIs and visualizations dynamically.

**Order Status Filter**

- Available on the Executive Overview and Product & Seller Performance pages.
- Allows users to analyse specific order statuses.
- Affects revenue, order volume and product and seller performance metrics.
- Delivery Rate and Cancellation Rate remain independent of the selected order status, as they are calculated against all order statuses.

The Customer & Order Insights page uses the Year filter without an Order Status slicer.


## 6. Data Validation

The Power BI dashboard was validated against SQL queries executed directly on the PostgreSQL data warehouse.

The validation process covered the main KPIs and visualizations across all three dashboard pages.

**Executive Overview**
- Total Revenue
- Total Orders
- Average Order Value
- Delivery Rate
- Total Customers
- Average Review Score
- Cancellation Rate

**Product & Seller Performance**
- Products Sold
- Active Sellers
- Average Selling Price
- Average Revenue per Seller
- Product category and seller rankings

**Customer & Order Insights**
- Total Customers
- Average Review Score
- Average Delivery Time
- Late Delivery Rate
- Monthly delivery and review metrics

The dashboard was also tested using the Year and Order Status slicers to verify that KPIs and visualizations respond correctly to filter selections.

Special attention was given to filter interactions and calculations across fact tables with different levels of granularity.

## Dashboard Screenshots

### 1. Executive Overview
![Executive Overview](power_bi_images/executive_overview_power_bi_report.png)

### 2. Product & Seller Performance
![Product & Seller Performance](power_bi_images/product_seller_performance_power_bi_report.png)

### 3. Customer & Order Insights
![Customer & Order Insights](power_bi_images/customer_order_insights_power_bi_report.png)