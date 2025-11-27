"""Stealth scraper using Patchright for anti-bot detection bypass.

This module provides a stealth-enabled scraper that can bypass OLX's
bot detection using Patchright's advanced anti-detection features.
"""

import asyncio
import random
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from patchright.async_api import async_playwright, Browser, Page, BrowserContext
from patchright.async_api import TimeoutError as PatchrightTimeout

from .models import PropertyAd, FilterConfig, ScrapedResult, ScraperConfig
from .selectors import OLXSelectors
from .extractors import extract_breadcrumb, extract_results_count, extract_all_ads
from .individual_ad_extractor import extract_individual_ad


class StealthScraper:
    """Stealth scraper for OLX Brazil using Patchright anti-detection."""

    def __init__(self, config: ScraperConfig):
        """Initialize stealth scraper with configuration."""
        self.config = config
        self.playwright = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.profile_dir = Path('./chrome_profile')

    async def start(self) -> None:
        """Initialize Patchright with stealth settings."""
        self.playwright = await async_playwright().start()

        # Create profile directory for persistent context
        self.profile_dir.mkdir(exist_ok=True)

        # Stealth browser configuration
        self.context = await self.playwright.chromium.launch_persistent_context(
            user_data_dir=str(self.profile_dir),
            headless=self.config.headless,
            no_viewport=True,  # Natural viewport sizing
            locale='pt-BR',
            timezone_id='America/Sao_Paulo',
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-first-run',
                '--no-service-autorun',
                '--password-store=basic',
                '--disable-infobars',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ],
            ignore_default_args=['--enable-automation'],
        )

        # Get or create page
        if self.context.pages:
            self.page = self.context.pages[0]
        else:
            self.page = await self.context.new_page()

        # Set default timeout
        self.page.set_default_timeout(self.config.timeout)

        print("  [Stealth] Browser initialized with anti-detection")

    async def close(self) -> None:
        """Close browser and cleanup resources."""
        if self.context:
            await self.context.close()
        if self.playwright:
            await self.playwright.stop()

    async def human_delay(self, min_sec: float = 1.0, max_sec: float = 3.0) -> None:
        """Add human-like random delay."""
        delay = random.uniform(min_sec, max_sec)
        await asyncio.sleep(delay)

    async def human_scroll(self) -> None:
        """Perform human-like scrolling behavior."""
        if not self.page:
            return

        try:
            # Random scroll amount
            scroll_amount = random.randint(200, 600)

            await self.page.evaluate(f'''
                window.scrollBy({{
                    top: {scroll_amount},
                    behavior: 'smooth'
                }});
            ''')
            await self.human_delay(0.5, 1.5)

            # Sometimes scroll back up a bit
            if random.random() < 0.3:
                await self.page.evaluate(f'''
                    window.scrollBy({{
                        top: -{random.randint(50, 150)},
                        behavior: 'smooth'
                    }});
                ''')
                await self.human_delay(0.3, 0.8)

        except Exception:
            pass

    async def human_mouse_move(self) -> None:
        """Perform human-like mouse movements."""
        if not self.page:
            return

        try:
            x = random.randint(100, 800)
            y = random.randint(100, 600)
            await self.page.mouse.move(x, y)
            await self.human_delay(0.1, 0.3)
        except Exception:
            pass

    async def dismiss_overlays(self) -> None:
        """Dismiss cookie consent and other overlays."""
        if not self.page:
            return

        try:
            consent_buttons = [
                'button:has-text("Aceitar")',
                'button:has-text("Concordo")',
                'button:has-text("OK")',
                'button:has-text("Entendi")',
                'button:has-text("Continuar")',
                '[class*="cookie"] button:has-text("Aceitar")',
                '[class*="consent"] button',
            ]

            for selector in consent_buttons:
                try:
                    btn = self.page.locator(selector).first
                    if await btn.count() > 0 and await btn.is_visible():
                        await btn.click()
                        await self.human_delay(0.5, 1.0)
                        print("    [Stealth] Dismissed overlay")
                        break
                except Exception:
                    continue
        except Exception:
            pass

    async def warm_session(self) -> None:
        """Warm up session by visiting OLX homepage first."""
        if not self.page:
            return

        try:
            print("  [Stealth] Warming session - visiting OLX homepage...")
            await self.page.goto('https://www.olx.com.br', wait_until='domcontentloaded')
            await self.human_delay(3, 5)
            await self.dismiss_overlays()
            await self.human_scroll()
            await self.human_mouse_move()

            # Click on "Imóveis" category if visible
            try:
                imoveis_link = self.page.locator('a:has-text("Imóveis")').first
                if await imoveis_link.count() > 0:
                    await imoveis_link.click()
                    await self.human_delay(2, 4)
                    print("  [Stealth] Clicked on Imóveis category")
            except Exception:
                pass

            print("  [Stealth] Session warmed up")
        except Exception as e:
            print(f"  [Stealth] Session warming failed (non-critical): {e}")

    async def navigate_to_listing(self, url: Optional[str] = None, warm_session: bool = True) -> bool:
        """Navigate to listing page with stealth behavior."""
        if not self.page:
            raise RuntimeError("Scraper not started. Call start() first.")

        # Warm up session first
        if warm_session:
            await self.warm_session()

        target_url = url or self.config.start_url

        try:
            # Navigate with realistic wait
            print(f"  [Stealth] Loading target page...")
            await self.page.goto(target_url, wait_until='domcontentloaded')

            # Human-like behavior after page load
            await self.human_delay(2, 4)
            await self.dismiss_overlays()
            await self.human_scroll()
            await self.human_mouse_move()

            # Try multiple selectors for results container
            result_selectors = [
                OLXSelectors.RESULTS_CONTAINER,
                '.olx-adcard',
                '[class*="AdCard"]',
                '[class*="adcard"]',
                'a[href*="/imoveis/"]',
                'main',
            ]

            for selector in result_selectors:
                try:
                    await self.page.wait_for_selector(selector, timeout=10000)
                    print(f"  [Stealth] Page loaded - found selector: {selector[:40]}...")
                    return True
                except PatchrightTimeout:
                    continue

            # If no selector matched, check if we can see ads anyway
            page_text = await self.page.locator('body').inner_text()
            if 'R$' in page_text and ('quarto' in page_text.lower() or 'apartamento' in page_text.lower()):
                print(f"  [Stealth] Page appears to have content, proceeding...")
                return True

            print(f"  [Stealth] Could not find results container")
            return False

        except PatchrightTimeout:
            print(f"  [Stealth] Timeout waiting for results on {target_url}")
            return False
        except Exception as e:
            print(f"  [Stealth] Navigation error: {e}")
            return False

    async def scrape_current_page(self) -> list[PropertyAd]:
        """Extract all ads from the current results page."""
        if not self.page:
            raise RuntimeError("Scraper not started.")

        await self.human_scroll()
        return await extract_all_ads(self.page)

    async def scrape_ad_details(self, ad_url: str, retry_count: int = 3) -> Optional[PropertyAd]:
        """Visit individual ad page with stealth and extract full details."""
        if not self.page:
            raise RuntimeError("Scraper not started.")

        for attempt in range(retry_count):
            try:
                # Human-like pre-navigation delay
                await self.human_delay(1.5, 3.0)

                # Navigate to ad page (use domcontentloaded - faster and more reliable)
                await self.page.goto(ad_url, wait_until='domcontentloaded')

                # Wait a bit for JS to render content
                await self.human_delay(2.5, 4.5)
                await self.dismiss_overlays()
                await self.human_scroll()
                await self.human_mouse_move()

                # Check for blocking
                title = await self.page.title()
                if 'blocked' in title.lower() or 'captcha' in title.lower():
                    print(f"    [Stealth] Blocked on attempt {attempt + 1}, waiting...")
                    await self.human_delay(5, 10)  # Longer wait on block
                    continue

                # Check page content for blocking
                try:
                    body_text = await self.page.locator('body').inner_text()
                    body_lower = body_text[:3000].lower()
                    if 'sorry, you have been blocked' in body_lower:
                        print(f"    [Stealth] Content blocked on attempt {attempt + 1}")
                        await self.human_delay(5, 10)
                        continue
                except Exception:
                    pass

                # Extract full details
                ad = await extract_individual_ad(self.page, ad_url)

                if ad is None:
                    print(f"    [Stealth] Extraction failed on attempt {attempt + 1}")
                    await self.human_delay(3, 6)
                    continue

                return ad

            except PatchrightTimeout:
                print(f"    [Stealth] Timeout on attempt {attempt + 1}/{retry_count}")
                await self.human_delay(2, 4)
            except Exception as e:
                print(f"    [Stealth] Error on attempt {attempt + 1}: {e}")
                await self.human_delay(2, 4)

        return None

    async def has_next_page(self) -> bool:
        """Check if there's a next page of results."""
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
        """Navigate to next page with human behavior."""
        if not self.page:
            return False

        try:
            # Human scroll to bottom first
            await self.page.evaluate('window.scrollTo({top: document.body.scrollHeight, behavior: "smooth"})')
            await self.human_delay(1, 2)

            next_button = self.page.locator(OLXSelectors.NEXT_PAGE_BUTTON).first
            if await next_button.count() > 0:
                await next_button.click()
                await self.page.wait_for_load_state('networkidle')
                await self.human_delay(2, 4)
                await self.dismiss_overlays()
                return True

        except Exception as e:
            print(f"  [Stealth] Error navigating to next page: {e}")

        return False

    async def scrape_all_pages(
        self,
        max_pages: Optional[int] = None,
        max_ads: Optional[int] = None,
        filters: Optional[FilterConfig] = None,
    ) -> ScrapedResult:
        """Scrape multiple pages with stealth behavior."""
        if not self.page:
            raise RuntimeError("Scraper not started.")

        max_pages = max_pages or self.config.max_pages
        max_ads = max_ads or self.config.max_ads

        all_ad_urls: list[str] = []
        all_ads: list[PropertyAd] = []
        pages_scraped = 0
        errors: list[str] = []

        applied_filters = filters or FilterConfig()

        # Extract breadcrumb and results count
        breadcrumb = await extract_breadcrumb(self.page)
        total_results = await extract_results_count(self.page)
        start_url = self.page.url

        # Phase 1: Collect ad URLs
        print("\n=== Phase 1: Collecting ad URLs (Stealth Mode) ===")
        while pages_scraped < max_pages:
            print(f"Scanning page {pages_scraped + 1}...")

            preview_ads = await self.scrape_current_page()
            pages_scraped += 1

            for ad in preview_ads:
                if ad.url and ad.url not in all_ad_urls:
                    all_ad_urls.append(ad.url)

            print(f"  Found {len(preview_ads)} ads (total URLs: {len(all_ad_urls)})")

            if len(all_ad_urls) >= max_ads:
                all_ad_urls = all_ad_urls[:max_ads]
                break

            if not await self.has_next_page():
                print("  No more pages available")
                break

            if pages_scraped < max_pages:
                if not await self.goto_next_page():
                    break

        print(f"\nCollected {len(all_ad_urls)} ad URLs to process")

        # Phase 2: Visit each ad page
        if all_ad_urls:
            print(f"\n=== Phase 2: Extracting full details (Stealth Mode) ===")

            for idx, ad_url in enumerate(all_ad_urls, 1):
                print(f"Processing ad {idx}/{len(all_ad_urls)}: {ad_url[:60]}...")

                ad = await self.scrape_ad_details(ad_url)

                if ad:
                    all_ads.append(ad)
                    print(f"  [OK] Extracted: {ad.title[:50]}...")
                else:
                    errors.append(f"Failed to extract: {ad_url}")
                    print(f"  [FAIL] Failed to extract ad")

            print(f"\nSuccessfully extracted {len(all_ads)} of {len(all_ad_urls)} ads")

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
        """Export scraped results to a file."""
        if not output_path:
            output_dir = Path(self.config.output_directory)
            output_dir.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            location = '_'.join(results.breadcrumb[-2:]) if results.breadcrumb else 'unknown'
            location = location.replace(' ', '_').lower()

            filename = f'olx_{location}_{timestamp}.json'
            output_path = str(output_dir / filename)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(results.to_export_dict(), f, ensure_ascii=False, indent=2)

        print(f"Results exported to: {output_path}")
        return output_path


async def run_stealth_scraper(config: ScraperConfig, filters: Optional[FilterConfig] = None) -> ScrapedResult:
    """Run stealth scraper with full anti-detection."""
    scraper = StealthScraper(config)

    try:
        await scraper.start()
        await scraper.navigate_to_listing()
        results = await scraper.scrape_all_pages(filters=filters)
        await scraper.export_results(results)
        return results
    finally:
        await scraper.close()
