from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import csv
import time
import re

class KentChamberSeleniumScraper:
    def __init__(self, headless=False):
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
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        if headless:
            options.add_argument('--headless')
            options.add_argument('--disable-gpu')
            
        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 10)
    
    def get_categories_a_to_c(self):
        """Get all category links starting with A, B, or C"""
        print("Navigating to main directory page...")
        self.driver.get(self.main_url)
        time.sleep(3)  # Wait for page to load
        
        categories = []
        try:
            # Find all category links
            category_elements = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-types/"]')
            
            for element in category_elements:
                try:
                    category_name = element.text.strip()
                    if category_name and category_name[0].upper() in ['A', 'B', 'C']:
                        category_url = element.get_attribute('href')
                        if category_url and category_url not in [c['url'] for c in categories]:
                            categories.append({
                                'name': category_name,
                                'url': category_url
                            })
                            print(f"Found category: {category_name}")
                except:
                    continue
                    
        except Exception as e:
            print(f"Error getting categories: {e}")
            
        # If no categories found, use predefined list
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
            
        return categories
    
    def scrape_businesses_from_category(self, category_url, category_name):
        """Scrape all businesses from a category page"""
        print(f"\nNavigating to {category_name} page...")
        self.driver.get(category_url)
        time.sleep(3)
        
        business_links = []
        try:
            # Find all business listing links
            listing_elements = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-listings/"]')
            
            for element in listing_elements:
                try:
                    business_name = element.text.strip()
                    business_url = element.get_attribute('href')
                    
                    if business_name and business_url:
                        if business_url not in [b['url'] for b in business_links]:
                            business_links.append({
                                'name': business_name,
                                'url': business_url
                            })
                except:
                    continue
                    
            print(f"Found {len(business_links)} businesses in {category_name}")
            
        except Exception as e:
            print(f"Error getting businesses from {category_name}: {e}")
            
        # Scrape each business
        for i, business in enumerate(business_links, 1):
            print(f"  Scraping {i}/{len(business_links)}: {business['name']}")
            business_data = self.scrape_business_details(business['url'])
            if business_data:
                self.businesses.append(business_data)
            time.sleep(1)  # Be respectful to the server
            
    def scrape_business_details(self, business_url):
        """Scrape individual business details"""
        try:
            self.driver.get(business_url)
            time.sleep(2)
            
            business_data = {
                'Company Name': '',
                'Address': '',
                'Phone': '',
                'Email': '',
                'Website': ''
            }
            
            # Get company name
            try:
                name_elem = self.driver.find_element(By.TAG_NAME, 'h2')
                business_data['Company Name'] = name_elem.text.strip()
            except:
                try:
                    name_elem = self.driver.find_element(By.TAG_NAME, 'h1')
                    business_data['Company Name'] = name_elem.text.strip()
                except:
                    pass
            
            # Get address
            try:
                location_elem = self.driver.find_element(By.CSS_SELECTOR, 'div.location')
                address_text = location_elem.text.strip()
                # Remove icon characters
                address_text = re.sub(r'^\s*[^\w\s]+\s*', '', address_text)
                business_data['Address'] = address_text.strip()
            except:
                pass
            
            # Get phone
            try:
                phone_elem = self.driver.find_element(By.CSS_SELECTOR, 'a[href^="tel:"]')
                phone_text = phone_elem.text.strip()
                # Remove icon characters
                phone_text = re.sub(r'^\s*[^\d\s+()-]+\s*', '', phone_text)
                business_data['Phone'] = phone_text.strip()
            except:
                pass
            
            # Get email
            try:
                email_elem = self.driver.find_element(By.CSS_SELECTOR, 'a[href^="mailto:"]')
                email_text = email_elem.text.strip()
                # Remove icon characters
                email_text = re.sub(r'^\s*[^\w@\s.-]+\s*', '', email_text)
                business_data['Email'] = email_text.strip()
            except:
                pass
            
            # Get website
            try:
                website_elem = self.driver.find_element(By.CSS_SELECTOR, 'div.website a')
                business_data['Website'] = website_elem.get_attribute('href')
            except:
                pass
            
            return business_data
            
        except Exception as e:
            print(f"    Error scraping {business_url}: {e}")
            return None
    
    def save_to_csv(self, filename='kent_chamber_businesses.csv'):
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
        
        print(f"Saved {len(self.businesses)} businesses to {filename}")
    
    def run(self):
        """Main scraping function"""
        try:
            print("Starting Kent Chamber of Commerce scraper with Selenium...")
            
            # Get categories A-C
            categories = self.get_categories_a_to_c()
            
            # Scrape each category
            for category in categories:
                self.scrape_businesses_from_category(category['url'], category['name'])
                
                # Navigate back to main page
                print("Returning to main directory...")
                self.driver.get(self.main_url)
                time.sleep(2)
            
            # Save to CSV
            self.save_to_csv()
            print(f"\nScraping complete! Total businesses scraped: {len(self.businesses)}")
            
        except Exception as e:
            print(f"Error during scraping: {e}")
            
        finally:
            self.close()
    
    def close(self):
        """Close the browser driver"""
        if hasattr(self, 'driver'):
            self.driver.quit()

if __name__ == "__main__":
    # Set headless=True to run without opening browser window
    scraper = KentChamberSeleniumScraper(headless=False)
    scraper.run()