from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, InvalidSessionIdException
import csv
import time
import re
import pandas as pd
import os
from datetime import datetime

class KentRobustScraper:
    def __init__(self, headless=True):
        self.base_url = "https://www.kentinvictachamber.co.uk"
        self.main_url = "https://www.kentinvictachamber.co.uk/find-a-business/"
        self.businesses = []
        self.scraped_urls = set()
        self.existing_businesses = set()
        self.driver = None
        self.headless = headless
        self.session_refresh_counter = 0
        self.max_operations_before_refresh = 100  # Increased to 100 operations
        
        print("Initializing scraper...")
        
        # Load existing data to avoid duplicates
        self.load_existing_data()
        
        # Initialize driver
        self.setup_driver()
        
    def load_existing_data(self):
        """Load existing businesses to avoid re-scraping"""
        if os.path.exists('kent_cleaned_directory.csv'):
            try:
                df = pd.read_csv('kent_cleaned_directory.csv')
                # Create a set of unique identifiers (company name + email)
                for _, row in df.iterrows():
                    identifier = f"{row['Company Name']}|{row['Email']}"
                    self.existing_businesses.add(identifier)
                print(f"Loaded {len(self.existing_businesses)} existing businesses to skip")
            except Exception as e:
                print(f"Error loading existing data: {e}")
        
    def setup_driver(self):
        """Setup Chrome driver with options"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
        
        options = webdriver.ChromeOptions()
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        if self.headless:
            options.add_argument('--headless=new')
            options.add_argument('--disable-gpu')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--window-size=1920,1080')
            
        self.driver = webdriver.Chrome(options=options)
        self.driver.implicitly_wait(10)
        self.wait = WebDriverWait(self.driver, 15)
        self.session_refresh_counter = 0
        print("Browser session initialized")
    
    def refresh_session_if_needed(self):
        """Refresh browser session periodically to avoid timeout"""
        self.session_refresh_counter += 1
        if self.session_refresh_counter >= self.max_operations_before_refresh:
            print("Refreshing browser session to avoid timeout...")
            self.setup_driver()
            time.sleep(2)
    
    def safe_driver_operation(self, operation, *args, **kwargs):
        """Safely execute driver operations with session recovery"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                return operation(*args, **kwargs)
            except InvalidSessionIdException:
                print(f"Session expired, reinitializing browser (attempt {attempt + 1}/{max_retries})...")
                self.setup_driver()
                time.sleep(2)
                if attempt == max_retries - 1:
                    raise
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                time.sleep(1)
    
    def navigate_to_alphabet_group(self, group_name):
        """Navigate to a specific alphabet group with session recovery"""
        print(f"\nNavigating to alphabet group: {group_name}")
        
        def _navigate():
            self.driver.get(self.main_url)
            time.sleep(3)
            
            # Map group names to dir parameters
            group_map = {
                "A-C": "1",  # or no parameter
                "D-F": "2",
                "G-I": "3",
                "J-L": "4",
                "M-O": "5",
                "P-R": "6",
                "S-U": "7",
                "V-Z": "8"
            }
            
            if group_name in group_map and group_name != "A-C":
                url = f"{self.main_url}?&dir={group_map[group_name]}"
                self.driver.get(url)
                time.sleep(3)
            
            return True
        
        return self.safe_driver_operation(_navigate)
    
    def get_categories_for_current_group(self):
        """Get all category links from the current alphabet group"""
        def _get_categories():
            categories = []
            category_elements = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-types/"]')
            
            seen_urls = set()
            for element in category_elements:
                try:
                    href = element.get_attribute('href')
                    text = element.text.strip()
                    
                    if href and text and href not in seen_urls:
                        seen_urls.add(href)
                        categories.append({
                            'name': text,
                            'url': href
                        })
                except:
                    continue
            
            return categories
        
        return self.safe_driver_operation(_get_categories)
    
    def scrape_category_page(self, category_url, category_name):
        """Scrape all businesses from a category page"""
        print(f"  Processing category: {category_name}")
        
        def _scrape_category():
            self.driver.get(category_url)
            time.sleep(3)
            
            business_links = []
            
            # Check if page is accessible
            if "403" in self.driver.title or "Forbidden" in self.driver.page_source:
                print(f"    ✗ Access forbidden for {category_name}")
                return []
            
            # Find all business listing links
            listing_elements = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-listings/"]')
            
            for element in listing_elements:
                try:
                    href = element.get_attribute('href')
                    text = element.text.strip()
                    
                    # Skip "Find out More" links
                    if text and 'find out more' not in text.lower() and href and '/business-listings/' in href:
                        if href not in self.scraped_urls:
                            business_links.append({
                                'name': text,
                                'url': href
                            })
                except:
                    continue
            
            # Filter out already scraped businesses
            filtered_links = []
            for link in business_links:
                # Check if this business is already in our existing data
                temp_identifier = f"{link['name']}|"  # Partial check with just name
                is_existing = any(existing.startswith(temp_identifier) for existing in self.existing_businesses)
                if not is_existing:
                    filtered_links.append(link)
            
            print(f"    Found {len(filtered_links)} new businesses (skipped {len(business_links) - len(filtered_links)} existing)")
            return filtered_links
        
        return self.safe_driver_operation(_scrape_category)
    
    def scrape_business_details(self, business_url, business_name):
        """Scrape individual business details with session recovery"""
        def _scrape_details():
            self.driver.get(business_url)
            time.sleep(2)
            
            self.scraped_urls.add(business_url)
            
            business_data = {
                'Company Name': business_name,
                'Address': '',
                'Phone': '',
                'Email': '',
                'Website': ''
            }
            
            # Get company name
            try:
                name_selectors = ['h1', 'h2', '.business-name', '.entry-title']
                for selector in name_selectors:
                    try:
                        name_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if name_elem and name_elem.text.strip():
                            business_data['Company Name'] = name_elem.text.strip()
                            break
                    except:
                        continue
            except:
                pass
            
            # Get address
            try:
                location_selectors = ['div.location', '.location', 'div.address', '.address']
                for selector in location_selectors:
                    try:
                        location_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if location_elem:
                            address_text = location_elem.text.strip()
                            address_text = re.sub(r'^[^\w\s]+\s*', '', address_text)
                            if address_text:
                                business_data['Address'] = address_text
                                break
                    except:
                        continue
            except:
                pass
            
            # Get phone - extract from ALL phone links and filter out chamber's default
            try:
                phone_links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href^="tel:"]')
                for phone_elem in phone_links:
                    phone_href = phone_elem.get_attribute('href')
                    if phone_href and phone_href.startswith('tel:'):
                        phone_number = phone_href.replace('tel:', '').strip()
                        # Skip the chamber's default phone number
                        if phone_number != '01233503838' and phone_number:
                            business_data['Phone'] = phone_number
                            break
            except:
                pass
            
            # Get email - extract from ALL email links and filter out chamber's default
            try:
                email_links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href^="mailto:"]')
                for email_elem in email_links:
                    email_href = email_elem.get_attribute('href')
                    if email_href and email_href.startswith('mailto:'):
                        # Skip sharing links and chamber's default email
                        if '?subject=' not in email_href:
                            email_address = email_href.replace('mailto:', '').strip()
                            if email_address != 'info@kentinvictachamber.co.uk' and email_address and '@' in email_address:
                                business_data['Email'] = email_address
                                break
            except:
                pass
            
            # Get website
            try:
                website_selectors = ['div.website a', '.website a']
                for selector in website_selectors:
                    try:
                        website_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if website_elem:
                            website_url = website_elem.get_attribute('href')
                            if website_url and 'kentinvictachamber' not in website_url:
                                business_data['Website'] = website_url
                                break
                    except:
                        continue
            except:
                pass
            
            return business_data
        
        try:
            return self.safe_driver_operation(_scrape_details)
        except Exception as e:
            print(f"      Error scraping {business_url}: {e}")
            return None
    
    def save_progress(self, filename='kent_incremental_directory.csv'):
        """Save current progress to CSV"""
        if not self.businesses:
            return
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['Company Name', 'Address', 'Phone', 'Email', 'Website']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for business in self.businesses:
                writer.writerow(business)
        
        print(f"  Progress saved: {len(self.businesses)} new businesses")
    
    def run(self):
        """Main scraping function with robust error handling"""
        try:
            print("="*60)
            print("Kent Chamber ROBUST Scraper - Resuming from existing data")
            print(f"Skipping {len(self.existing_businesses)} already scraped businesses")
            print("="*60)
            
            alphabet_groups = ["A-C", "D-F", "G-I", "J-L", "M-O", "P-R", "S-U", "V-Z"]
            
            total_categories_processed = 0
            
            for group in alphabet_groups:
                print(f"\n{'='*50}")
                print(f"PROCESSING ALPHABET GROUP: {group}")
                print(f"{'='*50}")
                
                try:
                    # Navigate to alphabet group
                    self.navigate_to_alphabet_group(group)
                    
                    # Get categories
                    categories = self.get_categories_for_current_group()
                    
                    if not categories:
                        print(f"No categories found in {group}")
                        continue
                    
                    print(f"Found {len(categories)} categories in {group}")
                    
                    # Process each category
                    for i, category in enumerate(categories, 1):
                        print(f"\n[{i}/{len(categories)}] Category: {category['name']}")
                        
                        # Refresh session periodically
                        self.refresh_session_if_needed()
                        
                        try:
                            business_links = self.scrape_category_page(category['url'], category['name'])
                            
                            if business_links:
                                for j, business in enumerate(business_links, 1):
                                    print(f"      [{j}/{len(business_links)}] {business['name']}")
                                    
                                    details = self.scrape_business_details(business['url'], business['name'])
                                    if details:
                                        # Double-check it's not a duplicate
                                        identifier = f"{details['Company Name']}|{details['Email']}"
                                        if identifier not in self.existing_businesses:
                                            self.businesses.append(details)
                                            self.existing_businesses.add(identifier)
                                    
                                    time.sleep(0.5)
                            
                            total_categories_processed += 1
                            
                            # Save progress every 10 categories
                            if total_categories_processed % 10 == 0:
                                self.save_progress()
                            
                        except Exception as e:
                            print(f"    Error processing category {category['name']}: {e}")
                            continue
                        
                        time.sleep(1)
                    
                except Exception as e:
                    print(f"Error processing group {group}: {e}")
                    continue
                
                print(f"\nCompleted {group}: {len(self.businesses)} new businesses found so far")
            
            # Save final results
            self.save_progress('kent_new_businesses.csv')
            
            # Merge with existing data
            self.merge_with_existing_data()
            
            print("\n" + "="*60)
            print("SCRAPING COMPLETE")
            print(f"Total new businesses scraped: {len(self.businesses)}")
            print("="*60)
            
        except Exception as e:
            print(f"\nError during scraping: {e}")
            import traceback
            traceback.print_exc()
            
            # Save what we have
            if self.businesses:
                print("\nSaving partial results...")
                self.save_progress('kent_partial_new.csv')
        
        finally:
            self.close()
    
    def merge_with_existing_data(self):
        """Merge new data with existing cleaned data"""
        try:
            # Load existing data
            existing_df = pd.read_csv('kent_cleaned_directory.csv')
            
            # Convert new data to DataFrame
            if self.businesses:
                new_df = pd.DataFrame(self.businesses)
                
                # Combine dataframes
                combined_df = pd.concat([existing_df, new_df], ignore_index=True)
                
                # Remove any duplicates that might have slipped through
                combined_df = combined_df.drop_duplicates(subset=['Company Name', 'Email'], keep='first')
                
                # Sort by company name
                combined_df = combined_df.sort_values('Company Name')
                
                # Save final combined data
                combined_df.to_csv('kent_complete_directory.csv', index=False)
                
                print(f"\n✓ Final directory saved: {len(combined_df)} total businesses")
                print(f"  - Existing: {len(existing_df)}")
                print(f"  - New: {len(new_df)}")
            else:
                print("\nNo new businesses found to add")
                
        except Exception as e:
            print(f"Error merging data: {e}")
    
    def close(self):
        """Close the browser driver"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

if __name__ == "__main__":
    print("Starting robust scraper with session recovery...")
    print("This will skip already scraped businesses and handle session timeouts")
    print("-" * 60)
    
    scraper = KentRobustScraper(headless=True)
    scraper.run()