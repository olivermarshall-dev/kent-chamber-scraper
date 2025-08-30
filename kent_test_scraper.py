from selenium import webdriver
from selenium.webdriver.common.by import By
import time
import csv
import re
import pandas as pd
import os

def test_scrape_single_category():
    """Test scraping a single category to verify it works"""
    
    print("Starting test scraper...")
    
    # Setup Chrome
    options = webdriver.ChromeOptions()
    options.add_argument('--headless=new')
    options.add_argument('--disable-gpu')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    driver = webdriver.Chrome(options=options)
    
    try:
        # Navigate to D-F section
        print("Navigating to D-F section...")
        driver.get("https://www.kentinvictachamber.co.uk/find-a-business/?&dir=2")
        time.sleep(3)
        
        # Get categories
        print("Finding categories...")
        categories = driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-types/"]')
        
        if categories:
            print(f"Found {len(categories)} categories")
            
            # Test with first category
            first_cat_url = categories[0].get_attribute('href')
            first_cat_name = categories[0].text.strip()
            
            print(f"\nTesting category: {first_cat_name}")
            print(f"URL: {first_cat_url}")
            
            # Navigate to category
            driver.get(first_cat_url)
            time.sleep(3)
            
            # Find businesses
            listings = driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-listings/"]')
            
            # Filter out "Find out More"
            valid_listings = []
            for listing in listings:
                text = listing.text.strip()
                if text and 'find out more' not in text.lower():
                    valid_listings.append({
                        'name': text,
                        'url': listing.get_attribute('href')
                    })
            
            print(f"Found {len(valid_listings)} businesses (after filtering)")
            
            # Test scraping first business
            if valid_listings:
                test_business = valid_listings[0]
                print(f"\nTesting business scrape: {test_business['name']}")
                
                driver.get(test_business['url'])
                time.sleep(2)
                
                # Extract details
                business_data = {
                    'Company Name': test_business['name'],
                    'Address': '',
                    'Phone': '',
                    'Email': '',
                    'Website': ''
                }
                
                # Get phone
                phone_links = driver.find_elements(By.CSS_SELECTOR, 'a[href^="tel:"]')
                for phone_elem in phone_links:
                    phone_href = phone_elem.get_attribute('href')
                    if phone_href:
                        phone_number = phone_href.replace('tel:', '').strip()
                        if phone_number != '01233503838':  # Skip chamber default
                            business_data['Phone'] = phone_number
                            break
                
                # Get email  
                email_links = driver.find_elements(By.CSS_SELECTOR, 'a[href^="mailto:"]')
                for email_elem in email_links:
                    email_href = email_elem.get_attribute('href')
                    if email_href and '?subject=' not in email_href:
                        email = email_href.replace('mailto:', '').strip()
                        if email != 'info@kentinvictachamber.co.uk':  # Skip chamber default
                            business_data['Email'] = email
                            break
                
                print("\nExtracted data:")
                for key, value in business_data.items():
                    print(f"  {key}: {value}")
                
                return True
        else:
            print("No categories found!")
            return False
            
    except Exception as e:
        print(f"Error: {e}")
        return False
        
    finally:
        driver.quit()
        print("\nTest complete!")

if __name__ == "__main__":
    test_scrape_single_category()