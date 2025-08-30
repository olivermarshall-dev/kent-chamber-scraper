from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

class KentDebugScraper:
    def __init__(self, headless=False):
        self.base_url = "https://www.kentinvictachamber.co.uk"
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
    
    def debug_single_business(self):
        """Debug a single business page to understand the HTML structure"""
        # Navigate to a specific business page
        test_url = "https://www.kentinvictachamber.co.uk/business-listings/sypro-financial-consultancy-limited/"
        print(f"Navigating to test business: {test_url}")
        self.driver.get(test_url)
        time.sleep(3)
        
        print("\n" + "="*60)
        print("DEBUGGING PHONE NUMBER EXTRACTION")
        print("="*60)
        
        # Try to find all phone links
        phone_links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href^="tel:"]')
        print(f"Found {len(phone_links)} phone links")
        
        for i, link in enumerate(phone_links):
            try:
                href = link.get_attribute('href')
                text = link.text.strip()
                parent_class = link.find_element(By.XPATH, '..').get_attribute('class')
                print(f"\nPhone Link {i+1}:")
                print(f"  href: {href}")
                print(f"  text: {text}")
                print(f"  parent class: {parent_class}")
            except Exception as e:
                print(f"  Error: {e}")
        
        # Try specific selector
        print("\nTrying ul.contact-details a[href^='tel:']:")
        try:
            phone_elem = self.driver.find_element(By.CSS_SELECTOR, 'ul.contact-details a[href^="tel:"]')
            print(f"  Found! href: {phone_elem.get_attribute('href')}")
            print(f"  text: {phone_elem.text}")
        except:
            print("  Not found with this selector")
        
        print("\n" + "="*60)
        print("DEBUGGING EMAIL EXTRACTION")
        print("="*60)
        
        # Try to find all email links
        email_links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href^="mailto:"]')
        print(f"Found {len(email_links)} email links")
        
        for i, link in enumerate(email_links):
            try:
                href = link.get_attribute('href')
                text = link.text.strip()
                parent_class = link.find_element(By.XPATH, '..').get_attribute('class')
                print(f"\nEmail Link {i+1}:")
                print(f"  href: {href}")
                print(f"  text: {text}")
                print(f"  parent class: {parent_class}")
            except Exception as e:
                print(f"  Error: {e}")
        
        # Try specific selector
        print("\nTrying ul.contact-details a[href^='mailto:']:")
        try:
            email_elem = self.driver.find_element(By.CSS_SELECTOR, 'ul.contact-details a[href^="mailto:"]')
            print(f"  Found! href: {email_elem.get_attribute('href')}")
            print(f"  text: {email_elem.text}")
        except:
            print("  Not found with this selector")
        
        print("\n" + "="*60)
        print("CHECKING PAGE STRUCTURE")
        print("="*60)
        
        # Check if contact-details list exists
        try:
            contact_list = self.driver.find_element(By.CSS_SELECTOR, 'ul.contact-details')
            print("Found ul.contact-details")
            print(f"  Inner HTML (first 500 chars): {contact_list.get_attribute('innerHTML')[:500]}")
        except:
            print("ul.contact-details not found")
        
        # Check for any list with contact info
        all_lists = self.driver.find_elements(By.TAG_NAME, 'ul')
        print(f"\nFound {len(all_lists)} <ul> elements on page")
        for i, ul in enumerate(all_lists):
            class_name = ul.get_attribute('class')
            if 'contact' in str(class_name).lower() or 'detail' in str(class_name).lower():
                print(f"  List {i+1} class: {class_name}")
    
    def close(self):
        """Close the browser driver"""
        if hasattr(self, 'driver'):
            self.driver.quit()

if __name__ == "__main__":
    scraper = KentDebugScraper(headless=True)
    try:
        scraper.debug_single_business()
    finally:
        scraper.close()