"""Main scraper class for OLX Brazil property listings."""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, Browser, Page, Playwright
from playwright.async_api import TimeoutError as PlaywrightTimeout

from .models import PropertyAd, FilterConfig, ScrapedResult, ScraperConfig
from .selectors import OLXSelectors
from .filters import (
    set_range_filter,
    set_discrete_filter,
    set_checkbox_filter,
    set_radio_filter,
    validate_filters_applied,
)
from .extractors import (
    extract_breadcrumb,
    extract_results_count,
    extract_all_ads,
)
from .individual_ad_extractor import extract_individual_ad


class OLXScraper:
    """Scraper for OLX Brazil property listings."""

    def __init__(self, config: ScraperConfig):
        """Initialize scraper with configuration.

        Args:
            config: ScraperConfig instance with scraper settings
        """
        self.config = config
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None

    async def start(self) -> None:
        """Initialize Playwright and launch browser."""
        self.playwright = await async_playwright().start()

        launch_options = {
            'headless': self.config.headless,
        }

        self.browser = await self.playwright.chromium.launch(**launch_options)

        # Create browser context with realistic settings
        user_agent = self.config.user_agent or (
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
            '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )

        context_options = {
            'user_agent': user_agent,
            'viewport': {'width': 1920, 'height': 1080},
            'locale': 'pt-BR',
            'timezone_id': 'America/Sao_Paulo',
        }

        context = await self.browser.new_context(**context_options)
        self.page = await context.new_page()

        # Set default timeout
        self.page.set_default_timeout(self.config.timeout)

    async def close(self) -> None:
        """Close browser and cleanup resources."""
        if self.page:
            await self.page.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def navigate_to_listing(self, url: Optional[str] = None) -> bool:
        """Navigate to a listing page and wait for results to load.

        Args:
            url: URL to navigate to (uses config.start_url if not provided)

        Returns:
            True if navigation successful, False otherwise
        """
        if not self.page:
            raise RuntimeError("Scraper not started. Call start() first.")

        target_url = url or self.config.start_url

        try:
            await self.page.goto(target_url, wait_until='domcontentloaded')

            # Wait for results container to appear
            await self.page.wait_for_selector(
                OLXSelectors.RESULTS_CONTAINER,
                timeout=self.config.timeout
            )
            return True

        except PlaywrightTimeout:
            print(f"Timeout waiting for results on {target_url}")
            return False
        except Exception as e:
            print(f"Navigation error: {e}")
            return False

    async def apply_filters(self, filters: FilterConfig) -> bool:
        """Apply all configured filters to the current page.

        Args:
            filters: FilterConfig with desired filter values

        Returns:
            True if all filters applied successfully
        """
        if not self.page:
            raise RuntimeError("Scraper not started. Call start() first.")

        success = True

        # Property type filter
        if filters.tipo_imovel:
            result = await set_checkbox_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['property_type'],
                filters.tipo_imovel
            )
            success = success and result

        # Property subtype filter
        if filters.subtipo_imovel:
            result = await set_checkbox_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['property_subtype'],
                filters.subtipo_imovel
            )
            success = success and result

        # Price range
        if filters.preco_min is not None or filters.preco_max is not None:
            result = await set_range_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['price'],
                filters.preco_min,
                filters.preco_max
            )
            success = success and result

        # Condo fee range
        if filters.condominio_min is not None or filters.condominio_max is not None:
            result = await set_range_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['condominium'],
                filters.condominio_min,
                filters.condominio_max
            )
            success = success and result

        # IPTU range
        if filters.iptu_min is not None or filters.iptu_max is not None:
            result = await set_range_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['iptu'],
                filters.iptu_min,
                filters.iptu_max
            )
            success = success and result

        # Area range
        if filters.area_min is not None or filters.area_max is not None:
            result = await set_range_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['area'],
                filters.area_min,
                filters.area_max
            )
            success = success and result

        # Bedrooms
        if filters.quartos:
            result = await set_discrete_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['rooms'],
                filters.quartos
            )
            success = success and result

        # Bathrooms
        if filters.banheiros:
            result = await set_discrete_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['bathrooms'],
                filters.banheiros
            )
            success = success and result

        # Parking spaces
        if filters.vagas:
            result = await set_discrete_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['parking'],
                filters.vagas
            )
            success = success and result

        # Property details (checkboxes)
        if filters.detalhes_imovel:
            result = await set_checkbox_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['property_details'],
                filters.detalhes_imovel
            )
            success = success and result

        # Condo details (checkboxes)
        if filters.detalhes_condominio:
            result = await set_checkbox_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['condo_details'],
                filters.detalhes_condominio
            )
            success = success and result

        # Advertiser type
        if filters.tipo_anunciante:
            result = await set_radio_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['advertiser_type'],
                filters.tipo_anunciante
            )
            success = success and result

        # Sort order
        if filters.ordenar_por:
            result = await set_radio_filter(
                self.page,
                OLXSelectors.FILTER_LABELS['sort_by'],
                filters.ordenar_por
            )
            success = success and result

        # Wait for page to stabilize after filter changes
        await asyncio.sleep(1)

        return success

    async def scrape_current_page(self) -> list[PropertyAd]:
        """Extract all ads from the current results page.

        Returns:
            List of PropertyAd objects
        """
        if not self.page:
            raise RuntimeError("Scraper not started. Call start() first.")

        return await extract_all_ads(self.page)

    async def scrape_ad_details(self, ad_url: str, retry_count: int = 2) -> Optional[PropertyAd]:
        """Visit an individual ad page and extract full details.

        Args:
            ad_url: URL of the individual ad page
            retry_count: Number of retries on failure

        Returns:
            PropertyAd with complete details, or None if extraction failed
        """
        if not self.page:
            raise RuntimeError("Scraper not started. Call start() first.")

        for attempt in range(retry_count + 1):
            try:
                # Navigate to the individual ad page
                await self.page.goto(ad_url, wait_until='domcontentloaded')

                # Wait for page to fully load
                await asyncio.sleep(2)

                # Check for common block indicators in title
                title = await self.page.title()
                if 'blocked' in title.lower() or 'captcha' in title.lower():
                    print(f"    [Blocked] Page blocked on attempt {attempt + 1}")
                    if attempt < retry_count:
                        await asyncio.sleep(3)  # Wait before retry
                        continue
                    return None

                # Extract full details
                ad = await extract_individual_ad(self.page, ad_url)

                if ad is None:
                    print(f"    [Blocked] Extraction returned None on attempt {attempt + 1}")
                    if attempt < retry_count:
                        await asyncio.sleep(3)
                        continue
                    return None

                return ad

            except PlaywrightTimeout:
                print(f"    [Timeout] Attempt {attempt + 1}/{retry_count + 1}")
                if attempt < retry_count:
                    await asyncio.sleep(2)
                    continue
                return None
            except Exception as e:
                print(f"    [Error] Attempt {attempt + 1}: {e}")
                if attempt < retry_count:
                    await asyncio.sleep(2)
                    continue
                return None

        return None

    async def has_next_page(self) -> bool:
        """Check if there's a next page of results.

        Returns:
            True if next page exists and is clickable
        """
        if not self.page:
            return False

        try:
            next_button = self.page.locator(OLXSelectors.NEXT_PAGE_BUTTON)
            if await next_button.count() > 0:
                is_disabled = await next_button.first.is_disabled()
                return not is_disabled
        except Exception:
            pass

        return False

    async def goto_next_page(self) -> bool:
        """Navigate to the next page of results.

        Returns:
            True if successfully navigated to next page
        """
        if not self.page:
            return False

        try:
            # Method 1: Click next button
            next_button = self.page.locator(OLXSelectors.NEXT_PAGE_BUTTON).first

            if await next_button.count() > 0:
                await next_button.click()
                await self.page.wait_for_load_state('networkidle')
                await asyncio.sleep(self.config.delay_between_pages)
                return True

            # Method 2: Modify URL parameter
            current_url = self.page.url
            if '?o=' in current_url or '&o=' in current_url:
                # Increment page number
                import re
                match = re.search(r'[?&]o=(\d+)', current_url)
                if match:
                    current_page = int(match.group(1))
                    new_url = re.sub(r'([?&]o=)\d+', f'\\g<1>{current_page + 1}', current_url)
                    await self.page.goto(new_url)
                    await asyncio.sleep(self.config.delay_between_pages)
                    return True
            else:
                # Add page parameter
                separator = '&' if '?' in current_url else '?'
                new_url = f'{current_url}{separator}o=2'
                await self.page.goto(new_url)
                await asyncio.sleep(self.config.delay_between_pages)
                return True

        except Exception as e:
            print(f"Error navigating to next page: {e}")

        return False

    async def scrape_all_pages(
        self,
        max_pages: Optional[int] = None,
        max_ads: Optional[int] = None,
        filters: Optional[FilterConfig] = None,
        extract_full_details: Optional[bool] = None
    ) -> ScrapedResult:
        """Scrape multiple pages of results, optionally visiting each ad for full details.

        Args:
            max_pages: Maximum pages to scrape (uses config.max_pages if not provided)
            max_ads: Maximum individual ads to scrape (uses config.max_ads if not provided)
            filters: Optional filters to apply before scraping
            extract_full_details: Whether to visit each ad page for complete details

        Returns:
            ScrapedResult with all extracted data
        """
        if not self.page:
            raise RuntimeError("Scraper not started. Call start() first.")

        max_pages = max_pages or self.config.max_pages
        max_ads = max_ads or self.config.max_ads
        extract_full = extract_full_details if extract_full_details is not None else self.config.extract_full_details

        all_ad_urls: list[str] = []
        all_ads: list[PropertyAd] = []
        pages_scraped = 0
        errors: list[str] = []

        # Apply filters if provided
        applied_filters = filters or FilterConfig()
        if filters:
            await self.apply_filters(filters)

        # Extract breadcrumb and results count
        breadcrumb = await extract_breadcrumb(self.page)
        total_results = await extract_results_count(self.page)
        start_url = self.page.url

        # Phase 1: Collect all ad URLs from search result pages
        print("\n=== Phase 1: Collecting ad URLs from search results ===")
        while pages_scraped < max_pages:
            print(f"Scanning page {pages_scraped + 1}...")

            # Extract preview ads from current page
            preview_ads = await self.scrape_current_page()
            pages_scraped += 1

            # Collect URLs
            for ad in preview_ads:
                if ad.url and ad.url not in all_ad_urls:
                    all_ad_urls.append(ad.url)

            print(f"  Found {len(preview_ads)} ads (total URLs: {len(all_ad_urls)})")

            # Check if we have enough URLs
            if len(all_ad_urls) >= max_ads:
                all_ad_urls = all_ad_urls[:max_ads]
                print(f"  Reached max ads limit ({max_ads})")
                break

            # Check for next page
            if not await self.has_next_page():
                print("  No more pages available")
                break

            if pages_scraped < max_pages:
                success = await self.goto_next_page()
                if not success:
                    print("  Failed to navigate to next page")
                    break

        print(f"\nCollected {len(all_ad_urls)} ad URLs to process")

        # Phase 2: Visit each ad page for full details (if enabled)
        if extract_full and all_ad_urls:
            print(f"\n=== Phase 2: Extracting full details from {len(all_ad_urls)} ads ===")

            for idx, ad_url in enumerate(all_ad_urls, 1):
                print(f"Processing ad {idx}/{len(all_ad_urls)}: {ad_url[:60]}...")

                ad = await self.scrape_ad_details(ad_url)

                if ad:
                    all_ads.append(ad)
                    print(f"  [OK] Extracted: {ad.title[:50]}...")
                else:
                    errors.append(f"Failed to extract: {ad_url}")
                    print(f"  [FAIL] Failed to extract ad")

                # Polite delay between ad visits
                if idx < len(all_ad_urls):
                    await asyncio.sleep(self.config.delay_between_ads)

            print(f"\nSuccessfully extracted {len(all_ads)} of {len(all_ad_urls)} ads")
        else:
            # If not extracting full details, use preview data
            print("\nUsing preview data only (extract_full_details=False)")
            # Re-scrape first page to get preview data
            await self.page.goto(start_url, wait_until='domcontentloaded')
            all_ads = await self.scrape_current_page()

        return ScrapedResult(
            breadcrumb=breadcrumb,
            url=start_url,
            filters=applied_filters,
            ads=all_ads,
            total_results=total_results,
            ads_scraped=len(all_ads),
            pages_scraped=pages_scraped,
            scraped_at=datetime.now(),
            errors=errors,
        )

    async def export_results(
        self,
        results: ScrapedResult,
        output_path: Optional[str] = None
    ) -> str:
        """Export scraped results to a file.

        Args:
            results: ScrapedResult to export
            output_path: Output file path (auto-generated if not provided)

        Returns:
            Path to the exported file
        """
        # Generate output path if not provided
        if not output_path:
            output_dir = Path(self.config.output_directory)
            output_dir.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            location = '_'.join(results.breadcrumb[-2:]) if results.breadcrumb else 'unknown'
            location = location.replace(' ', '_').lower()

            filename = f'olx_{location}_{timestamp}.json'
            output_path = str(output_dir / filename)

        # Export based on format
        if self.config.output_format == 'json':
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results.to_export_dict(), f, ensure_ascii=False, indent=2)
        else:
            # CSV export
            import csv
            with open(output_path, 'w', encoding='utf-8', newline='') as f:
                if results.ads:
                    writer = csv.DictWriter(f, fieldnames=results.ads[0].model_dump().keys())
                    writer.writeheader()
                    for ad in results.ads:
                        writer.writerow(ad.model_dump())

        print(f"Results exported to: {output_path}")
        return output_path


async def run_scraper(config: ScraperConfig, filters: Optional[FilterConfig] = None) -> ScrapedResult:
    """Convenience function to run a complete scraping session.

    Args:
        config: ScraperConfig with scraper settings
        filters: Optional FilterConfig to apply

    Returns:
        ScrapedResult with all scraped data
    """
    scraper = OLXScraper(config)

    try:
        await scraper.start()
        await scraper.navigate_to_listing()
        results = await scraper.scrape_all_pages(filters=filters)
        await scraper.export_results(results)
        return results

    finally:
        await scraper.close()
