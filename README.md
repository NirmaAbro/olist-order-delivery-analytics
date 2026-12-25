# Olist E-Commerce Order and Delivery Management System

Database design, SQL implementation and data analysis of a real e-commerce dataset.

Course project, BSc in Economics with Data Science, Università degli Studi di Cassino e del Lazio Meridionale.

## What this project does

The project builds a relational database (MySQL) for an online marketplace and uses it to study one question:
**how does delivery performance affect customer satisfaction?**

It follows five phases:

| Phase | Content | Main files |
|---|---|---|
| 1. Conceptual model | ER diagram (draw.io) with 8 entities, 7 relationships, 3 weak entities | `olist_er_diagram_final.drawio` |
| 2. Relational model | 8 MySQL tables, 7 foreign keys, MySQL Workbench model | `01_create_schema.sql`, `olist_model_folder/` |
| 3. SQL implementation | Database creation, `INSERT INTO` load, 14 queries and a view | `03_insert_*.sql`, `02_queries.sql` |
| 4. Data analysis | Export to pandas, quality assessment, cleaning, transformation, charts, machine learning | `phase4_01_load.py` to `phase4_06_model.py` |
| 5. Report | Written report | not stored in this repository |

## Data source

Brazilian E-Commerce Public Dataset by Olist, published on Kaggle:
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

- Licence: CC BY-NC-SA 4.0 (attribution, non-commercial, share alike).
- 99,441 orders placed between 4 September 2016 and 17 October 2018.
- The data files are **not** included in this repository. Download them and place the CSV files in a folder called `data/`.
- Eight of the nine files are used. The geolocation file is not used.

## Repository structure

```
.
├── 01_create_schema.sql            creates the database olist_db and the 8 tables
├── 02_queries.sql                  14 queries and the view v_order_analysis
├── 03_insert_sample_data.sql       creates olist_sample and loads 1,500 orders with INSERT INTO
├── 03_insert_full_data.sql         full load with INSERT INTO (generated, large, not in the repository)
├── load_data.py                    loads the CSV files into olist_db with Python
├── make_insert_script.py           generates the sample INSERT script
├── make_insert_script_full.py      generates the full INSERT script
├── explore.py, checks.py ... checks4.py   exploration and verification of the source data
├── phase4_01_load.py               exports the view into pandas (raw copy)
├── phase4_02_quality.py            data quality assessment
├── phase4_03_clean.py              cleaning with a log of every decision
├── phase4_04_transform.py          derived features, encoding, scaling
├── phase4_05_charts.py             charts
├── phase4_06_model.py              machine learning extension
├── figures/                        charts created by the scripts
├── olist_model_folder/             MySQL Workbench model (.mwb)
├── requirements.txt                Python packages
└── data/                           CSV files (not in the repository)
```

## Requirements

- MySQL Server 8.0 and MySQL Workbench 8.0
- Python 3.10 or newer
- The Python packages in `requirements.txt`

## How to reproduce the project

### 1. Prepare Python

```bash
python -m venv .venv
source .venv/bin/activate          # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt
```

### 2. Get the data

Download the Olist dataset from Kaggle and put the CSV files in `data/`.

### 3. Create and fill the database

The scripts connect to MySQL on `127.0.0.1:3306` as user `root` and ask for the password when they start. **No password is stored in any file.** If your user or port is different, change the connection string at the top of each script.

Quick way, with the sample (1,500 orders):

1. Run `03_insert_sample_data.sql` in MySQL Workbench. It creates the database `olist_sample`, the tables, and fills them with `INSERT INTO`.

Full data:

1. Run `01_create_schema.sql` in MySQL Workbench (creates `olist_db` and the tables).
2. Run `python load_data.py` (fills all tables from the CSV files).
3. Optional: run `python make_insert_script_full.py`. It writes `03_insert_full_data.sql`, a single SQL script that recreates the whole database with `INSERT INTO` statements. Run it with **File > Run SQL Script** in Workbench.
4. Run the view block of `02_queries.sql` (`CREATE OR REPLACE VIEW v_order_analysis ...`) if the view does not exist yet. `03_insert_full_data.sql` already includes it.

Expected row counts: category 73, customer 96,096, seller 3,095, product 32,951, orders 99,441, order_item 112,650, payment 103,886, review 99,224.

### 4. Run the queries

Open `02_queries.sql` in Workbench and run the queries one at a time (`Ctrl+Enter`).

### 5. Run the analysis

Run the scripts in this order from the project folder. Each one prints its results; the first asks for the MySQL password.

```bash
python phase4_01_load.py       # export of the view, raw copy in data/order_analysis_raw.csv
python phase4_02_quality.py    # quality assessment, figures/01_missing_values.png
python phase4_03_clean.py      # cleaning, data/cleaning_log.csv, analysis set
python phase4_04_transform.py  # features, encoding, scaling
python phase4_05_charts.py     # figures/02 to 07
python phase4_06_model.py      # models, figures/08 and 09
```

Random seeds are fixed, so the results can be reproduced.

## Main results

- 95,823 orders (96.4%) form the analysis set: delivered, with a delivery date, a review and a valid payment.
- Median delivery time is 10 days: 9 days in the Southeast and 20 days in the North.
- 6.66% of orders arrive late. Their average review score is 2.27, against 4.29 for on-time orders. 62% of late orders get 1 or 2 stars, against 9% of on-time orders.
- A random forest finds about half of the low reviews (recall 0.515, precision 0.413, ROC-AUC 0.748). Delivery information provides most of the predictive power.

## Limitations

- The results show association, not causation.
- The model uses information that is known only after delivery, so it cannot predict at checkout.
- One random train/test split was used, without cross-validation or tuning.
- Review text, product quality and seller-to-customer distance are not used. They are proposed as future work.

## Acknowledgements and data licence

The dataset belongs to Olist and is used under the licence CC BY-NC-SA 4.0. This repository contains only the code and the results created for the course project.
