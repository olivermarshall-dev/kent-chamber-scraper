from selenium import webdriver
from selenium.webdriver.common.by import By
import csv
import time
import re
import pandas as pd
import os
from datetime import datetime

class MonitoredScraper:
    def __init__(self):
        self.businesses = []
        self.existing_emails = set()
        self.start_time = datetime.now()
        
        print(f"🚀 Starting monitored scraper at {self.start_time.strftime('%H:%M:%S')}")
        
        # Load existing data
        if os.path.exists('kent_cleaned_directory.csv'):
            df = pd.read_csv('kent_cleaned_directory.csv')
            self.existing_emails = set(df['Email'].dropna())
            print(f"📊 Loaded {len(self.existing_emails)} existing businesses to skip")
        
        # Setup Chrome with shorter timeouts
        options = webdriver.ChromeOptions()
        options.add_argument('--headless=new')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--page-load-strategy=eager')  # Don't wait for all resources
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.set_page_load_timeout(30)  # 30 second timeout
        print("🌐 Browser initialized with 30s timeouts")
    
    def save_progress(self, group_name):
        """Save progress immediately"""
        if self.businesses:
            filename = f'kent_progress_{group_name}.csv'
            pd.DataFrame(self.businesses).to_csv(filename, index=False)
            print(f"💾 Saved {len(self.businesses)} businesses to {filename}")
    
    def scrape_alphabet_group(self, group_num, group_name):
        """Scrape a specific alphabet group with monitoring"""
        print(f"\n{'='*50}")
        print(f"🔤 Processing {group_name} (Group {group_num})")
        print(f"{'='*50}")
        
        try:
            # Navigate to the group
            if group_num == 1:
                url = "https://www.kentinvictachamber.co.uk/find-a-business/"
            else:
                url = f"https://www.kentinvictachamber.co.uk/find-a-business/?&dir={group_num}"
            
            print(f"🌐 Navigating to: {url}")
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
            
            print(f"📁 Found {len(category_urls)} categories in {group_name}")
            
            # Process each category with progress tracking
            group_start_count = len(self.businesses)
            
            for i, cat_info in enumerate(category_urls, 1):
                print(f"\n  📂 [{i}/{len(category_urls)}] {cat_info['name']}")
                
                new_businesses = self.scrape_category(cat_info['url'], cat_info['name'])
                
                if new_businesses > 0:
                    print(f"    ✅ Added {new_businesses} new businesses")
                else:
                    print(f"    ⏭️  No new businesses found")
                
                # Save progress every 5 categories
                if i % 5 == 0:
                    self.save_progress(f"{group_name}_partial")
                
                time.sleep(0.5)  # Short delay between categories
            
            # Calculate group results
            group_new_businesses = len(self.businesses) - group_start_count
            print(f"\n✅ Completed {group_name}: {group_new_businesses} new businesses added")
            
            # Save group progress
            self.save_progress(group_name)
            
            return group_new_businesses
            
        except Exception as e:
            print(f"❌ Error processing {group_name}: {e}")
            self.save_progress(f"{group_name}_error")
            return 0
    
    def scrape_category(self, category_url, category_name):
        """Scrape businesses from a category with timeout protection"""
        try:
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
            
            if not business_urls:
                return 0
            
            # Scrape each business
            new_count = 0
            for business in business_urls[:10]:  # Limit to 10 per category for speed
                data = self.scrape_business(business['url'], business['name'])
                if data and data['Email'] and data['Email'] not in self.existing_emails:
                    self.businesses.append(data)
                    self.existing_emails.add(data['Email'])
                    new_count += 1
                    print(f"      ➕ {data['Company Name']}")
                    
                time.sleep(0.2)  # Very short delay
            
            return new_count
            
        except Exception as e:
            print(f"    ⚠️  Error in category {category_name}: {e}")
            return 0
    
    def scrape_business(self, business_url, business_name):
        """Scrape individual business details quickly"""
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
                url = website.get_attribute('href')
                if url and 'kentinvictachamber' not in url:
                    data['Website'] = url
            except:
                pass
            
            return data if data['Email'] else None
            
        except Exception:
            return None
    
    def create_final_dataset(self):
        """Merge all progress files and create final dataset"""
        print(f"\n🔄 Creating final dataset...")
        
        # Load existing clean data
        existing_df = pd.read_csv('kent_cleaned_directory.csv')
        all_dataframes = [existing_df]
        
        # Load all progress files
        progress_files = [f for f in os.listdir('.') if f.startswith('kent_progress_') and f.endswith('.csv')]
        
        for file in progress_files:
            df = pd.read_csv(file)
            all_dataframes.append(df)
            print(f"  📄 Loaded {len(df)} businesses from {file}")
        
        # Combine all data
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        
        # Remove duplicates
        before_dedup = len(combined_df)
        combined_df = combined_df.drop_duplicates(subset=['Email'], keep='first')
        combined_df = combined_df.sort_values('Company Name')
        
        # Save final dataset
        combined_df.to_csv('kent_complete_directory.csv', index=False)
        
        print(f"📊 Final Dataset Stats:")
        print(f"  • Total businesses: {len(combined_df)}")
        print(f"  • Duplicates removed: {before_dedup - len(combined_df)}")
        print(f"  • File: kent_complete_directory.csv")
    
    def run(self):
        """Main scraping function with full monitoring"""
        try:
            # Define alphabet groups - start with D-F since A-C is mostly done
            groups = [
                (2, "D-F"),
                (3, "G-I"),
                (4, "J-L"),
                (5, "M-O"),
                (6, "P-R"),
                (7, "S-U"),
                (8, "V-Z"),
                (1, "A-C")  # Do A-C last to catch any missed ones
            ]
            
            total_new = 0
            
            # Process each group
            for group_num, group_name in groups:
                elapsed = (datetime.now() - self.start_time).total_seconds() / 60
                print(f"\n⏱️  Time elapsed: {elapsed:.1f} minutes")
                
                new_businesses = self.scrape_alphabet_group(group_num, group_name)
                total_new += new_businesses
                
                print(f"📈 Running total: {total_new} new businesses")
                
                # Take a break between groups
                if group_num != groups[-1][0]:  # Not the last group
                    print("😴 Taking 30-second break...")
                    time.sleep(30)
            
            # Create final dataset
            self.create_final_dataset()
            
            # Final summary
            total_time = (datetime.now() - self.start_time).total_seconds() / 60
            print(f"\n🎉 SCRAPING COMPLETE!")
            print(f"⏱️  Total time: {total_time:.1f} minutes")
            print(f"📊 New businesses found: {total_new}")
            
        except Exception as e:
            print(f"💥 Fatal error: {e}")
            if self.businesses:
                pd.DataFrame(self.businesses).to_csv('kent_emergency_backup.csv', index=False)
                print(f"💾 Saved {len(self.businesses)} businesses to emergency backup")
        
        finally:
            try:
                self.driver.quit()
                print("🔚 Browser closed")
            except:
                pass

if __name__ == "__main__":
    scraper = MonitoredScraper()
    scraper.run()