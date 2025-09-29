import logging
import time
import json
import csv
import os
import subprocess
import platform
from typing import Dict, List, Optional, Any
from urllib.parse import urljoin
import re

from selenium import webdriver  # type: ignore
from selenium.webdriver.common.by import By  # type: ignore
from selenium.webdriver.support.ui import WebDriverWait  # type: ignore
from selenium.webdriver.support import expected_conditions as EC  # type: ignore
from selenium.webdriver.chrome.service import Service  # type: ignore
from selenium.webdriver.chrome.options import Options  # type: ignore
from selenium.common.exceptions import TimeoutException, NoSuchElementException  # type: ignore
from webdriver_manager.chrome import ChromeDriverManager  # type: ignore
from bs4 import BeautifulSoup  # type: ignore


class AmazonScraper:
    """
    Simple Amazon product scraper.
    
    Usage:
        with AmazonScraper(category="laptops") as scraper:
            data = scraper.scrape(max_pages=2)
            scraper.save_csv("laptops.csv")
    """
    
    def __init__(self, category: str = "laptops", headless: bool = False):
        """
        Initialize the scraper.
        
        Args:
            category: Product category to scrape
            headless: Run browser in headless mode
        """
        self.category = category
        self.headless = headless
        self.driver = None
        self.wait = None
        self.data = []
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Initialize WebDriver
        self._setup_driver()
    
    def _get_chrome_version(self) -> str:
        """Get Chrome browser version."""
        try:
            if platform.system() == "Windows":
                # Try different registry paths for Chrome
                import winreg
                try:
                    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon")
                    version, _ = winreg.QueryValueEx(key, "version")
                    winreg.CloseKey(key)
                    return version
                except:
                    try:
                        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"Software\Google\Chrome\BLBeacon")
                        version, _ = winreg.QueryValueEx(key, "version")
                        winreg.CloseKey(key)
                        return version
                    except:
                        pass
                
                # Fallback: try to run chrome --version
                try:
                    result = subprocess.run(['chrome', '--version'], capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        return result.stdout.strip().split()[-1]
                except:
                    pass
                    
                # Another fallback
                try:
                    result = subprocess.run(['chrome.exe', '--version'], capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        return result.stdout.strip().split()[-1]
                except:
                    pass
            
            # Generic fallback
            result = subprocess.run(['google-chrome', '--version'], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                return result.stdout.strip().split()[-1]
                
        except Exception as e:
            self.logger.warning(f"Could not determine Chrome version: {str(e)}")
        
        return "120.0.0.0"  # Default fallback version
    
    def _setup_driver(self):
        """Setup Chrome WebDriver."""
        try:
            chrome_options = Options()
            
            if self.headless:
                chrome_options.add_argument("--headless")
            
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-logging")
            chrome_options.add_argument("--disable-web-security")
            chrome_options.add_argument("--allow-running-insecure-content")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            
            # Try to use the local chromedriver first
            local_driver_path = os.path.join(os.getcwd(), "chromedriver-win32", "chromedriver.exe")
            if os.path.exists(local_driver_path):
                self.logger.info("Using local ChromeDriver")
                service = Service(local_driver_path)
            else:
                # Fallback to ChromeDriverManager with version detection
                self.logger.info("Downloading ChromeDriver via WebDriver Manager")
                try:
                    chrome_version = self._get_chrome_version()
                    self.logger.info(f"Detected Chrome version: {chrome_version}")
                    service = Service(ChromeDriverManager(version=chrome_version).install())
                except Exception as e:
                    self.logger.warning(f"Version-specific ChromeDriver failed: {str(e)}")
                    self.logger.info("Trying with latest ChromeDriver")
                    service = Service(ChromeDriverManager().install())
            
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, 10)
            
            self.logger.info("WebDriver initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize WebDriver: {str(e)}")
            # Try alternative approach
            try:
                self.logger.info("Trying alternative ChromeDriver setup...")
                chrome_options = Options()
                
                if self.headless:
                    chrome_options.add_argument("--headless")
                
                chrome_options.add_argument("--no-sandbox")
                chrome_options.add_argument("--disable-dev-shm-usage")
                chrome_options.add_argument("--disable-gpu")
                chrome_options.add_argument("--window-size=1920,1080")
                chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
                
                # Try without explicit service
                self.driver = webdriver.Chrome(options=chrome_options)
                self.wait = WebDriverWait(self.driver, 10)
                
                self.logger.info("WebDriver initialized successfully with alternative method")
                
            except Exception as e2:
                self.logger.error(f"Alternative WebDriver setup also failed: {str(e2)}")
                raise Exception(f"Could not initialize WebDriver. Original error: {str(e)}, Alternative error: {str(e2)}")
    
    def load_page(self, page: int = 1) -> bool:
        """
        Load Amazon search page.
        
        Args:
            page: Page number to load
            
        Returns:
            True if page loaded successfully
        """
        try:
            # Construct URL
            if page == 1:
                url = f"https://www.amazon.in/s?k={self.category}&ref=sr_pg_1"
            else:
                url = f"https://www.amazon.in/s?k={self.category}&page={page}&ref=sr_pg_{page}"
            
            self.logger.info(f"Loading page: {url}")
            self.driver.get(url)
            
            # Wait for products to load - try multiple selectors
            product_selectors = [
                "[data-component-type='s-search-result']",
                "[data-asin]",
                ".s-result-item",
                "[data-cy='search-result']"
            ]
            
            products_loaded = False
            for selector in product_selectors:
                try:
                    self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                    products_loaded = True
                    break
                except TimeoutException:
                    continue
            
            if not products_loaded:
                self.logger.warning("No product containers found with any selector")
            
            time.sleep(3)  # Give more time for dynamic content to load
            
            return True
            
        except TimeoutException:
            self.logger.error("Timeout waiting for page to load")
            return False
        except Exception as e:
            self.logger.error(f"Failed to load page: {str(e)}")
            return False
    
    def scrape_page(self) -> List[Dict[str, Any]]:
        """
        Scrape products from current page.
        
        Returns:
            List of product dictionaries
        """
        try:
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Try multiple selectors for product containers
            product_containers = []
            container_selectors = [
                {'data-component-type': 's-search-result'},
                {'data-asin': True},
                {'class': 's-result-item'},
                {'data-cy': 'search-result'}
            ]
            
            for selector in container_selectors:
                products = soup.find_all('div', selector)
                if products:
                    product_containers = products
                    self.logger.info(f"Found {len(products)} products using selector: {selector}")
                    break
            
            if not product_containers:
                # Fallback: look for any div with data-asin attribute
                product_containers = soup.find_all('div', {'data-asin': True})
                self.logger.info(f"Fallback: Found {len(product_containers)} products using data-asin")
            
            page_data = []
            
            for product in product_containers:
                try:
                    product_data = self._extract_product(product)
                    if product_data:
                        page_data.append(product_data)
                except Exception as e:
                    self.logger.warning(f"Failed to extract product: {str(e)}")
                    continue
            
            self.logger.info(f"Scraped {len(page_data)} products from current page")
            return page_data
            
        except Exception as e:
            self.logger.error(f"Failed to scrape page: {str(e)}")
            return []
    
    def _extract_product(self, product_element) -> Optional[Dict[str, Any]]:
        """Extract product data from HTML element."""
        try:
            # Title - try multiple selectors
            title = "N/A"
            title_selectors = [
                'h2 a span',
                'h2 span',
                'h2',
                '.a-size-mini a span',
                '.a-size-base-plus a span',
                '[data-cy="title-recipe-title"] span',
                '.s-title-instructions-style span'
            ]
            
            for selector in title_selectors:
                title_elem = product_element.select_one(selector)
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    if title and title != "N/A":
                        break
            
            # Price - try multiple selectors
            price = "N/A"
            price_selectors = [
                '.a-price-whole',
                '.a-price .a-offscreen',
                '.a-price-range .a-offscreen',
                '.a-price-symbol + .a-price-whole',
                '[data-a-color="price"] .a-offscreen',
                '.a-price .a-price-whole'
            ]
            
            for selector in price_selectors:
                price_elem = product_element.select_one(selector)
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    if price_text and price_text != "N/A":
                        price = price_text
                        break
            
            # Rating - try multiple selectors
            rating = "N/A"
            rating_selectors = [
                '.a-icon-alt',
                '.a-icon-star-small .a-icon-alt',
                '[data-cy="review-star-rating"] .a-icon-alt',
                '.a-icon-star-small span',
                '.a-icon-star span'
            ]
            
            for selector in rating_selectors:
                rating_elem = product_element.select_one(selector)
                if rating_elem:
                    rating_text = rating_elem.get_text(strip=True)
                    rating_match = re.search(r'(\d+\.?\d*)', rating_text)
                    if rating_match:
                        rating = rating_match.group(1)
                        break
            
            # Reviews - try multiple selectors
            reviews = "0"
            reviews_selectors = [
                'span[aria-label*="ratings"]',
                '.a-size-base[dir="auto"]',
                '[data-cy="review-star-rating"] + span',
                '.a-icon-star-small + span',
                'span:contains("ratings")',
                'span:contains("reviews")'
            ]
            
            for selector in reviews_selectors:
                reviews_elem = product_element.select_one(selector)
                if reviews_elem:
                    reviews_text = reviews_elem.get_text(strip=True)
                    reviews_match = re.search(r'([\d,]+)', reviews_text)
                    if reviews_match:
                        reviews = reviews_match.group(1).replace(',', '')
                        break
            
            # Availability
            availability = "In Stock"
            availability_selectors = [
                '.a-color-price',
                '.a-color-base',
                '.a-color-success',
                '[data-cy="availability"]',
                '.a-size-small .a-color-price'
            ]
            
            for selector in availability_selectors:
                availability_elem = product_element.select_one(selector)
                if availability_elem:
                    availability_text = availability_elem.get_text().lower()
                    if 'out of stock' in availability_text or 'unavailable' in availability_text:
                        availability = "Out of Stock"
                        break
            
            # URL - try multiple selectors
            url = ""
            url_selectors = [
                'h2 a',
                '.a-size-mini a',
                '.a-size-base-plus a',
                '[data-cy="title-recipe-title"] a',
                '.s-title-instructions-style a'
            ]
            
            for selector in url_selectors:
                url_elem = product_element.select_one(selector)
                if url_elem and url_elem.get('href'):
                    url = urljoin("https://www.amazon.in", url_elem['href'])
                    break
            
            # Only return if we have at least a title
            if title and title != "N/A":
                return {
                    'title': title,
                    'price': price,
                    'rating': rating,
                    'reviews': reviews,
                    'availability': availability,
                    'url': url
                }
            else:
                return None
            
        except Exception as e:
            self.logger.warning(f"Error extracting product: {str(e)}")
            return None
    
    def scrape(self, max_pages: int = 1) -> List[Dict[str, Any]]:
        """
        Scrape products from multiple pages.
        
        Args:
            max_pages: Maximum number of pages to scrape
            
        Returns:
            List of all scraped products
        """
        all_data = []
        
        for page in range(1, max_pages + 1):
            self.logger.info(f"Scraping page {page}")
            
            if self.load_page(page):
                page_data = self.scrape_page()
                all_data.extend(page_data)
            else:
                self.logger.warning(f"Failed to load page {page}")
                break
        
        self.data = all_data
        self.logger.info(f"Scraping completed. Total products: {len(all_data)}")
        return all_data
    
    def save_csv(self, filename: str = None) -> str:
        """
        Save scraped data to CSV file.
        
        Args:
            filename: Output filename
            
        Returns:
            Path to saved file
        """
        if not self.data:
            self.logger.warning("No data to save")
            return ""
        
        if not filename:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"amazon_{self.category}_{timestamp}.csv"
        
        os.makedirs('output', exist_ok=True)
        filepath = f"output/{filename}"
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = self.data[0].keys()
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.data)
            
            self.logger.info(f"Data saved to: {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"Failed to save CSV: {str(e)}")
            return ""
    
    def save_json(self, filename: str = None) -> str:
        """
        Save scraped data to JSON file.
        
        Args:
            filename: Output filename
            
        Returns:
            Path to saved file
        """
        if not self.data:
            self.logger.warning("No data to save")
            return ""
        
        if not filename:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"amazon_{self.category}_{timestamp}.json"
        
        os.makedirs('output', exist_ok=True)
        filepath = f"output/{filename}"
        
        try:
            with open(filepath, 'w', encoding='utf-8') as jsonfile:
                json.dump(self.data, jsonfile, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Data saved to: {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"Failed to save JSON: {str(e)}")
            return ""
    
    def close(self):
        """Close the WebDriver."""
        if self.driver:
            self.driver.quit()
            self.logger.info("WebDriver closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
