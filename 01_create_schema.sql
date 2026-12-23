-- =====================================================================
-- Olist E-Commerce Management System
-- Phase 2/3: Create database and tables (MySQL 8.x)
-- =====================================================================

DROP DATABASE IF EXISTS olist_db;
CREATE DATABASE olist_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE olist_db;

-- ---------------------------------------------------------------------
-- 1. CATEGORY (73 rows expected: 71 from the translation file + 2 added manually)
-- ---------------------------------------------------------------------
CREATE TABLE category (
    product_category_name          VARCHAR(50) NOT NULL,
    product_category_name_english  VARCHAR(50) NOT NULL,
    PRIMARY KEY (product_category_name)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 2. CUSTOMER (one row per real person: customer_unique_id)
-- ---------------------------------------------------------------------
CREATE TABLE customer (
    customer_unique_id  CHAR(32) NOT NULL,
    PRIMARY KEY (customer_unique_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 3. SELLER
-- ---------------------------------------------------------------------
CREATE TABLE seller (
    seller_id               CHAR(32)    NOT NULL,
    seller_zip_code_prefix  INT         NOT NULL,
    seller_city             VARCHAR(50) NOT NULL,
    seller_state            CHAR(2)     NOT NULL,
    PRIMARY KEY (seller_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 4. PRODUCT (category and measurements are optional: missing in source data)
-- ---------------------------------------------------------------------
CREATE TABLE product (
    product_id                  CHAR(32)    NOT NULL,
    product_category_name       VARCHAR(50) NULL,
    product_name_length         INT         NULL,
    product_description_length  INT         NULL,
    product_photos_qty          INT         NULL,
    product_weight_g            INT         NULL,
    product_length_cm           INT         NULL,
    product_height_cm           INT         NULL,
    product_width_cm            INT         NULL,
    PRIMARY KEY (product_id),
    CONSTRAINT fk_product_category
        FOREIGN KEY (product_category_name)
        REFERENCES category (product_category_name)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 5. ORDERS (delivery dates are NULL for orders not yet delivered)
-- ---------------------------------------------------------------------
CREATE TABLE orders (
    order_id                        CHAR(32)    NOT NULL,
    customer_unique_id              CHAR(32)    NOT NULL,
    order_status                    VARCHAR(20) NOT NULL,
    order_purchase_timestamp        DATETIME    NOT NULL,
    order_approved_at               DATETIME    NULL,
    order_delivered_carrier_date    DATETIME    NULL,
    order_delivered_customer_date   DATETIME    NULL,
    order_estimated_delivery_date   DATETIME    NOT NULL,
    delivery_zip_code_prefix        INT         NOT NULL,
    delivery_city                   VARCHAR(50) NOT NULL,
    delivery_state                  CHAR(2)     NOT NULL,
    PRIMARY KEY (order_id),
    CONSTRAINT fk_orders_customer
        FOREIGN KEY (customer_unique_id)
        REFERENCES customer (customer_unique_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 6. ORDER_ITEM (weak entity: depends on ORDERS)
-- ---------------------------------------------------------------------
CREATE TABLE order_item (
    order_id             CHAR(32)       NOT NULL,
    order_item_id        INT            NOT NULL,
    product_id           CHAR(32)       NOT NULL,
    seller_id            CHAR(32)       NOT NULL,
    shipping_limit_date  DATETIME       NOT NULL,
    price                DECIMAL(10,2)  NOT NULL,
    freight_value        DECIMAL(10,2)  NOT NULL,
    PRIMARY KEY (order_id, order_item_id),
    CONSTRAINT fk_item_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_item_product
        FOREIGN KEY (product_id) REFERENCES product (product_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_item_seller
        FOREIGN KEY (seller_id) REFERENCES seller (seller_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 7. PAYMENT (weak entity: depends on ORDERS)
-- ---------------------------------------------------------------------
CREATE TABLE payment (
    order_id              CHAR(32)       NOT NULL,
    payment_sequential    INT            NOT NULL,
    payment_type          VARCHAR(20)    NOT NULL,
    payment_installments  INT            NOT NULL,
    payment_value         DECIMAL(10,2)  NOT NULL,
    PRIMARY KEY (order_id, payment_sequential),
    CONSTRAINT fk_payment_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id)
        ON UPDATE CASCADE ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- 8. REVIEW (weak entity: depends on ORDERS)
-- ---------------------------------------------------------------------
CREATE TABLE review (
    review_id                CHAR(32)      NOT NULL,
    order_id                 CHAR(32)      NOT NULL,
    review_score             TINYINT       NOT NULL,
    review_comment_title     VARCHAR(100)  NULL,
    review_comment_message   VARCHAR(500)  NULL,
    review_creation_date     DATETIME      NOT NULL,
    review_answer_timestamp  DATETIME      NOT NULL,
    PRIMARY KEY (review_id, order_id),
    CONSTRAINT fk_review_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT chk_review_score CHECK (review_score BETWEEN 1 AND 5)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Verification
-- ---------------------------------------------------------------------
SHOW TABLES;