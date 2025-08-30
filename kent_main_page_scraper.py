from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import csv
import time
import re

class KentMainPageScraper:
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
    
    def scrape_main_page_businesses(self):
        """Scrape all businesses directly from the main find-a-business page"""
        print("Navigating to main directory page...")
        self.driver.get(self.main_url)
        time.sleep(5)  # Wait for page to fully load
        
        business_links = []
        
        try:
            print("Looking for business listings on the main page...")
            
            # Try multiple selectors to find business listings
            selectors = [
                'a[href*="/business-listings/"]',
                '.business-listing a',
                '.listing a',
                'h2 a',
                'h3 a',
                '.entry-title a',
                '.business-name a'
            ]
            
            found_elements = []
            for selector in selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    print(f"Found {len(elements)} elements with selector: {selector}")
                    found_elements.extend(elements)
            
            # Remove duplicates and filter
            seen_urls = set()
            for element in found_elements:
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
                            print(f"Found business: {text}")
                except Exception as e:
                    continue
            
            # If no business listings found, look for any featured businesses or recent listings
            if not business_links:
                print("No direct business listings found, checking for featured/recent businesses...")
                
                # Get page source to analyze
                page_source = self.driver.page_source
                if 'business-listings' in page_source:
                    print("Business listings references found in page source")
                    
                    # Try to find all links that might be businesses
                    all_links = self.driver.find_elements(By.TAG_NAME, 'a')
                    for link in all_links:
                        try:
                            href = link.get_attribute('href')
                            text = link.text.strip()
                            if href and '/business-listings/' in href and text and len(text) > 3:
                                if href not in seen_urls:
                                    seen_urls.add(href)
                                    business_links.append({
                                        'name': text,
                                        'url': href
                                    })
                        except:
                            continue
            
            print(f"\nTotal businesses found on main page: {len(business_links)}")
            
        except Exception as e:
            print(f"Error finding businesses on main page: {e}")
        
        return business_links
    
    def scrape_business_details(self, business_url, business_name):
        """Scrape individual business details"""
        try:
            print(f"  Scraping details for: {business_name}")
            self.driver.get(business_url)
            time.sleep(3)
            
            business_data = {
                'Company Name': business_name,  # Use the name we already have as fallback
                'Address': '',
                'Phone': '',
                'Email': '',
                'Website': ''
            }
            
            # Get company name from the page
            try:
                # Try multiple selectors for the company name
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
                # Try multiple selectors for location
                location_selectors = [
                    'div.location',
                    '.location',
                    'div.address',
                    '.address',
                    '[class*="location"]',
                    '[class*="address"]'
                ]
                for selector in location_selectors:
                    try:
                        location_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if location_elem:
                            address_text = location_elem.text.strip()
                            # Remove icon characters
                            address_text = re.sub(r'^[^\w\s]+\s*', '', address_text)
                            if address_text:
                                business_data['Address'] = address_text
                                break
                    except:
                        continue
            except:
                pass
            
            # Get phone
            try:
                phone_elem = self.driver.find_element(By.CSS_SELECTOR, 'a[href^="tel:"]')
                if phone_elem:
                    phone_text = phone_elem.text.strip()
                    # Clean up phone number
                    phone_text = re.sub(r'^[^\d\s+()-]+\s*', '', phone_text)
                    business_data['Phone'] = phone_text
            except:
                pass
            
            # Get email
            try:
                email_elem = self.driver.find_element(By.CSS_SELECTOR, 'a[href^="mailto:"]')
                if email_elem:
                    # Get from href attribute if text is empty
                    email_text = email_elem.text.strip()
                    if not email_text:
                        email_href = email_elem.get_attribute('href')
                        if email_href and email_href.startswith('mailto:'):
                            email_text = email_href.replace('mailto:', '')
                    else:
                        # Clean up email text
                        email_text = re.sub(r'^[^\w@\s.-]+\s*', '', email_text)
                    business_data['Email'] = email_text
            except:
                pass
            
            # Get website
            try:
                # Try multiple selectors for website
                website_selectors = [
                    'div.website a',
                    '.website a',
                    'a[target="_blank"][href^="http"]',
                    '[class*="website"] a'
                ]
                for selector in website_selectors:
                    try:
                        website_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if website_elem:
                            website_url = website_elem.get_attribute('href')
                            # Skip if it's an internal link
                            if website_url and 'kentinvictachamber' not in website_url:
                                business_data['Website'] = website_url
                                break
                    except:
                        continue
            except:
                pass
            
            return business_data
            
        except Exception as e:
            print(f"    Error scraping {business_url}: {e}")
            return None
    
    def save_to_csv(self, filename='kent_main_page_businesses.csv'):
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
        
        print(f"\nSaved {len(self.businesses)} businesses to {filename}")
    
    def run(self):
        """Main scraping function"""
        try:
            print("Starting Kent Chamber of Commerce main page scraper...")
            print("Running in headless mode...\n")
            
            # Get businesses from main page
            business_links = self.scrape_main_page_businesses()
            
            if not business_links:
                print("No businesses found on the main page.")
                print("The page might be using dynamic loading or require interaction.")
                return
            
            # Scrape each business
            print(f"\nScraping details for {len(business_links)} businesses...")
            for i, business in enumerate(business_links, 1):
                print(f"\n[{i}/{len(business_links)}] Processing: {business['name']}")
                
                details = self.scrape_business_details(business['url'], business['name'])
                if details:
                    self.businesses.append(details)
                    print(f"    ✓ Successfully scraped")
                else:
                    print(f"    ✗ Failed to scrape details")
                
                # Be polite to the server
                time.sleep(1)
            
            # Save to CSV
            self.save_to_csv()
            
            # Print summary
            print("\n" + "="*50)
            print(f"Scraping complete!")
            print(f"Total businesses found: {len(business_links)}")
            print(f"Successfully scraped: {len(self.businesses)}")
            print("="*50)
            
        except Exception as e:
            print(f"Error during scraping: {e}")
            import traceback
            traceback.print_exc()
            
        finally:
            self.close()
    
    def close(self):
        """Close the browser driver"""
        if hasattr(self, 'driver'):
            self.driver.quit()

if __name__ == "__main__":
    scraper = KentMainPageScraper(headless=True)
    scraper.run()