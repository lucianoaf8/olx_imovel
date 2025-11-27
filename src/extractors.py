"""Data extraction functions for OLX Brazil property pages.

Extracts structured data from ad cards, breadcrumbs, and page metadata.
"""

import re
from typing import Optional
from playwright.async_api import Page, Locator

from .selectors import OLXSelectors, AdCardSelectors
from .models import PropertyAd


def parse_price(price_text: str) -> Optional[int]:
    """Parse a formatted price string to integer.

    Args:
        price_text: Price string (e.g., 'R$ 3.000', 'R$ 1.234.567')

    Returns:
        Price as integer, or None if parsing fails
    """
    if not price_text:
        return None

    # Remove currency symbol, dots (thousands separator), and spaces
    cleaned = re.sub(r'[R$\s.]', '', price_text)
    # Handle comma as decimal separator (shouldn't be in whole prices)
    cleaned = cleaned.replace(',', '')

    try:
        return int(cleaned)
    except ValueError:
        return None


def parse_number(text: str) -> Optional[int]:
    """Extract first number from a text string.

    Args:
        text: Text containing a number (e.g., '3 quartos', '116m²')

    Returns:
        Extracted integer, or None if no number found
    """
    if not text:
        return None

    match = re.search(r'(\d+)', text)
    return int(match.group(1)) if match else None


def parse_location(location_text: str) -> tuple[str, str, str]:
    """Parse location text into city, state, and raw string.

    Args:
        location_text: Location string (e.g., 'Belo Horizonte - MG')

    Returns:
        Tuple of (city, state, raw_location)
    """
    raw = location_text.strip()

    # Try to split by common separators
    parts = re.split(r'\s*[-,]\s*', raw)

    if len(parts) >= 2:
        city = parts[0].strip()
        state = parts[-1].strip().upper()[:2]  # Take last 2 chars as state
        return city, state, raw

    return raw, '', raw


def parse_srcset(srcset: str) -> list[str]:
    """Parse srcset attribute to extract all image URLs.

    Args:
        srcset: srcset attribute value

    Returns:
        List of image URLs
    """
    if not srcset:
        return []

    urls = []
    for part in srcset.split(','):
        part = part.strip()
        if part:
            # Split by whitespace, take the URL (first part)
            url = part.split()[0] if part.split() else ''
            if url and url.startswith('http'):
                urls.append(url)

    return urls


def extract_url_from_style(style: str) -> Optional[str]:
    """Extract background-image URL from inline style.

    Args:
        style: CSS style string

    Returns:
        URL string, or None if not found
    """
    if not style:
        return None

    match = re.search(r'url\(["\']?(.*?)["\']?\)', style)
    return match.group(1) if match else None


async def extract_breadcrumb(page: Page) -> list[str]:
    """Extract location hierarchy from breadcrumb navigation.

    Args:
        page: Playwright page instance

    Returns:
        List of breadcrumb segments (e.g., ['Brasil', 'MG', 'Belo Horizonte'])
    """
    segments = []

    try:
        # Try multiple selectors for breadcrumb
        breadcrumb_selectors = [
            OLXSelectors.BREADCRUMB_LIST,
            'nav[aria-label*="Atalhos"] ol',
            'nav[aria-label*="navegação"] ol',
            '[class*="breadcrumb"] ol',
            'ol[class*="breadcrumb"]',
        ]

        breadcrumb_list = None
        for selector in breadcrumb_selectors:
            locator = page.locator(selector).first
            try:
                count = await locator.count()
                if count > 0:
                    breadcrumb_list = locator
                    break
            except Exception:
                continue

        if not breadcrumb_list:
            # Fallback: extract from URL path
            url = page.url
            if '/estado-' in url:
                # Parse location from URL segments
                import re
                match = re.search(r'/estado-(\w+)/([^/]+)/([^/]+)/([^/?]+)', url)
                if match:
                    state = match.group(1).upper()
                    region = match.group(2).replace('-', ' ').title()
                    zone = match.group(3).replace('-', ' ').title()
                    area = match.group(4).replace('-', ' ').title()
                    return ['Brasil', state, region, zone, area]
            return segments

        items = breadcrumb_list.locator('li')
        count = await items.count()

        seen = set()  # Avoid duplicates
        for i in range(count):
            item = items.nth(i)
            # Get text from link or span
            text = await item.inner_text()
            text = text.strip()
            if text and text.lower() not in ['início', 'imóveis'] and text not in seen:
                segments.append(text)
                seen.add(text)
    except Exception:
        pass

    return segments


async def extract_results_count(page: Page) -> int:
    """Extract total results count from page header.

    Args:
        page: Playwright page instance

    Returns:
        Total results count, or 0 if not found
    """
    try:
        # Look for text like "1 - 50 de 1.234 resultados"
        text = await page.locator('body').inner_text()
        match = re.search(r'de\s+([\d.]+)\s*resultado', text, re.I)
        if match:
            count_str = match.group(1).replace('.', '')
            return int(count_str)
    except Exception:
        pass

    return 0


async def extract_images(card: Locator) -> list[str]:
    """Extract all image URLs from an ad card's media section.

    Args:
        card: Locator for the ad card element

    Returns:
        List of unique image URLs
    """
    urls = set()

    try:
        # Try to find media container with pattern-based selector
        media = card.locator(OLXSelectors.AD_CARD_MEDIA)

        if await media.count() == 0:
            # Fallback to finding any images in the card
            media = card

        # Extract from <img> tags
        images = media.locator('img')
        img_count = await images.count()

        for i in range(img_count):
            img = images.nth(i)

            # Get src attribute
            src = await img.get_attribute('src')
            if src and 'olx' in src.lower():
                urls.add(src)

            # Get srcset for higher resolution options
            srcset = await img.get_attribute('srcset')
            if srcset:
                urls.update(parse_srcset(srcset))

        # Extract from background-image styles
        all_elements = media.locator('*')
        el_count = await all_elements.count()

        for i in range(min(el_count, 20)):  # Limit to avoid excessive iteration
            el = all_elements.nth(i)
            style = await el.get_attribute('style')
            if style and 'background-image' in style.lower():
                url = extract_url_from_style(style)
                if url:
                    urls.add(url)

    except Exception:
        pass

    return list(urls)


async def extract_meta_row(card: Locator) -> dict:
    """Extract property metadata (rooms, area, bathrooms, garages).

    Args:
        card: Locator for the ad card element

    Returns:
        Dictionary with bedrooms, area_m2, bathrooms, garages
    """
    result = {
        'bedrooms': None,
        'area_m2': None,
        'bathrooms': None,
        'garages': None,
        'advertiser_type': None,
    }

    try:
        # Get all text content from the card
        text_content = await card.inner_text()
        lines = text_content.split('\n')

        for line in lines:
            line = line.strip().lower()

            # Match patterns for property attributes
            if 'quarto' in line:
                result['bedrooms'] = parse_number(line)
            elif 'm²' in line or 'metro' in line:
                result['area_m2'] = parse_number(line)
            elif 'banheiro' in line:
                result['bathrooms'] = parse_number(line)
            elif 'vaga' in line or 'garagem' in line:
                result['garages'] = parse_number(line)
            elif 'proprietário' in line or 'profissional' in line:
                result['advertiser_type'] = line.strip()

    except Exception:
        pass

    return result


async def extract_prices(card: Locator) -> dict:
    """Extract all price information from an ad card.

    Args:
        card: Locator for the ad card element

    Returns:
        Dictionary with price, price_formatted, old_price_formatted, iptu, condominio
    """
    result = {
        'price': None,
        'price_formatted': '',
        'old_price_formatted': None,
        'iptu': None,
        'condominio': None,
    }

    try:
        text_content = await card.inner_text()
        lines = text_content.split('\n')

        for line in lines:
            line = line.strip()

            # Main price (usually largest, in heading)
            if 'R$' in line and 'IPTU' not in line and 'Condomínio' not in line:
                if not result['price_formatted']:
                    result['price_formatted'] = line
                    result['price'] = parse_price(line)
                elif not result['old_price_formatted']:
                    # Could be old price
                    result['old_price_formatted'] = line

            # IPTU
            if 'IPTU' in line:
                iptu_match = re.search(r'IPTU\s*R?\$?\s*([\d.,]+)', line)
                if iptu_match:
                    result['iptu'] = parse_price(iptu_match.group(1))

            # Condomínio
            if 'Condomínio' in line:
                condo_match = re.search(r'Condomínio\s*R?\$?\s*([\d.,]+)', line)
                if condo_match:
                    result['condominio'] = parse_price(condo_match.group(1))

    except Exception:
        pass

    return result


async def extract_location_date(card: Locator) -> dict:
    """Extract location and date from an ad card.

    Args:
        card: Locator for the ad card element

    Returns:
        Dictionary with city, state, location_raw, date_display
    """
    result = {
        'city': '',
        'state': '',
        'location_raw': '',
        'date_display': '',
    }

    try:
        text_content = await card.inner_text()
        lines = text_content.split('\n')

        for line in lines:
            line = line.strip()

            # Skip empty lines and lines that are clearly not location
            if not line or len(line) < 3:
                continue

            # Date patterns - check first to avoid confusing with location
            if re.search(r'(Hoje|Ontem|\d{1,2}\s+de\s+\w+,?\s*\d{0,2}:?\d{0,2})', line, re.I):
                if not result['date_display']:
                    result['date_display'] = line
                continue

            # Location patterns:
            # "Belo Horizonte, Santa Tereza" or "Belo Horizonte - MG" or "City, Neighborhood"
            # Must have comma or dash, and reasonable length
            if not result['location_raw']:
                # Pattern 1: "City, Neighborhood" format (common on OLX)
                if re.match(r'^[A-Za-zÀ-ú\s]+,\s*[A-Za-zÀ-ú\s]+$', line):
                    parts = line.split(',')
                    result['city'] = parts[0].strip()
                    result['state'] = ''  # No state in this format
                    result['location_raw'] = line
                # Pattern 2: "City - ST" format
                elif re.match(r'^[A-Za-zÀ-ú\s]+-\s*[A-Z]{2}$', line):
                    city, state, raw = parse_location(line)
                    result['city'] = city
                    result['state'] = state
                    result['location_raw'] = raw

    except Exception:
        pass

    return result


async def extract_ad_card(card: Locator, base_url: str = 'https://www.olx.com.br') -> PropertyAd:
    """Extract all data from a single ad card.

    Args:
        card: Locator for the ad card element
        base_url: Base URL for resolving relative URLs

    Returns:
        PropertyAd model with extracted data
    """
    # Extract URL - the card might be an <a> tag itself or contain one
    url = await card.get_attribute('href') or ''

    # If not directly on card, look for first link inside
    if not url:
        try:
            link = card.locator('a[href*="/imoveis/"]').first
            if await link.count() > 0:
                url = await link.get_attribute('href') or ''
        except Exception:
            pass

    # Resolve relative URLs
    if url and not url.startswith('http'):
        url = f'{base_url}{url}'

    # Extract title
    title = ''
    try:
        title_el = card.locator(AdCardSelectors.TITLE).first
        if await title_el.count() > 0:
            title = await title_el.inner_text()
            title = title.strip()
    except Exception:
        pass

    # Extract metadata
    meta = await extract_meta_row(card)

    # Extract prices
    prices = await extract_prices(card)

    # Extract location and date
    loc_date = await extract_location_date(card)

    # Extract images
    images = await extract_images(card)

    # Check for sponsored badge
    is_sponsored = False
    try:
        sponsored = card.locator('[class*="Impulsionado"], [class*="sponsored"]')
        is_sponsored = await sponsored.count() > 0
    except Exception:
        pass

    # Handle case where we couldn't extract a price_formatted
    if not prices['price_formatted']:
        prices['price_formatted'] = 'N/A'

    return PropertyAd(
        url=url,
        title=title or 'Untitled',
        bedrooms=meta['bedrooms'],
        area_m2=meta['area_m2'],
        bathrooms=meta['bathrooms'],
        garages=meta['garages'],
        advertiser_type=meta['advertiser_type'],
        price=prices['price'],
        price_formatted=prices['price_formatted'],
        old_price_formatted=prices['old_price_formatted'],
        iptu=prices['iptu'],
        condominio=prices['condominio'],
        city=loc_date['city'] or 'Unknown',
        state=loc_date['state'] or 'XX',
        location_raw=loc_date['location_raw'] or 'Unknown',
        date_display=loc_date['date_display'] or '',
        is_sponsored=is_sponsored,
        image_urls=images,
    )


async def extract_all_ads(page: Page) -> list[PropertyAd]:
    """Extract all ad cards from the current results page.

    Args:
        page: Playwright page instance

    Returns:
        List of PropertyAd objects
    """
    ads = []

    try:
        # Wait for results container
        await page.wait_for_selector(OLXSelectors.RESULTS_CONTAINER, timeout=10000)

        # Get all ad cards
        cards = page.locator(OLXSelectors.AD_CARD)
        count = await cards.count()

        for i in range(count):
            card = cards.nth(i)
            ad = await extract_ad_card(card)
            ads.append(ad)

    except Exception as e:
        print(f"Error extracting ads: {e}")

    return ads
