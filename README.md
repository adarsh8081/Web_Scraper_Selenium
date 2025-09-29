# Simple Amazon Scraper

A clean and simple web scraper for Amazon products using Selenium and BeautifulSoup.

## Features

- 🛒 Scrape Amazon products by category
- 📊 Extract: title, price, rating, reviews, availability, URL
- 💾 Export to CSV and JSON
- 🚀 Simple and easy to use

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Make sure you have Chrome browser installed

## Usage

### Basic Usage

```python
from amazon_scraper import AmazonScraper

# Scrape laptops
with AmazonScraper(category="laptops") as scraper:
    data = scraper.scrape(max_pages=2)
    scraper.save_csv("laptops.csv")
```

### Run Example

```bash
python example.py
```

## Supported Categories

- laptops
- mobiles
- cameras
- headphones
- tablets
- smartwatches
- Or any custom category

## Output

Data is saved in the `output/` folder:
- CSV format for Excel/spreadsheet use
- JSON format for programming use

## Example Output

| Title | Price | Rating | Reviews | Availability | URL |
|-------|-------|--------|---------|--------------|-----|
| Dell Inspiron 15 3000 Laptop | 45,999 | 4.2 | 1,234 | In Stock | https://amazon.in/... |

## Notes

- Runs in headless mode by default (no browser window)
- Automatically handles pagination
- Includes error handling and logging
- Respects Amazon's robots.txt (use responsibly)