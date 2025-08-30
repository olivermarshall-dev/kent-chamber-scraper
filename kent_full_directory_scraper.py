from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import csv
import time
import re

class KentFullDirectoryScraper:
    def __init__(self, headless=True):
        self.base_url = "https://www.kentinvictachamber.co.uk"
        self.main_url = "https://www.kentinvictachamber.co.uk/find-a-business/"
        self.businesses = []
        self.scraped_urls = set()  # Track scraped businesses to avoid duplicates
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
    
    def navigate_to_alphabet_group(self, group_name):
        """Navigate to a specific alphabet group (A-C, D-F, etc.)"""
        print(f"\n{'='*60}")
        print(f"NAVIGATING TO ALPHABET GROUP: {group_name}")
        print(f"{'='*60}")
        
        # Go to main directory page
        self.driver.get(self.main_url)
        time.sleep(3)
        
        try:
            # Find the alphabet navigation links
            alphabet_links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="?&dir="]')
            
            for link in alphabet_links:
                if group_name in link.text:
                    print(f"Clicking on {group_name} link...")
                    link.click()
                    time.sleep(3)
                    return True
                    
            # If we can't find the link, try direct URL navigation
            if group_name == "A-C":
                # Already on A-C by default
                return True
            elif group_name == "D-F":
                self.driver.get(f"{self.main_url}?&dir=2")
            elif group_name == "G-I":
                self.driver.get(f"{self.main_url}?&dir=3")
            elif group_name == "J-L":
                self.driver.get(f"{self.main_url}?&dir=4")
            elif group_name == "M-O":
                self.driver.get(f"{self.main_url}?&dir=5")
            elif group_name == "P-R":
                self.driver.get(f"{self.main_url}?&dir=6")
            elif group_name == "S-U":
                self.driver.get(f"{self.main_url}?&dir=7")
            elif group_name == "V-Z":
                self.driver.get(f"{self.main_url}?&dir=8")
            
            time.sleep(3)
            return True
            
        except Exception as e:
            print(f"Error navigating to {group_name}: {e}")
            return False
    
    def get_categories_for_current_group(self):
        """Get all category links from the current alphabet group"""
        categories = []
        
        try:
            # Find all category links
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
            
            print(f"Found {len(categories)} categories in current group")
            return categories
            
        except Exception as e:
            print(f"Error getting categories: {e}")
            return []
    
    def scrape_category_page(self, category_url, category_name):
        """Scrape all businesses from a category page"""
        print(f"\nProcessing category: {category_name}")
        
        self.driver.get(category_url)
        time.sleep(3)
        
        business_links = []
        
        try:
            # Check if we can access the page
            if "403" in self.driver.title or "Forbidden" in self.driver.page_source:
                print(f"  ✗ Access forbidden for {category_name}")
                return []
            
            # Find all business listing links on the category page
            listing_elements = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/business-listings/"]')
            
            for element in listing_elements:
                try:
                    href = element.get_attribute('href')
                    text = element.text.strip()
                    
                    if href and '/business-listings/' in href and text:
                        # Skip if we've already scraped this business
                        if href not in self.scraped_urls:
                            business_links.append({
                                'name': text,
                                'url': href
                            })
                except:
                    continue
            
            print(f"  Found {len(business_links)} new businesses in {category_name}")
            
        except Exception as e:
            print(f"  Error scraping category {category_name}: {e}")
        
        return business_links
    
    def scrape_business_details(self, business_url, business_name):
        """Scrape individual business details"""
        try:
            self.driver.get(business_url)
            time.sleep(2)
            
            # Mark this URL as scraped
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
    
    def save_to_csv(self, filename='kent_full_directory.csv'):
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
    
    def run(self):
        """Main scraping function for entire A-Z directory"""
        try:
            print("="*60)
            print("Kent Chamber of Commerce FULL A-Z Directory Scraper")
            print("Running in headless mode...")
            print("="*60)
            
            # Define all alphabet groups
            alphabet_groups = [
                "A-C",  # Default page
                "D-F",
                "G-I", 
                "J-L",
                "M-O",
                "P-R",
                "S-U",
                "V-Z"
            ]
            
            total_categories_processed = 0
            
            # Process each alphabet group
            for group in alphabet_groups:
                # Navigate to the alphabet group
                if group == "A-C":
                    # A-C is the default page
                    self.driver.get(self.main_url)
                    time.sleep(3)
                else:
                    # Navigate to other groups
                    if not self.navigate_to_alphabet_group(group):
                        print(f"Failed to navigate to {group}, skipping...")
                        continue
                
                # Get all categories in this group
                categories = self.get_categories_for_current_group()
                
                if not categories:
                    print(f"No categories found in {group}")
                    continue
                
                print(f"\nProcessing {len(categories)} categories in {group}")
                
                # Process each category
                for category in categories:
                    business_links = self.scrape_category_page(category['url'], category['name'])
                    
                    if business_links:
                        print(f"  Scraping individual business details...")
                        for j, business in enumerate(business_links, 1):
                            print(f"    [{j}/{len(business_links)}] {business['name']}")
                            
                            details = self.scrape_business_details(business['url'], business['name'])
                            if details:
                                self.businesses.append(details)
                            
                            time.sleep(0.5)  # Be polite to the server
                    
                    total_categories_processed += 1
                    time.sleep(1)  # Pause between categories
                
                print(f"\nCompleted {group}: {len(self.businesses)} total businesses so far")
            
            # Save to CSV
            self.save_to_csv()
            
            # Print summary
            print("\n" + "="*60)
            print("SCRAPING COMPLETE")
            print(f"Total alphabet groups processed: {len(alphabet_groups)}")
            print(f"Total categories processed: {total_categories_processed}")
            print(f"Total unique businesses scraped: {len(self.businesses)}")
            print("="*60)
            
        except Exception as e:
            print(f"\nError during scraping: {e}")
            import traceback
            traceback.print_exc()
            
            # Save what we have so far
            if self.businesses:
                print("\nSaving partial results...")
                self.save_to_csv('kent_partial_directory.csv')
            
        finally:
            self.close()
    
    def close(self):
        """Close the browser driver"""
        if hasattr(self, 'driver'):
            self.driver.quit()

if __name__ == "__main__":
    print("Starting full A-Z directory scrape...")
    print("This may take 30-60 minutes to complete.")
    print("The scraper will save progress to 'kent_full_directory.csv'")
    print("-" * 60)
    
    scraper = KentFullDirectoryScraper(headless=True)
    scraper.run()