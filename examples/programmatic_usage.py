#!/usr/bin/env python3
"""Examples of using the batch scraper programmatically.

This file demonstrates how to use the BatchScraper class directly
in your Python code for custom workflows.
"""

import asyncio
from datetime import datetime
from pathlib import Path

# Import the batch scraper
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from batch_scrape import BatchScraper


async def example_1_basic_usage():
    """Basic batch scraping example."""
    print("\n" + "="*60)
    print("Example 1: Basic Usage")
    print("="*60)

    scraper = BatchScraper(
        areas=['santa-teresa', 'floresta', 'centro'],
        config_path='config.yaml',
        sequential=False  # Parallel processing
    )

    results = await scraper.run()

    # Access results
    for area, result in results.items():
        print(f"\n{area}: {len(result.ads)} ads scraped")


async def example_2_custom_config():
    """Using custom configuration and overrides."""
    print("\n" + "="*60)
    print("Example 2: Custom Configuration")
    print("="*60)

    scraper = BatchScraper(
        areas=['santa-teresa', 'floresta'],
        config_path='config.yaml',
        output_dir='results/custom_run',
        sequential=True,  # Sequential processing
        headless=True,    # Override headless mode
        max_pages=5,      # Override max pages
        max_ads=50        # Override max ads
    )

    results = await scraper.run()
    print(f"\nTotal ads scraped: {sum(len(r.ads) for r in results.values())}")


async def example_3_process_results():
    """Scrape and immediately process results."""
    print("\n" + "="*60)
    print("Example 3: Process Results")
    print("="*60)

    scraper = BatchScraper(
        areas=['santa-teresa', 'floresta'],
        config_path='config.yaml',
        max_pages=2,
        max_ads=20
    )

    results = await scraper.run()

    # Process results immediately
    print("\n=== ANALYSIS ===")

    for area, result in results.items():
        print(f"\n{area.upper()}:")

        # Calculate average price
        prices = [ad.price for ad in result.ads if ad.price]
        if prices:
            avg_price = sum(prices) / len(prices)
            print(f"  Average Price: R$ {avg_price:,.2f}")
            print(f"  Price Range: R$ {min(prices):,} - R$ {max(prices):,}")

        # Count by bedrooms
        bedrooms_count = {}
        for ad in result.ads:
            if ad.bedrooms:
                bedrooms_count[ad.bedrooms] = bedrooms_count.get(ad.bedrooms, 0) + 1

        if bedrooms_count:
            print(f"  By Bedrooms:")
            for rooms, count in sorted(bedrooms_count.items()):
                print(f"    {rooms} bedroom(s): {count} ads")


async def example_4_error_handling():
    """Handling errors and partial results."""
    print("\n" + "="*60)
    print("Example 4: Error Handling")
    print("="*60)

    scraper = BatchScraper(
        areas=['santa-teresa', 'invalid-area', 'floresta'],
        config_path='config.yaml',
        sequential=True,
        max_pages=1
    )

    try:
        results = await scraper.run()

        # Check which areas succeeded
        print(f"\nSuccessful areas: {list(results.keys())}")
        print(f"Failed areas: {list(scraper.errors.keys())}")

        # Process only successful results
        for area, result in results.items():
            print(f"  {area}: {len(result.ads)} ads")

    except Exception as e:
        print(f"Batch scraping failed: {e}")


async def example_5_conditional_scraping():
    """Scrape areas conditionally based on criteria."""
    print("\n" + "="*60)
    print("Example 5: Conditional Scraping")
    print("="*60)

    # Define area priorities
    high_priority = ['savassi', 'lourdes', 'belvedere']
    medium_priority = ['santa-teresa', 'floresta', 'centro']

    # Scrape high priority areas first with more depth
    print("Scraping HIGH priority areas...")
    high_scraper = BatchScraper(
        areas=high_priority,
        config_path='config.yaml',
        output_dir='results/priority_high',
        sequential=True,
        max_pages=10,
        max_ads=100
    )
    high_results = await high_scraper.run()

    # Then scrape medium priority with less depth
    print("\nScraping MEDIUM priority areas...")
    medium_scraper = BatchScraper(
        areas=medium_priority,
        config_path='config.yaml',
        output_dir='results/priority_medium',
        sequential=True,
        max_pages=5,
        max_ads=50
    )
    medium_results = await medium_scraper.run()

    # Combine results
    all_results = {**high_results, **medium_results}
    print(f"\nTotal areas scraped: {len(all_results)}")
    print(f"Total ads: {sum(len(r.ads) for r in all_results.values())}")


async def example_6_data_export():
    """Export results in custom format."""
    print("\n" + "="*60)
    print("Example 6: Custom Data Export")
    print("="*60)

    scraper = BatchScraper(
        areas=['santa-teresa', 'floresta'],
        config_path='config.yaml',
        max_pages=2,
        max_ads=20
    )

    results = await scraper.run()

    # Export to custom CSV format
    import csv
    output_file = 'results/custom_export.csv'

    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Area', 'Title', 'Price', 'Bedrooms', 'Area_m2',
            'Location', 'URL'
        ])

        for area, result in results.items():
            for ad in result.ads:
                writer.writerow([
                    area,
                    ad.title[:50],
                    ad.price or 0,
                    ad.bedrooms or 0,
                    ad.area_m2 or 0,
                    ad.location_raw,
                    ad.url
                ])

    print(f"Custom export saved to: {output_file}")


async def example_7_time_based_scraping():
    """Scrape areas at different times for comparison."""
    print("\n" + "="*60)
    print("Example 7: Time-Based Scraping")
    print("="*60)

    areas = ['santa-teresa', 'floresta']
    timestamp = datetime.now().strftime('%Y%m%d_%H%M')

    scraper = BatchScraper(
        areas=areas,
        config_path='config.yaml',
        output_dir=f'results/timeseries/{timestamp}',
        max_pages=3,
        max_ads=30
    )

    results = await scraper.run()

    print(f"\nSnapshot taken at: {timestamp}")
    print("Run this script multiple times to build a time series!")


async def example_8_filter_results():
    """Scrape and filter results based on criteria."""
    print("\n" + "="*60)
    print("Example 8: Filter Results")
    print("="*60)

    scraper = BatchScraper(
        areas=['santa-teresa', 'floresta', 'centro'],
        config_path='config.yaml',
        max_pages=3
    )

    results = await scraper.run()

    # Filter: apartments with 2+ bedrooms under R$ 2500
    print("\n=== FILTERED RESULTS ===")
    print("Criteria: 2+ bedrooms, price < R$ 2,500")

    filtered_count = 0
    for area, result in results.items():
        area_matches = [
            ad for ad in result.ads
            if ad.bedrooms and ad.bedrooms >= 2
            and ad.price and ad.price <= 2500
        ]

        if area_matches:
            print(f"\n{area.upper()}: {len(area_matches)} matches")
            for ad in area_matches[:3]:  # Show first 3
                print(f"  - {ad.title[:50]}: R$ {ad.price:,} | {ad.bedrooms} beds")
            filtered_count += len(area_matches)

    print(f"\nTotal matching ads: {filtered_count}")


# ============================================
# RUN EXAMPLES
# ============================================

async def main():
    """Run all examples (commented out, uncomment to run)."""

    # Example 1: Basic usage
    await example_1_basic_usage()

    # Example 2: Custom configuration
    # await example_2_custom_config()

    # Example 3: Process results immediately
    # await example_3_process_results()

    # Example 4: Error handling
    # await example_4_error_handling()

    # Example 5: Conditional scraping
    # await example_5_conditional_scraping()

    # Example 6: Custom data export
    # await example_6_data_export()

    # Example 7: Time-based scraping
    # await example_7_time_based_scraping()

    # Example 8: Filter results
    # await example_8_filter_results()


if __name__ == '__main__':
    # Run the examples
    asyncio.run(main())
