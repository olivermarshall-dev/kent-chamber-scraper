from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import csv
import time
import re

class KentCategoryScraper:
    def __init__(self, headless=True):
        self.base_url = "https://www.kentinvictachamber.co.uk"
        self.main_url = "https://www.kentinvictachamber.co.uk/find-a-business/"
        self.businesses = []
        self.setup_driver(headless)
        
    def setup_driver(self, headless):
        """Setup Chrome driver with options"""
        options = webdriver.ChromeOptions()
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        if headless:
            options.add_argument('--headless=new')
            options.add_argument('--disable-gpu')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--window-size=1920,1080')
            
        self.driver = webdriver.Chrome(options=options)
        self.driver.implicitly_wait(10)
        self.wait = WebDriverWait(self.driver, 15)
    
    def get_all_categories(self):
        """Get all category links from the main page"""
        print("Navigating to main directory page...")
        self.driver.get(self.main_url)
        time.sleep(5)  # Wait for page to load
        
        categories = []
        
        try:
            print("Looking for business category links...")
            
            # Find all category links
            category_elements = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-types/"]')
            
            if not category_elements:
                print("No category links found with business-types, trying alternative selectors...")
                # Try alternative selectors
                category_elements = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-category/"]')
            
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
                        print(f"Found category: {text}")
                except:
                    continue
            
            # If no categories found dynamically, use a predefined list
            if not categories:
                print("Using predefined category list...")
                categories = [
                    {'name': 'Accounting', 'url': f'{self.base_url}/business-types/accounting'},
                    {'name': 'Advice', 'url': f'{self.base_url}/business-types/advice'},
                    {'name': 'Agriculture', 'url': f'{self.base_url}/business-types/agriculture'},
                    {'name': 'Automotive', 'url': f'{self.base_url}/business-types/automotive'},
                    {'name': 'Banking', 'url': f'{self.base_url}/business-types/banking'},
                    {'name': 'Building', 'url': f'{self.base_url}/business-types/building'},
                    {'name': 'Business Services', 'url': f'{self.base_url}/business-types/business-services'},
                    {'name': 'Charity', 'url': f'{self.base_url}/business-types/charity'},
                    {'name': 'Cleaning', 'url': f'{self.base_url}/business-types/cleaning'},
                    {'name': 'Communications', 'url': f'{self.base_url}/business-types/communications'},
                    {'name': 'Computing', 'url': f'{self.base_url}/business-types/computing'},
                    {'name': 'Construction', 'url': f'{self.base_url}/business-types/construction'},
                ]
            
        except Exception as e:
            print(f"Error getting categories: {e}")
            
        return categories
    
    def scrape_category_page(self, category_url, category_name):
        """Scrape all businesses from a category page"""
        print(f"\n{'='*50}")
        print(f"Processing category: {category_name}")
        print(f"URL: {category_url}")
        
        self.driver.get(category_url)
        time.sleep(5)  # Wait for page to load
        
        business_links = []
        
        try:
            # Check if we can access the page
            if "403" in self.driver.title or "Forbidden" in self.driver.page_source:
                print(f"  ✗ Access forbidden for {category_name}")
                return []
            
            # Find all business listing links on the category page
            listing_elements = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-listings/"]')
            
            if not listing_elements:
                print(f"  No business listings found in {category_name}")
                # Try alternative selectors
                listing_elements = self.driver.find_elements(By.CSS_SELECTOR, '.listing a, .business a, h2 a, h3 a')
            
            seen_urls = set()
            for element in listing_elements:
                try:
                    href = element.get_attribute('href')
                    text = element.text.strip()
                    
                    if href and '/business-listings/' in href and text:
                        if href not in seen_urls:
                            seen_urls.add(href)
                            business_links.append({
                                'name': text,
                                'url': href
                            })
                except:
                    continue
            
            print(f"  Found {len(business_links)} businesses in {category_name}")
            
        except Exception as e:
            print(f"  Error scraping category {category_name}: {e}")
        
        return business_links
    
    def scrape_business_details(self, business_url, business_name):
        """Scrape individual business details"""
        try:
            self.driver.get(business_url)
            time.sleep(2)
            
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
                            break  # Use the first non-default phone number
            except Exception as e:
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
                                break  # Use the first non-default email
            except Exception as e:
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
            
        except Exception as e:
            print(f"      Error scraping details: {e}")
            return None
    
    def save_to_csv(self, filename='kent_businesses.csv'):
        """Save scraped businesses to CSV"""
        if not self.businesses:
            print("No businesses to save")
            return
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['Company Name', 'Address', 'Phone', 'Email', 'Website']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for business in self.businesses:
                writer.writerow(business)
        
        print(f"\n✓ Saved {len(self.businesses)} businesses to {filename}")
    
    def run(self, limit_categories=None):
        """Main scraping function
        
        Args:
            limit_categories: Number of categories to scrape (None for all)
        """
        try:
            print("="*60)
            print("Kent Chamber of Commerce Business Directory Scraper")
            print("Running in headless mode...")
            print("="*60)
            
            # Get all categories
            categories = self.get_all_categories()
            
            if not categories:
                print("No categories found!")
                return
            
            # Limit categories if specified
            if limit_categories:
                categories = categories[:limit_categories]
                print(f"\nLimiting to first {limit_categories} categories")
            
            print(f"\nTotal categories to process: {len(categories)}")
            
            # Process each category
            for i, category in enumerate(categories, 1):
                business_links = self.scrape_category_page(category['url'], category['name'])
                
                if business_links:
                    print(f"  Scraping individual business details...")
                    for j, business in enumerate(business_links, 1):
                        print(f"    [{j}/{len(business_links)}] {business['name']}")
                        
                        details = self.scrape_business_details(business['url'], business['name'])
                        if details:
                            self.businesses.append(details)
                        
                        time.sleep(0.5)  # Be polite to the server
                
                time.sleep(1)  # Pause between categories
            
            # Save to CSV
            self.save_to_csv()
            
            # Print summary
            print("\n" + "="*60)
            print("SCRAPING COMPLETE")
            print(f"Total categories processed: {len(categories)}")
            print(f"Total businesses scraped: {len(self.businesses)}")
            print("="*60)
            
        except Exception as e:
            print(f"\nError during scraping: {e}")
            import traceback
            traceback.print_exc()
            
        finally:
            self.close()
    
    def close(self):
        """Close the browser driver"""
        if hasattr(self, 'driver'):
            self.driver.quit()

if __name__ == "__main__":
    # Run scraper in headless mode
    # To scrape all categories, use: scraper.run()
    # To limit to first N categories, use: scraper.run(limit_categories=N)
    scraper = KentCategoryScraper(headless=True)
    scraper.run(limit_categories=5)  # Scrape first 5 categories as a test