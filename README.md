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

Use of "Brazilian E-Commerce Public Dataset by Olist" raw data
