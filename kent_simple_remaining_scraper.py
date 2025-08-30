from selenium import webdriver
from selenium.webdriver.common.by import By
import csv
import time
import re
import pandas as pd
import os

class SimpleRemainingScraper:
    def __init__(self):
        self.businesses = []
        self.existing_emails = set()
        
        # Load existing data
        if os.path.exists('kent_cleaned_directory.csv'):
            df = pd.read_csv('kent_cleaned_directory.csv')
            self.existing_emails = set(df['Email'].dropna())
            print(f"Loaded {len(self.existing_emails)} existing businesses")
        
        # Setup Chrome
        options = webdriver.ChromeOptions()
        options.add_argument('--headless=new')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        
        self.driver = webdriver.Chrome(options=options)
        print("Browser initialized")
    
    def scrape_alphabet_group(self, group_num, group_name):
        """Scrape a specific alphabet group"""
        print(f"\n{'='*50}")
        print(f"Processing {group_name}")
        print(f"{'='*50}")
        
        # Navigate to the group
        if group_num == 1:
            url = "https://www.kentinvictachamber.co.uk/find-a-business/"
        else:
            url = f"https://www.kentinvictachamber.co.uk/find-a-business/?&dir={group_num}"
        
        self.driver.get(url)
        time.sleep(3)
        
        # Get all category links
        categories = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-types/"]')
        category_urls = []
        
        for cat in categories:
            href = cat.get_attribute('href')
            name = cat.text.strip()
            if href and name:
                category_urls.append({'url': href, 'name': name})
        
        print(f"Found {len(category_urls)} categories")
        
        # Process each category
        for cat_info in category_urls:
            self.scrape_category(cat_info['url'], cat_info['name'])
            time.sleep(1)
    
    def scrape_category(self, category_url, category_name):
        """Scrape businesses from a category"""
        print(f"\n  Category: {category_name}")
        
        self.driver.get(category_url)
        time.sleep(2)
        
        # Get all business links
        listings = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-listings/"]')
        business_urls = []
        
        for listing in listings:
            text = listing.text.strip()
            href = listing.get_attribute('href')
            
            # Skip "Find out More" and empty links
            if text and href and 'find out more' not in text.lower():
                business_urls.append({'name': text, 'url': href})
        
        print(f"    Found {len(business_urls)} businesses")
        
        # Scrape each business
        new_count = 0
        for business in business_urls:
            data = self.scrape_business(business['url'], business['name'])
            if data:
                # Check if it's new (not in existing data)
                if data['Email'] and data['Email'] not in self.existing_emails:
                    self.businesses.append(data)
                    self.existing_emails.add(data['Email'])
                    new_count += 1
        
        if new_count > 0:
            print(f"    Added {new_count} new businesses")
    
    def scrape_business(self, business_url, business_name):
        """Scrape individual business details"""
        try:
            self.driver.get(business_url)
            time.sleep(1)
            
            data = {
                'Company Name': business_name,
                'Address': '',
                'Phone': '',
                'Email': '',
                'Website': ''
            }
            
            # Get address
            try:
                location = self.driver.find_element(By.CSS_SELECTOR, 'div.location')
                if location:
                    address = location.text.strip()
                    address = re.sub(r'^[^\w\s]+\s*', '', address)
                    data['Address'] = address
            except:
                pass
            
            # Get phone
            phone_links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href^="tel:"]')
            for phone in phone_links:
                href = phone.get_attribute('href')
                if href:
                    number = href.replace('tel:', '').strip()
                    if number != '01233503838':  # Skip chamber default
                        data['Phone'] = number
                        break
            
            # Get email
            email_links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href^="mailto:"]')
            for email in email_links:
                href = email.get_attribute('href')
                if href and '?subject=' not in href:
                    address = href.replace('mailto:', '').strip()
                    if address != 'info@kentinvictachamber.co.uk':  # Skip chamber default
                        data['Email'] = address
                        break
            
            # Get website
            try:
                website = self.driver.find_element(By.CSS_SELECTOR, 'div.website a')
                if website:
                    url = website.get_attribute('href')
                    if url and 'kentinvictachamber' not in url:
                        data['Website'] = url
            except:
                pass
            
            return data
            
        except Exception as e:
            return None
    
    def save_and_merge(self):
        """Save new businesses and merge with existing"""
        if not self.businesses:
            print("\nNo new businesses found")
            return
        
        # Save new businesses
        new_df = pd.DataFrame(self.businesses)
        new_df.to_csv('kent_new_businesses.csv', index=False)
        print(f"\nSaved {len(self.businesses)} new businesses")
        
        # Load existing and merge
        existing_df = pd.read_csv('kent_cleaned_directory.csv')
        combined_df = pd.concat([existing_df, new_df], ignore_index=True)
        
        # Remove any duplicates
        combined_df = combined_df.drop_duplicates(subset=['Email'], keep='first')
        combined_df = combined_df.sort_values('Company Name')
        
        # Save combined
        combined_df.to_csv('kent_complete_directory.csv', index=False)
        print(f"Created complete directory with {len(combined_df)} total businesses")
    
    def run(self):
        """Main scraping function"""
        try:
            print("Starting scraper for remaining businesses...")
            
            # Define alphabet groups
            groups = [
                (1, "A-C"),  # Already mostly done
                (2, "D-F"),
                (3, "G-I"),
                (4, "J-L"),
                (5, "M-O"),
                (6, "P-R"),
                (7, "S-U"),
                (8, "V-Z")
            ]
            
            # Process each group
            for group_num, group_name in groups:
                self.scrape_alphabet_group(group_num, group_name)
                
                # Save progress after each group
                if self.businesses:
                    temp_df = pd.DataFrame(self.businesses)
                    temp_df.to_csv(f'kent_temp_{group_name.replace("-", "_")}.csv', index=False)
                    print(f"  Progress saved for {group_name}")
            
            # Final save and merge
            self.save_and_merge()
            
        except Exception as e:
            print(f"Error: {e}")
            # Save what we have
            if self.businesses:
                pd.DataFrame(self.businesses).to_csv('kent_partial_new.csv', index=False)
                print(f"Saved {len(self.businesses)} businesses to partial file")
        
        finally:
            self.driver.quit()
            print("\nScraping complete!")

if __name__ == "__main__":
    scraper = SimpleRemainingScraper()
    scraper.run()