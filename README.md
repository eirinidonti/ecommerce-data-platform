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

Use of "Brazilian E-Commerce Public Dataset by Olist" raw data
