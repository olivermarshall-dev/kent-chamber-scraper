# Kent Invicta Chamber of Commerce Business Directory Scraper

This project contains two scrapers for extracting business information from the Kent Invicta Chamber of Commerce directory.

## Features

- Scrapes business information from categories A-C
- Extracts: Company Name, Address, Phone, Email, Website
- Saves data to CSV format
- Two versions: Basic (requests) and Advanced (Selenium)

## Installation

1. Install Python 3.7+
2. Install dependencies:
```bash
pip3 install -r requirements.txt
```

3. For Selenium scraper, install Chrome and ChromeDriver:
   - Download ChromeDriver from https://chromedriver.chromium.org/
   - Ensure ChromeDriver is in your PATH or same directory as script

## Usage

### Basic Scraper (may encounter 403 errors)
```bash
python3 kent_chamber_scraper.py
```

### Selenium Scraper (recommended)
```bash
python3 kent_chamber_selenium_scraper.py
```

To run in headless mode (without browser window):
- Edit `kent_chamber_selenium_scraper.py`
- Change `headless=False` to `headless=True` on the last line

## Output

The scraper creates `kent_chamber_businesses.csv` with columns:
- Company Name
- Address  
- Phone
- Email
- Website

## How It Works

1. Navigates to https://www.kentinvictachamber.co.uk/find-a-business/
2. Finds all business categories starting with A, B, or C
3. Visits each category page
4. Clicks into each business listing
5. Extracts business details
6. Saves all data to CSV

## Troubleshooting

- **403 Forbidden errors**: Use the Selenium version
- **ChromeDriver not found**: Ensure ChromeDriver is installed and in PATH
- **No businesses found**: Check internet connection and website availability

## Customization

To scrape additional categories beyond A-C:
- In either scraper, modify the filter condition from `['A', 'B', 'C']` to include more letters
- Or remove the filter entirely to scrape all categories