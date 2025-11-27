#!/usr/bin/env python3
"""Batch scraper for multiple OLX neighborhoods.

This wrapper script allows you to scrape multiple areas/neighborhoods at once,
with flexible configuration and consolidated results.

Usage:
    # Search multiple areas with default config
    python batch_scrape.py santa-teresa floresta centro

    # Custom config file
    python batch_scrape.py --config my_config.yaml santa-teresa floresta

    # Pass through main.py options
    python batch_scrape.py --max-pages 3 --headless true santa-teresa floresta centro

    # Sequential processing (one at a time)
    python batch_scrape.py --sequential santa-teresa floresta

    # Custom output directory
    python batch_scrape.py --output-dir results/batch_20250126 santa-teresa floresta
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from main import load_config, modify_url_area
from src.stealth_scraper import StealthScraper
from src.models import ScraperConfig, FilterConfig, ScrapedResult


class BatchScraper:
    """Batch scraper for multiple neighborhoods."""

    def __init__(
        self,
        areas: list[str],
        config_path: str = 'config.yaml',
        output_dir: Optional[str] = None,
        sequential: bool = False,
        **overrides
    ):
        """Initialize batch scraper.

        Args:
            areas: List of neighborhoods to scrape
            config_path: Path to base configuration file
            output_dir: Custom output directory (overrides config)
            sequential: Process areas sequentially instead of parallel
            **overrides: Additional config overrides (headless, max_pages, etc.)
        """
        self.areas = areas
        self.config_path = config_path
        self.sequential = sequential
        self.overrides = overrides

        # Load base configuration
        self.base_scraper_config, self.base_filter_config = load_config(config_path)

        # Apply overrides
        if output_dir:
            self.base_scraper_config.output_directory = output_dir
        if 'headless' in overrides:
            self.base_scraper_config.headless = overrides['headless']
        if 'max_pages' in overrides:
            self.base_scraper_config.max_pages = overrides['max_pages']
        if 'max_ads' in overrides:
            self.base_scraper_config.max_ads = overrides['max_ads']

        # Create output directory
        Path(self.base_scraper_config.output_directory).mkdir(parents=True, exist_ok=True)

        # Results tracking
        self.results: dict[str, ScrapedResult] = {}
        self.errors: dict[str, str] = {}

    async def scrape_area(self, area: str) -> tuple[str, Optional[ScrapedResult]]:
        """Scrape a single area.

        Args:
            area: Neighborhood/area name

        Returns:
            Tuple of (area, result or None)
        """
        print(f"\n{'='*60}")
        print(f"Starting scrape for area: {area}")
        print(f"{'='*60}")

        # Create area-specific config
        scraper_config = ScraperConfig(**self.base_scraper_config.model_dump())
        scraper_config.start_url = modify_url_area(
            self.base_scraper_config.start_url,
            area
        )

        scraper = StealthScraper(scraper_config)

        try:
            print(f"[{area}] Starting stealth browser...")
            await scraper.start()

            print(f"[{area}] Navigating to: {scraper_config.start_url}")
            success = await scraper.navigate_to_listing()
            if not success:
                self.errors[area] = "Failed to load listing page"
                return area, None

            print(f"[{area}] Starting stealth scrape...")
            results = await scraper.scrape_all_pages(filters=self.base_filter_config)

            # Export results
            output_path = await scraper.export_results(results)
            print(f"[{area}] Results saved to: {output_path}")

            return area, results

        except KeyboardInterrupt:
            print(f"\n[{area}] Scraping interrupted by user")
            self.errors[area] = "Interrupted by user"
            raise

        except Exception as e:
            print(f"\n[{area}] Error during scraping: {e}")
            self.errors[area] = str(e)
            import traceback
            traceback.print_exc()
            return area, None

        finally:
            print(f"[{area}] Closing browser...")
            await scraper.close()

    async def scrape_all_sequential(self) -> None:
        """Scrape all areas sequentially (one at a time)."""
        for area in self.areas:
            area_name, result = await self.scrape_area(area)
            if result:
                self.results[area_name] = result

    async def scrape_all_parallel(self) -> None:
        """Scrape all areas in parallel (concurrent browser sessions)."""
        tasks = [self.scrape_area(area) for area in self.areas]
        completed = await asyncio.gather(*tasks, return_exceptions=True)

        for item in completed:
            if isinstance(item, Exception):
                print(f"Task failed with exception: {item}")
            elif item:
                area_name, result = item
                if result:
                    self.results[area_name] = result

    async def run(self) -> dict[str, ScrapedResult]:
        """Run batch scraping.

        Returns:
            Dictionary mapping area name to ScrapedResult
        """
        print(f"\n{'='*60}")
        print(f"OLX BATCH SCRAPER")
        print(f"{'='*60}")
        print(f"Areas to scrape: {', '.join(self.areas)}")
        print(f"Total areas: {len(self.areas)}")
        print(f"Mode: {'Sequential' if self.sequential else 'Parallel'}")
        print(f"Config: {self.config_path}")
        print(f"Output: {self.base_scraper_config.output_directory}")
        print(f"{'='*60}\n")

        start_time = datetime.now()

        try:
            if self.sequential:
                await self.scrape_all_sequential()
            else:
                await self.scrape_all_parallel()

        except KeyboardInterrupt:
            print("\n\nBatch scraping interrupted by user")

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        # Print summary
        self.print_summary(duration)

        # Save consolidated summary
        self.save_consolidated_summary()

        return self.results

    def print_summary(self, duration: float) -> None:
        """Print batch scraping summary.

        Args:
            duration: Total scraping duration in seconds
        """
        print(f"\n{'='*60}")
        print(f"BATCH SCRAPING COMPLETE")
        print(f"{'='*60}")
        print(f"Duration: {duration:.1f} seconds ({duration/60:.1f} minutes)")
        print(f"Areas requested: {len(self.areas)}")
        print(f"Areas successful: {len(self.results)}")
        print(f"Areas failed: {len(self.errors)}")
        print(f"{'='*60}\n")

        # Per-area summary
        if self.results:
            print("Successful Areas:")
            print("-" * 60)
            for area, result in self.results.items():
                print(f"  {area:20s} | {len(result.ads):3d} ads | "
                      f"{result.pages_scraped} pages | {result.total_results} total")

        if self.errors:
            print("\nFailed Areas:")
            print("-" * 60)
            for area, error in self.errors.items():
                print(f"  {area:20s} | Error: {error}")

        # Total stats
        total_ads = sum(len(r.ads) for r in self.results.values())
        print(f"\n{'='*60}")
        print(f"TOTAL ADS SCRAPED: {total_ads}")
        print(f"{'='*60}\n")

    def save_consolidated_summary(self) -> None:
        """Save a consolidated summary of all batch results."""
        if not self.results:
            return

        output_dir = Path(self.base_scraper_config.output_directory)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        summary_path = output_dir / f'batch_summary_{timestamp}.json'

        # Build summary
        summary = {
            'batch_info': {
                'timestamp': datetime.now().isoformat(),
                'areas_requested': self.areas,
                'areas_successful': list(self.results.keys()),
                'areas_failed': list(self.errors.keys()),
                'total_areas': len(self.areas),
                'successful_count': len(self.results),
                'failed_count': len(self.errors),
            },
            'configuration': {
                'config_file': self.config_path,
                'max_pages': self.base_scraper_config.max_pages,
                'max_ads': self.base_scraper_config.max_ads,
                'headless': self.base_scraper_config.headless,
                'sequential': self.sequential,
            },
            'areas': {},
            'errors': self.errors,
        }

        # Add per-area statistics
        for area, result in self.results.items():
            summary['areas'][area] = {
                'breadcrumb': result.breadcrumb,
                'url': result.url,
                'total_results': result.total_results,
                'ads_scraped': len(result.ads),
                'pages_scraped': result.pages_scraped,
                'scraped_at': result.scraped_at.isoformat(),
                'sample_ads': [
                    {
                        'title': ad.title[:80],
                        'price': ad.price_formatted,
                        'location': ad.location_raw,
                        'bedrooms': ad.bedrooms,
                        'area_m2': ad.area_m2,
                    }
                    for ad in result.ads[:3]  # Show first 3 ads as sample
                ]
            }

        # Aggregate statistics
        summary['aggregate_stats'] = {
            'total_ads': sum(len(r.ads) for r in self.results.values()),
            'total_pages': sum(r.pages_scraped for r in self.results.values()),
            'avg_ads_per_area': sum(len(r.ads) for r in self.results.values()) / len(self.results) if self.results else 0,
            'price_range': self._get_price_range(),
        }

        # Save summary
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        print(f"Consolidated summary saved to: {summary_path}\n")

    def _get_price_range(self) -> dict:
        """Calculate price range across all scraped ads."""
        all_prices = []
        for result in self.results.values():
            for ad in result.ads:
                if ad.price:
                    all_prices.append(ad.price)

        if not all_prices:
            return {'min': 0, 'max': 0, 'avg': 0}

        return {
            'min': min(all_prices),
            'max': max(all_prices),
            'avg': sum(all_prices) // len(all_prices),
            'count': len(all_prices),
        }


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Batch OLX Property Scraper - Scrape multiple neighborhoods at once',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape 3 neighborhoods with default settings
  python batch_scrape.py santa-teresa floresta centro

  # Sequential processing (one at a time)
  python batch_scrape.py --sequential santa-teresa floresta

  # Custom config and options
  python batch_scrape.py --config my_config.yaml --max-pages 5 santa-teresa floresta

  # Custom output directory
  python batch_scrape.py --output-dir results/batch1 santa-teresa floresta centro

  # Headless mode with more pages
  python batch_scrape.py --headless true --max-pages 10 santa-teresa floresta
        """
    )

    parser.add_argument(
        'areas',
        nargs='+',
        help='List of neighborhoods/areas to scrape (e.g., santa-teresa floresta centro)'
    )

    parser.add_argument(
        '--config', '-c',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )

    parser.add_argument(
        '--sequential', '-s',
        action='store_true',
        help='Process areas sequentially instead of in parallel'
    )

    parser.add_argument(
        '--output-dir', '-o',
        help='Custom output directory (overrides config)'
    )

    parser.add_argument(
        '--headless',
        choices=['true', 'false'],
        help='Run browser in headless mode'
    )

    parser.add_argument(
        '--max-pages', '-m',
        type=int,
        help='Maximum number of pages to scrape per area'
    )

    parser.add_argument(
        '--max-ads', '-a',
        type=int,
        help='Maximum number of ads to scrape per area'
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

    # Build overrides
    overrides = {}
    if args.headless:
        overrides['headless'] = args.headless == 'true'
    if args.max_pages:
        overrides['max_pages'] = args.max_pages
    if args.max_ads:
        overrides['max_ads'] = args.max_ads

    # Create batch scraper
    batch_scraper = BatchScraper(
        areas=args.areas,
        config_path=str(config_path),
        output_dir=args.output_dir,
        sequential=args.sequential,
        **overrides
    )

    # Run batch scraping
    try:
        await batch_scraper.run()
        return 0
    except KeyboardInterrupt:
        print("\nBatch scraping interrupted")
        return 130
    except Exception as e:
        print(f"\nBatch scraping failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
