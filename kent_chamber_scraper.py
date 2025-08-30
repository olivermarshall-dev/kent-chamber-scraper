import requests
from bs4 import BeautifulSoup
import csv
import time
from urllib.parse import urljoin
import re

class KentChamberScraper:
    def __init__(self):
        self.base_url = "https://www.kentinvictachamber.co.uk"
        self.main_url = "https://www.kentinvictachamber.co.uk/find-a-business/"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.businesses = []
        
    def get_page(self, url):
        """Fetch a page and return BeautifulSoup object"""
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return BeautifulSoup(response.content, 'html.parser')
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def get_business_categories(self):
        """Get all business category links from A-C"""
        soup = self.get_page(self.main_url)
        if not soup:
            return []
        
        categories = []
        # Find all category links - looking for A, B, C categories
        category_links = soup.find_all('a', href=re.compile(r'/business-types/'))
        
        for link in category_links:
            category_name = link.text.strip()
            # Filter to only get categories starting with A, B, or C
            if category_name and category_name[0].upper() in ['A', 'B', 'C']:
                category_url = urljoin(self.base_url, link['href'])
                categories.append({
                    'name': category_name,
                    'url': category_url
                })
                print(f"Found category: {category_name}")
        
        return categories
    
    def get_businesses_from_category(self, category_url):
        """Get all business links from a category page"""
        soup = self.get_page(category_url)
        if not soup:
            return []
        
        business_links = []
        # Find all business listing links
        listings = soup.find_all('a', href=re.compile(r'/business-listings/'))
        
        for listing in listings:
            # Skip if it's just an icon or empty link
            if listing.text.strip():
                business_url = urljoin(self.base_url, listing['href'])
                if business_url not in [b['url'] for b in business_links]:
                    business_links.append({
                        'name': listing.text.strip(),
                        'url': business_url
                    })
        
        return business_links
    
    def scrape_business_details(self, business_url):
        """Scrape individual business details"""
        soup = self.get_page(business_url)
        if not soup:
            return None
        
        business_data = {
            'Company Name': '',
            'Address': '',
            'Phone': '',
            'Email': '',
            'Website': ''
        }
        
        # Get company name from h2 or title
        name_elem = soup.find('h2')
        if name_elem:
            business_data['Company Name'] = name_elem.text.strip()
        else:
            # Try to get from page title or h1
            title_elem = soup.find('h1')
            if title_elem:
                business_data['Company Name'] = title_elem.text.strip()
        
        # Get address
        location_div = soup.find('div', class_='location')
        if location_div:
            # Remove the icon text and clean up
            address_text = location_div.text.strip()
            # Remove any icon characters
            address_text = re.sub(r'^\s*[^\w\s]+\s*', '', address_text)
            business_data['Address'] = address_text.strip()
        
        # Get contact details
        contact_list = soup.find('ul', class_='contact-details')
        if contact_list:
            # Get phone
            phone_link = contact_list.find('a', href=re.compile(r'^tel:'))
            if phone_link:
                phone_text = phone_link.text.strip()
                # Remove icon characters
                phone_text = re.sub(r'^\s*[^\d\s+()-]+\s*', '', phone_text)
                business_data['Phone'] = phone_text.strip()
            
            # Get email
            email_link = contact_list.find('a', href=re.compile(r'^mailto:'))
            if email_link:
                email_text = email_link.text.strip()
                # Remove icon characters
                email_text = re.sub(r'^\s*[^\w@\s.-]+\s*', '', email_text)
                business_data['Email'] = email_text.strip()
        
        # Get website
        website_div = soup.find('div', class_='website')
        if website_div:
            website_link = website_div.find('a')
            if website_link and 'href' in website_link.attrs:
                business_data['Website'] = website_link['href']
        
        return business_data
    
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
        print("Starting Kent Chamber of Commerce scraper...")
        print("Getting business categories (A-C)...")
        
        categories = self.get_business_categories()
        
        if not categories:
            print("No categories found. Trying alternative approach...")
            # Alternative: directly access known category URLs
            categories = [
                {'name': 'Accounting', 'url': 'https://www.kentinvictachamber.co.uk/business-types/accounting'},
                {'name': 'Advice', 'url': 'https://www.kentinvictachamber.co.uk/business-types/advice'},
                {'name': 'Agriculture', 'url': 'https://www.kentinvictachamber.co.uk/business-types/agriculture'},
                {'name': 'Automotive', 'url': 'https://www.kentinvictachamber.co.uk/business-types/automotive'},
                {'name': 'Banking', 'url': 'https://www.kentinvictachamber.co.uk/business-types/banking'},
                {'name': 'Building', 'url': 'https://www.kentinvictachamber.co.uk/business-types/building'},
                {'name': 'Business Services', 'url': 'https://www.kentinvictachamber.co.uk/business-types/business-services'},
                {'name': 'Charity', 'url': 'https://www.kentinvictachamber.co.uk/business-types/charity'},
                {'name': 'Cleaning', 'url': 'https://www.kentinvictachamber.co.uk/business-types/cleaning'},
                {'name': 'Communications', 'url': 'https://www.kentinvictachamber.co.uk/business-types/communications'},
                {'name': 'Computing', 'url': 'https://www.kentinvictachamber.co.uk/business-types/computing'},
                {'name': 'Construction', 'url': 'https://www.kentinvictachamber.co.uk/business-types/construction'},
            ]
        
        for category in categories:
            print(f"\nProcessing category: {category['name']}")
            
            # Get all businesses in this category
            businesses = self.get_businesses_from_category(category['url'])
            print(f"Found {len(businesses)} businesses in {category['name']}")
            
            # Scrape each business
            for i, business in enumerate(businesses, 1):
                print(f"  Scraping {i}/{len(businesses)}: {business['name']}")
                
                details = self.scrape_business_details(business['url'])
                if details:
                    self.businesses.append(details)
                
                # Be polite to the server
                time.sleep(0.5)
            
            # Small delay between categories
            time.sleep(1)
        
        # Save to CSV
        self.save_to_csv()
        print(f"\nScraping complete! Total businesses scraped: {len(self.businesses)}")

if __name__ == "__main__":
    scraper = KentChamberScraper()
    scraper.run()