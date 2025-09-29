"""
Simple Amazon Scraper Example

This script shows how to use the Amazon scraper in a simple way.
"""

from amazon_scraper import AmazonScraper


def main():
    """Main example function."""
    print("🛒 Amazon Product Scraper")
    print("=" * 40)
    
    # Example 1: Scrape laptops
    print("\n1. Scraping laptops...")
    with AmazonScraper(category="laptops", headless=True) as scraper:
        data = scraper.scrape(max_pages=2)
        
        if data:
            print(f"✅ Found {len(data)} laptops")
            
            # Show first 3 products
            print("\nFirst 3 products:")
            for i, product in enumerate(data[:3], 1):
                print(f"{i}. {product['title'][:50]}...")
                print(f"   Price: ₹{product['price']} | Rating: {product['rating']}")
                print()
            
            # Save data
            scraper.save_csv("laptops.csv")
            scraper.save_json("laptops.json")
            print("✅ Data saved to output/ folder")
        else:
            print("❌ No data found")
    
    # Example 2: Scrape mobiles
    print("\n2. Scraping mobiles...")
    with AmazonScraper(category="mobiles", headless=True) as scraper:
        data = scraper.scrape(max_pages=1)
        
        if data:
            print(f"✅ Found {len(data)} mobiles")
            scraper.save_csv("mobiles.csv")
            print("✅ Mobile data saved")
        else:
            print("❌ No mobile data found")
    
    print("\n🎉 Scraping completed!")
    print("Check the 'output/' folder for your data files.")


if __name__ == "__main__":
    main()
