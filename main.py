#!/usr/bin/env python3
"""Main entry point for OLX Brazil Property Scraper.

Usage:
    python main.py                    # Run with default config.yaml
    python main.py --config path.yaml # Run with custom config
    python main.py --url "https://..." # Override start URL
    python main.py --area "santa-teresa" # Change neighborhood (last URL segment)
    python main.py --headless false   # Run with visible browser
"""

import argparse
import asyncio
import re
import sys
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import yaml

from src.stealth_scraper import StealthScraper, run_stealth_scraper
from src.models import ScraperConfig, FilterConfig


def modify_url_area(url: str, new_area: str) -> str:
    """Modify the area (last path segment) in an OLX URL.

    Args:
        url: Original OLX URL
        new_area: New area/neighborhood name (will be slugified)

    Returns:
        Modified URL with new area
    """
    # Slugify the area name (lowercase, replace spaces with hyphens)
    area_slug = new_area.lower().strip()
    area_slug = re.sub(r'\s+', '-', area_slug)
    area_slug = re.sub(r'[^a-z0-9-]', '', area_slug)

    parsed = urlparse(url)
    path_parts = parsed.path.rstrip('/').split('/')

    # Replace the last path segment (the area)
    if path_parts:
        path_parts[-1] = area_slug

    new_path = '/'.join(path_parts)
    new_url = urlunparse((
        parsed.scheme,
        parsed.netloc,
        new_path,
        parsed.params,
        parsed.query,
        parsed.fragment
    ))

    return new_url


def load_config(config_path: str = 'config.yaml') -> tuple[ScraperConfig, FilterConfig]:
    """Load configuration from YAML file.

    Args:
        config_path: Path to configuration file

    Returns:
        Tuple of (ScraperConfig, FilterConfig)
    """
    with open(config_path, 'r', encoding='utf-8') as f:
        config_data = yaml.safe_load(f)

    # Build ScraperConfig
    scraper_section = config_data.get('scraper', {})
    output_section = config_data.get('output', {})

    scraper_config = ScraperConfig(
        headless=scraper_section.get('headless', True),
        timeout=scraper_section.get('timeout', 30000),
        user_agent=scraper_section.get('user_agent'),
        start_url=scraper_section.get('start_url', ''),
        max_pages=scraper_section.get('max_pages', 10),
        max_ads=scraper_section.get('max_ads', 100),
        delay_between_pages=scraper_section.get('delay_between_pages', 2.0),
        delay_between_ads=scraper_section.get('delay_between_ads', 1.5),
        output_format=output_section.get('format', 'json'),
        output_directory=output_section.get('directory', './output'),
        extract_full_details=scraper_section.get('extract_full_details', True),
    )

    # Build FilterConfig
    filters_section = config_data.get('filters', {})
    filter_config = FilterConfig(
        tipo_imovel=filters_section.get('tipo_imovel', []),
        subtipo_imovel=filters_section.get('subtipo_imovel', []),
        preco_min=filters_section.get('preco_min'),
        preco_max=filters_section.get('preco_max'),
        condominio_min=filters_section.get('condominio_min'),
        condominio_max=filters_section.get('condominio_max'),
        iptu_min=filters_section.get('iptu_min'),
        iptu_max=filters_section.get('iptu_max'),
        quartos=filters_section.get('quartos', []),
        banheiros=filters_section.get('banheiros', []),
        vagas=filters_section.get('vagas', []),
        area_min=filters_section.get('area_min'),
        area_max=filters_section.get('area_max'),
        detalhes_imovel=filters_section.get('detalhes_imovel', []),
        detalhes_condominio=filters_section.get('detalhes_condominio', []),
        tipo_anunciante=filters_section.get('tipo_anunciante'),
        ordenar_por=filters_section.get('ordenar_por'),
    )

    return scraper_config, filter_config


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='OLX Brazil Property Scraper',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py
  python main.py --config my_config.yaml
  python main.py --url "https://www.olx.com.br/imoveis/venda/casas"
  python main.py --headless false --max-pages 5
        """
    )

    parser.add_argument(
        '--config', '-c',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )

    parser.add_argument(
        '--url', '-u',
        help='Override start URL from config'
    )

    parser.add_argument(
        '--headless',
        choices=['true', 'false'],
        help='Run browser in headless mode'
    )

    parser.add_argument(
        '--max-pages', '-m',
        type=int,
        help='Maximum number of pages to scrape'
    )

    parser.add_argument(
        '--output', '-o',
        help='Output file path'
    )

    parser.add_argument(
        '--format', '-f',
        choices=['json', 'csv'],
        help='Output format'
    )

    parser.add_argument(
        '--area', '-a',
        help='Change the area/neighborhood (last URL path segment). Example: --area "santa-teresa"'
    )

    return parser.parse_args()


async def main() -> int:
    """Main entry point."""
    args = parse_args()

    # Check config file exists
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"Error: Config file not found: {config_path}")
        print("Create a config.yaml file or specify path with --config")
        return 1

    # Load configuration
    print(f"Loading configuration from: {config_path}")
    scraper_config, filter_config = load_config(str(config_path))

    # Apply command line overrides
    if args.url:
        scraper_config.start_url = args.url
    if args.area:
        # Modify the area (last path segment) in the URL
        scraper_config.start_url = modify_url_area(scraper_config.start_url, args.area)
    if args.headless:
        scraper_config.headless = args.headless == 'true'
    if args.max_pages:
        scraper_config.max_pages = args.max_pages
    if args.format:
        scraper_config.output_format = args.format

    # Validate configuration
    if not scraper_config.start_url:
        print("Error: No start URL configured")
        print("Set 'start_url' in config.yaml or use --url argument")
        return 1

    # Print configuration summary
    print("\n" + "=" * 50)
    print("OLX Brazil Property Scraper")
    print("=" * 50)
    print(f"Start URL: {scraper_config.start_url}")
    print(f"Max Pages: {scraper_config.max_pages}")
    print(f"Headless: {scraper_config.headless}")
    print(f"Output Format: {scraper_config.output_format}")
    if filter_config.preco_max:
        print(f"Max Price: R$ {filter_config.preco_max:,}")
    if filter_config.quartos:
        print(f"Bedrooms: {filter_config.quartos}")
    if filter_config.detalhes_imovel:
        print(f"Details: {filter_config.detalhes_imovel}")
    print("=" * 50 + "\n")

    # Run stealth scraper
    scraper = StealthScraper(scraper_config)

    try:
        print("Starting stealth browser...")
        await scraper.start()

        print(f"Navigating to: {scraper_config.start_url}")
        success = await scraper.navigate_to_listing()
        if not success:
            print("Failed to load listing page")
            return 1

        print("Starting stealth scrape...")
        results = await scraper.scrape_all_pages(filters=filter_config)

        # Print summary
        print("\n" + "=" * 50)
        print("Scraping Complete!")
        print("=" * 50)
        print(f"Breadcrumb: {' > '.join(results.breadcrumb)}")
        print(f"Total Results Found: {results.total_results}")
        print(f"Pages Scraped: {results.pages_scraped}")
        print(f"Ads Extracted: {len(results.ads)}")

        # Show sample ad info
        if results.ads:
            print("\nSample Ads:")
            for ad in results.ads[:3]:
                print(f"  - {ad.title[:50]}... | {ad.price_formatted} | {ad.location_raw}")

        # Export results
        output_path = args.output
        export_path = await scraper.export_results(results, output_path)
        print(f"\nResults saved to: {export_path}")

        return 0

    except KeyboardInterrupt:
        print("\nScraping interrupted by user")
        return 130

    except Exception as e:
        print(f"\nError during scraping: {e}")
        import traceback
        traceback.print_exc()
        return 1

    finally:
        print("\nClosing browser...")
        await scraper.close()


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
