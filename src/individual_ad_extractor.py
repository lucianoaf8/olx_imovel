"""Individual ad page extractor for OLX Brazil property listings.

Extracts complete property data from individual ad pages, including:
- Full description
- All images from gallery
- Property features and amenities
- Advertiser information
- Complete location data
"""

import re
from datetime import datetime
from typing import Optional
from playwright.async_api import Page

from .models import PropertyAd


# CSS selectors for individual ad pages (using class prefix patterns)
class AdPageSelectors:
    """Selectors for individual ad page elements."""

    # Main content container
    AD_CONTAINER = 'main, [class^="AdDetails"], [class*="ad-details"]'

    # Title - usually in h1
    TITLE = 'h1, [class^="AdTitle"], [data-testid="ad-title"]'

    # Price section
    PRICE_CONTAINER = '[class*="price"], [class*="Price"]'
    MAIN_PRICE = 'h2:has-text("R$"), [class*="price"] h2, [class*="Price"] span:has-text("R$")'

    # Description
    DESCRIPTION = '[class*="description"], [class*="Description"], [data-testid="ad-description"]'

    # Property attributes (quartos, banheiros, etc)
    ATTRIBUTES_CONTAINER = '[class*="detail"], [class*="Details"], [class*="attributes"]'
    ATTRIBUTE_ITEM = '[class*="item"], [class*="Item"], span:has-text("quarto"), span:has-text("m²")'

    # Features/amenities
    FEATURES_SECTION = '[class*="features"], [class*="Features"], [class*="amenities"]'
    FEATURE_ITEM = 'li, [class*="item"], [class*="tag"]'

    # Image gallery
    GALLERY_CONTAINER = '[class*="gallery"], [class*="Gallery"], [class*="carousel"], [class*="Carousel"]'
    GALLERY_IMAGE = 'img[src*="olx"], img[src*="img.olx"]'
    THUMBNAIL = '[class*="thumb"], [class*="Thumb"]'

    # Location section
    LOCATION_SECTION = '[class*="location"], [class*="Location"], [class*="address"]'
    CEP_PATTERN = r'\d{5}-?\d{3}'

    # Advertiser info
    ADVERTISER_SECTION = '[class*="seller"], [class*="Seller"], [class*="advertiser"], [class*="UserInfo"]'
    ADVERTISER_NAME = '[class*="name"], [class*="Name"]'
    ADVERTISER_SINCE = '[class*="since"], [class*="Since"], [class*="member"]'

    # Contact buttons
    PHONE_BUTTON = 'button:has-text("Ligar"), button:has-text("telefone"), [class*="phone"]'
    WHATSAPP_BUTTON = 'button:has-text("WhatsApp"), [class*="whatsapp"], [class*="Whatsapp"]'

    # Ad metadata
    AD_ID = '[class*="adid"], [class*="AdId"], [class*="ad-code"]'
    PUBLISH_DATE = '[class*="date"], [class*="Date"], [class*="publish"], time'
    VIEWS_COUNT = '[class*="views"], [class*="Views"], [class*="view-count"]'


def parse_price_value(text: str) -> Optional[int]:
    """Extract integer price from formatted string."""
    if not text:
        return None
    cleaned = re.sub(r'[^\d]', '', text)
    return int(cleaned) if cleaned else None


def extract_ad_id_from_url(url: str) -> Optional[str]:
    """Extract OLX ad ID from URL."""
    # Pattern: URL ends with -XXXXXXXXXX (numeric ID)
    match = re.search(r'-(\d{8,12})(?:\?|$)', url)
    return match.group(1) if match else None


async def extract_full_description(page: Page) -> Optional[str]:
    """Extract the complete property description text.

    The description on OLX pages appears after "Código do anúncio:" and before
    "Ver descrição completa" or "Localização" sections.

    Args:
        page: Playwright page instance on individual ad page

    Returns:
        Full description text or None
    """
    try:
        # Get full body text for pattern-based extraction
        body_text = await page.locator('body').inner_text()
        lines = body_text.split('\n')

        # Strategy 1: Find description between "Código do anúncio" and "Ver descrição completa" or "Localização"
        description_lines = []
        in_description = False
        codigo_pattern = re.compile(r'Código do anúncio', re.I)

        for i, line in enumerate(lines):
            line = line.strip()

            # Start marker: after "Código do anúncio: XXXXX"
            if codigo_pattern.search(line) and not in_description:
                in_description = True
                continue

            # End markers
            if in_description:
                # Stop at these markers
                if any(marker in line for marker in [
                    'Ver descrição completa',
                    'Localização',
                    'Detalhes',
                    'Características do imóvel',
                    'ÁREA ÚTIL',
                    'Também podem te interessar',
                ]):
                    break

                # Skip empty lines at the beginning
                if not description_lines and not line:
                    continue

                # Collect description lines
                if line:
                    description_lines.append(line)

        if description_lines:
            description = '\n'.join(description_lines)
            # Clean up but preserve line breaks for readability
            description = re.sub(r'\n{3,}', '\n\n', description)
            if len(description) > 30:
                return description.strip()

        # Strategy 2: Try CSS selectors for description container
        selectors = [
            '[data-testid="ad-description"]',
            '[data-cy="ad-description"]',
            '[class*="AdDescription"]',
            '[class*="ad-description"]',
            '[class*="AdViewDescription"]',
            'section:has(h2:has-text("Descrição")) div',
        ]

        for selector in selectors:
            try:
                el = page.locator(selector).first
                if await el.count() > 0:
                    text = await el.inner_text()
                    text = text.strip()
                    # Filter out sections that are clearly not descriptions
                    skip_indicators = [
                        'cookie', 'aceitar', 'navegando', 'política',
                        'termos', 'login', 'entrar', 'cadastr',
                    ]
                    if len(text) > 30 and not any(skip in text.lower() for skip in skip_indicators):
                        return text
            except Exception:
                continue

        # Strategy 3: Look for longer text blocks that look like descriptions
        # Property descriptions often contain specific keywords
        property_keywords = ['quarto', 'suíte', 'sala', 'cozinha', 'banheiro',
                           'garagem', 'vaga', 'área', 'piso', 'armário',
                           'varanda', 'condomínio', 'elevador', 'portaria']

        best_match = None
        best_score = 0

        for i, line in enumerate(lines):
            # Look for substantial blocks of text
            if len(line) > 100:
                # Score based on property-related keywords
                score = sum(1 for kw in property_keywords if kw.lower() in line.lower())
                if score > best_score:
                    best_score = score
                    best_match = line

        if best_match and best_score >= 2:
            return best_match

    except Exception:
        pass

    return None


async def extract_all_gallery_images(page: Page) -> list[str]:
    """Extract ALL image URLs from the ad gallery (not related ads).

    Strategy:
    1. Find the main ad gallery container (before "related ads" section)
    2. Click through gallery thumbnails to load all images
    3. Extract all unique image URLs from the gallery

    Args:
        page: Playwright page instance

    Returns:
        List of unique image URLs from the main ad gallery
    """
    urls = set()

    try:
        # First, try to find and click through the gallery to load all images
        # OLX shows "+N" indicator for additional images
        await _click_through_gallery(page)

        # Method 1: Find main gallery container (exclude related ads sections)
        # The main gallery is typically before any "Também podem te interessar" or "Similares" sections
        main_content_selectors = [
            # Main ad container selectors
            'main > section:first-of-type',
            '[class*="AdView"]:not([class*="Similar"])',
            '[class*="ad-view"]:not([class*="similar"])',
            'article:first-of-type',
        ]

        gallery_found = False
        for selector in main_content_selectors:
            container = page.locator(selector).first
            if await container.count() > 0:
                # Look for images within this container
                gallery_imgs = container.locator('img[src*="img.olx.com.br/images/"]')
                img_count = await gallery_imgs.count()

                if img_count > 0:
                    gallery_found = True
                    for i in range(img_count):
                        src = await gallery_imgs.nth(i).get_attribute('src')
                        if src:
                            urls.add(_normalize_image_url(src))

                        # Also check srcset
                        srcset = await gallery_imgs.nth(i).get_attribute('srcset')
                        if srcset:
                            for part in srcset.split(','):
                                url_part = part.strip().split()[0]
                                if 'img.olx.com.br/images/' in url_part:
                                    urls.add(_normalize_image_url(url_part))
                    break

        # Method 2: Look for gallery/carousel specifically
        if not gallery_found or len(urls) < 3:
            gallery_selectors = [
                '[class*="Gallery"]:not([class*="Similar"])',
                '[class*="gallery"]:not([class*="similar"])',
                '[class*="Carousel"]:not([class*="Similar"])',
                '[class*="carousel"]:not([class*="similar"])',
                '[class*="ImageGallery"]',
                '[class*="AdPhoto"]',
                '[class*="ad-photo"]',
            ]

            for selector in gallery_selectors:
                gallery = page.locator(selector).first
                if await gallery.count() > 0:
                    gallery_imgs = gallery.locator('img[src*="img.olx.com.br"]')
                    img_count = await gallery_imgs.count()

                    for i in range(img_count):
                        src = await gallery_imgs.nth(i).get_attribute('src')
                        if src and 'img.olx.com.br/images/' in src:
                            urls.add(_normalize_image_url(src))

        # Method 3: Fallback - get images from top of page only (before "Também podem")
        if len(urls) < 3:
            body_html = await page.content()

            # Find position of "related ads" section
            cutoff_markers = [
                'Também podem te interessar',
                'Similares a este anúncio',
                'Produtos para sua casa',
            ]

            cutoff_pos = len(body_html)
            for marker in cutoff_markers:
                pos = body_html.find(marker)
                if pos > 0 and pos < cutoff_pos:
                    cutoff_pos = pos

            # Only search for images before the cutoff
            main_html = body_html[:cutoff_pos]

            # Extract image URLs from HTML
            img_pattern = r'img\.olx\.com\.br/images/[a-zA-Z0-9/]+\.(?:jpg|jpeg|webp|png)'
            matches = re.findall(img_pattern, main_html)
            for match in matches:
                urls.add(f"https://{match}")

        # Method 4: Background images in main content
        elements = page.locator('main [style*="background-image"], article [style*="background-image"]')
        el_count = await elements.count()

        for i in range(min(el_count, 30)):
            style = await elements.nth(i).get_attribute('style')
            if style:
                match = re.search(r'url\(["\']?(https?://img\.olx[^"\')\s]+)["\']?\)', style)
                if match and '/images/' in match.group(1):
                    urls.add(_normalize_image_url(match.group(1)))

    except Exception as e:
        pass

    # Filter and deduplicate
    filtered_urls = []
    seen_ids = set()

    for url in urls:
        # Skip non-image URLs
        if not any(ext in url.lower() for ext in ['.jpg', '.jpeg', '.webp', '.png']):
            continue

        # Extract image ID to avoid duplicates (same image, different sizes)
        img_id_match = re.search(r'/images/(\d+/\d+)', url)
        if img_id_match:
            img_id = img_id_match.group(1)
            if img_id not in seen_ids:
                seen_ids.add(img_id)
                filtered_urls.append(url)
        else:
            filtered_urls.append(url)

    return filtered_urls


def _normalize_image_url(url: str) -> str:
    """Normalize image URL to get full-size version."""
    # Remove thumbnail size prefixes
    url = url.replace('thumbs200x150/', '')
    url = url.replace('thumbs700x500/', '')
    url = url.replace('thumbs100x100/', '')
    return url


async def _click_through_gallery(page: Page) -> None:
    """Click through gallery to load all images (OLX lazy loads)."""
    try:
        # Look for next/arrow buttons in gallery
        next_buttons = [
            '[class*="gallery"] [class*="next"]',
            '[class*="Gallery"] [class*="Next"]',
            '[class*="carousel"] [class*="next"]',
            'button[aria-label*="próxim"]',
            'button[aria-label*="next"]',
            '[class*="arrow-right"]',
            '[class*="ArrowRight"]',
        ]

        for selector in next_buttons:
            btn = page.locator(selector).first
            if await btn.count() > 0 and await btn.is_visible():
                # Click through up to 20 times to load all images
                for _ in range(20):
                    try:
                        if await btn.is_visible():
                            await btn.click()
                            await page.wait_for_timeout(200)
                        else:
                            break
                    except Exception:
                        break
                break

        # Also try clicking on thumbnail strip to load images
        thumbnails = page.locator('[class*="thumb"] img, [class*="Thumb"] img')
        thumb_count = await thumbnails.count()

        for i in range(min(thumb_count, 20)):
            try:
                thumb = thumbnails.nth(i)
                if await thumb.is_visible():
                    await thumb.click()
                    await page.wait_for_timeout(100)
            except Exception:
                continue

    except Exception:
        pass


async def extract_property_attributes(page: Page) -> dict:
    """Extract property attributes (bedrooms, bathrooms, area, etc).

    Args:
        page: Playwright page instance

    Returns:
        Dictionary with attribute values
    """
    result = {
        'bedrooms': None,
        'bathrooms': None,
        'suites': None,
        'area_m2': None,
        'garages': None,
    }

    try:
        # Get all text content and look for patterns
        text = await page.locator('body').inner_text()
        lines = text.split('\n')

        for line in lines:
            line_lower = line.strip().lower()

            # Bedrooms: "3 quartos", "3 quarto"
            if 'quarto' in line_lower and result['bedrooms'] is None:
                match = re.search(r'(\d+)\s*quarto', line_lower)
                if match:
                    result['bedrooms'] = int(match.group(1))

            # Bathrooms: "2 banheiros", "2 banheiro"
            if 'banheiro' in line_lower and result['bathrooms'] is None:
                match = re.search(r'(\d+)\s*banheiro', line_lower)
                if match:
                    result['bathrooms'] = int(match.group(1))

            # Suites: "1 suíte", "2 suítes"
            if 'suíte' in line_lower and result['suites'] is None:
                match = re.search(r'(\d+)\s*suíte', line_lower)
                if match:
                    result['suites'] = int(match.group(1))

            # Area: "116 m²", "116m²", "116 metros"
            if ('m²' in line_lower or 'metro' in line_lower) and result['area_m2'] is None:
                match = re.search(r'(\d+)\s*m[²2]?|(\d+)\s*metro', line_lower)
                if match:
                    result['area_m2'] = int(match.group(1) or match.group(2))

            # Garages: "2 vagas", "2 vaga", "1 garagem"
            if ('vaga' in line_lower or 'garagem' in line_lower) and result['garages'] is None:
                match = re.search(r'(\d+)\s*vaga|(\d+)\s*garagem', line_lower)
                if match:
                    result['garages'] = int(match.group(1) or match.group(2))

    except Exception:
        pass

    return result


async def extract_property_features(page: Page) -> tuple[list[str], list[str]]:
    """Extract property and condo features/amenities.

    OLX shows features in structured sections:
    - "Características do imóvel" (Property features)
    - "Características do condomínio" (Condo features)

    Args:
        page: Playwright page instance

    Returns:
        Tuple of (property_features, condo_features)
    """
    property_features = []
    condo_features = []

    try:
        # Common property features in Portuguese
        property_keywords = [
            'Mobiliado', 'Ar condicionado', 'Churrasqueira', 'Piscina',
            'Varanda', 'Aquecimento', 'Internet', 'Tv a cabo',
            'Armários', 'Área de serviço', 'Quarto de serviço',
        ]

        # Common condo features
        condo_keywords = [
            'Portaria', 'Porteiro', 'Academia', 'Elevador', 'Piscina',
            'Salão de festas', 'Segurança', 'Condomínio fechado',
            'Área murada', 'Portão eletrônico', 'Permitido animais',
        ]

        # Get body text and cut off at "related ads" section to avoid false positives
        body_text = await page.locator('body').inner_text()

        # Find cutoff position (before related ads and footer)
        cutoff_markers = [
            'Também podem te interessar',
            'Similares a este anúncio',
            'Produtos para sua casa',
            'Dicas de segurança',  # Footer section
            '© Bom Negócio',  # Footer copyright
        ]

        cutoff_pos = len(body_text)
        for marker in cutoff_markers:
            pos = body_text.find(marker)
            if pos > 0 and pos < cutoff_pos:
                cutoff_pos = pos

        # Only scan main ad content (before related ads/footer)
        main_content = body_text[:cutoff_pos]
        lines = main_content.split('\n')

        # Strategy 1: Extract from structured sections
        # Look for "Características do imóvel" and "Características do condomínio"
        in_property_section = False
        in_condo_section = False

        for i, line in enumerate(lines):
            line_stripped = line.strip()

            # Section markers
            if 'Características do imóvel' in line_stripped:
                in_property_section = True
                in_condo_section = False
                continue
            elif 'Características do condomínio' in line_stripped:
                in_condo_section = True
                in_property_section = False
                continue
            elif line_stripped in ['Detalhes', 'Localização', 'Ver descrição completa']:
                # End of features sections
                in_property_section = False
                in_condo_section = False
                continue

            # Extract features from appropriate section
            if in_property_section:
                for keyword in property_keywords:
                    if keyword.lower() == line_stripped.lower() and keyword not in property_features:
                        property_features.append(keyword)
            elif in_condo_section:
                for keyword in condo_keywords:
                    if keyword.lower() == line_stripped.lower() and keyword not in condo_features:
                        condo_features.append(keyword)

        # Strategy 2: CSS selectors (backup if Strategy 1 didn't find features)
        if not property_features and not condo_features:
            features_selectors = [
                '[class*="features"]',
                '[class*="Features"]',
                '[class*="amenities"]',
                'section:has(h2:has-text("Detalhes"))',
            ]

            for selector in features_selectors:
                section = page.locator(selector).first
                if await section.count() > 0:
                    text = await section.inner_text()

                    # Only scan text before cutoff markers
                    for marker in cutoff_markers:
                        if marker in text:
                            text = text[:text.find(marker)]

                    # Check for property features
                    for keyword in property_keywords:
                        if keyword.lower() in text.lower() and keyword not in property_features:
                            property_features.append(keyword)

                    # Check for condo features
                    for keyword in condo_keywords:
                        if keyword.lower() in text.lower() and keyword not in condo_features:
                            condo_features.append(keyword)

    except Exception:
        pass

    # Remove duplicates while preserving order
    property_features = list(dict.fromkeys(property_features))
    condo_features = list(dict.fromkeys(condo_features))

    return property_features, condo_features


async def extract_pricing_info(page: Page) -> dict:
    """Extract all pricing information from the ad page.

    Args:
        page: Playwright page instance

    Returns:
        Dictionary with price, iptu, condominio, old_price
    """
    result = {
        'price': None,
        'price_formatted': '',
        'old_price': None,
        'old_price_formatted': None,
        'iptu': None,
        'condominio': None,
    }

    try:
        text = await page.locator('body').inner_text()
        lines = text.split('\n')

        # Track if we just saw a label (for multi-line format)
        looking_for_condominio = False
        looking_for_iptu = False

        for i, line in enumerate(lines):
            line = line.strip()

            # Main price - R$ X.XXX (first occurrence, not IPTU/Condo)
            if 'R$' in line and not result['price_formatted']:
                # Skip if it's clearly IPTU or Condomínio related
                if 'IPTU' not in line and 'Condomínio' not in line and 'mês' not in line:
                    # Check previous line isn't a label
                    prev_line = lines[i-1].strip() if i > 0 else ''
                    if 'Condomínio' not in prev_line and 'IPTU' not in prev_line:
                        result['price_formatted'] = line
                        result['price'] = parse_price_value(line)
                        continue

            # Multi-line format: "Condomínio" on one line, "R$ 400 / mês" on next
            if line == 'Condomínio' or line.startswith('Condomínio'):
                looking_for_condominio = True
                # Check if value is on same line
                match = re.search(r'R\$\s*([\d.,]+)', line)
                if match:
                    result['condominio'] = parse_price_value(match.group(1))
                    looking_for_condominio = False
                continue

            if looking_for_condominio and 'R$' in line:
                result['condominio'] = parse_price_value(line)
                looking_for_condominio = False
                continue

            # Multi-line format: "IPTU" on one line, "R$ 188" on next
            if line == 'IPTU' or line.startswith('IPTU'):
                looking_for_iptu = True
                # Check if value is on same line
                match = re.search(r'R\$\s*([\d.,]+)', line)
                if match:
                    result['iptu'] = parse_price_value(match.group(1))
                    looking_for_iptu = False
                continue

            if looking_for_iptu and 'R$' in line:
                result['iptu'] = parse_price_value(line)
                looking_for_iptu = False
                continue

            # Reset flags if we hit non-price text
            if looking_for_condominio and 'R$' not in line and line:
                looking_for_condominio = False
            if looking_for_iptu and 'R$' not in line and line:
                looking_for_iptu = False

    except Exception:
        pass

    return result


async def extract_location_info(page: Page) -> dict:
    """Extract location details from the ad page.

    Args:
        page: Playwright page instance

    Returns:
        Dictionary with city, state, neighborhood, address, cep
    """
    result = {
        'city': '',
        'state': '',
        'neighborhood': None,
        'zone': None,
        'address': None,
        'cep': None,
        'location_raw': '',
    }

    try:
        url = page.url

        # Extract state from URL first (most reliable)
        # Multiple patterns to catch state

        # Pattern 1: /estado-mg/
        state_match = re.search(r'/estado-([a-z]{2})/', url, re.I)
        if state_match:
            result['state'] = state_match.group(1).upper()

        # Pattern 2: Subdomain - mg.olx.com.br
        if not result['state'] and '.olx.com.br' in url:
            subdomain_match = re.match(r'https?://([a-z]{2})\.olx\.com\.br', url, re.I)
            if subdomain_match:
                state_code = subdomain_match.group(1).upper()
                # Validate it's a real state code (not 'www')
                valid_states = ['AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO',
                               'MA', 'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI',
                               'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO']
                if state_code in valid_states:
                    result['state'] = state_code

        # Extract city/region from URL
        region_match = re.search(r'/([a-z-]+)-e-regiao/', url, re.I)
        if region_match:
            result['city'] = region_match.group(1).replace('-', ' ').title()

        # Look for location section on page
        location_selectors = [
            '[class*="location"]',
            '[class*="Location"]',
            '[class*="address"]',
            'section:has(h2:has-text("Localização"))',
        ]

        for selector in location_selectors:
            section = page.locator(selector).first
            if await section.count() > 0:
                text = await section.inner_text()
                result['location_raw'] = text.strip()[:200]

                # Extract CEP (formats: 31035540, 31035-540, or 31.035-540)
                cep_match = re.search(r'(\d{5})-?(\d{3})', text)
                if cep_match:
                    result['cep'] = f"{cep_match.group(1)}-{cep_match.group(2)}"
                else:
                    # Try 8-digit format without separator
                    cep_match = re.search(r'(\d{8})', text)
                    if cep_match:
                        cep = cep_match.group(1)
                        result['cep'] = f"{cep[:5]}-{cep[5:]}"

                # Parse city/state from text
                lines = text.split('\n')
                for line in lines:
                    line = line.strip()
                    # City - State pattern
                    if re.match(r'^[A-Za-zÀ-ú\s]+-\s*[A-Z]{2}$', line):
                        parts = line.split('-')
                        if not result['city']:
                            result['city'] = parts[0].strip()
                        if not result['state']:
                            result['state'] = parts[1].strip()[:2]
                    # City, Neighborhood pattern
                    elif ',' in line and len(line) < 100:
                        parts = line.split(',')
                        if len(parts) >= 2:
                            if not result['city']:
                                result['city'] = parts[0].strip()
                            if not result['neighborhood']:
                                result['neighborhood'] = parts[1].strip()
                break

        # Also try to get neighborhood from page text
        if not result['neighborhood']:
            body_text = await page.locator('body').inner_text()
            # Look for common neighborhood patterns
            hood_match = re.search(r'(?:bairro|localização)[:\s]*([A-Za-zÀ-ú\s]+)', body_text, re.I)
            if hood_match:
                result['neighborhood'] = hood_match.group(1).strip()[:50]

    except Exception:
        pass

    # Clean up neighborhood - remove extra text after newlines or common suffixes
    if result['neighborhood']:
        # Take only first line
        result['neighborhood'] = result['neighborhood'].split('\n')[0].strip()
        # Remove common suffixes
        for suffix in ['Bel', 'Código do anúncio', 'Código', 'Ver mapa', 'CEP']:
            if result['neighborhood'].endswith(suffix):
                result['neighborhood'] = result['neighborhood'][:-len(suffix)].strip()
        # Remove trailing special characters
        result['neighborhood'] = re.sub(r'[\s\-,]+$', '', result['neighborhood'])

    return result


async def extract_advertiser_info(page: Page) -> dict:
    """Extract advertiser/seller information.

    OLX advertiser section structure (from page text):
    - "PROFISSIONAL" or "PARTICULAR" (type)
    - "Name Here" (advertiser name, line after type)
    - "Nível" / "Básico" (level info - skip)
    - "Na OLX desde outubro de 2021" (since date)

    Args:
        page: Playwright page instance

    Returns:
        Dictionary with advertiser details
    """
    result = {
        'advertiser_type': None,
        'advertiser_name': None,
        'advertiser_since': None,
        'phone_available': False,
        'whatsapp_available': False,
    }

    try:
        # Check for phone button - look for "Exibir telefone" or phone number pattern
        phone_selectors = [
            'button:has-text("Ligar")',
            'button:has-text("telefone")',
            'button:has-text("Exibir telefone")',
            '[class*="phone"]',
            'a[href^="tel:"]',
        ]
        for sel in phone_selectors:
            phone = page.locator(sel)
            if await phone.count() > 0:
                result['phone_available'] = True
                break

        # Check for WhatsApp button
        whatsapp = page.locator('button:has-text("WhatsApp"), [class*="whatsapp"], [class*="Whatsapp"]')
        result['whatsapp_available'] = await whatsapp.count() > 0

        # Get full body text for pattern-based extraction
        body_text = await page.locator('body').inner_text()
        lines = body_text.split('\n')

        # Strategy 1: Find advertiser type and name from text patterns
        # Look for "PROFISSIONAL" or "PARTICULAR" followed by advertiser name
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            line_upper = line_stripped.upper()

            # Advertiser type - exact match on its own line
            if line_upper == 'PROFISSIONAL' and not result['advertiser_type']:
                result['advertiser_type'] = 'Profissional'
                # Next non-empty line is usually the advertiser name
                for j in range(i + 1, min(i + 5, len(lines))):
                    next_line = lines[j].strip()
                    if next_line and next_line not in ['Nível', 'Básico', 'Intermediário', 'Avançado']:
                        # Skip level indicators and get the actual name
                        if not any(skip in next_line.lower() for skip in [
                            'nível', 'básico', 'intermediário', 'avançado',
                            'saiba mais', 'desde', 'perfil', 'verificad'
                        ]):
                            result['advertiser_name'] = next_line
                            break

            elif line_upper == 'PARTICULAR' and not result['advertiser_type']:
                result['advertiser_type'] = 'Particular'
                # Next non-empty line is usually the advertiser name
                for j in range(i + 1, min(i + 5, len(lines))):
                    next_line = lines[j].strip()
                    if next_line and next_line not in ['Nível', 'Básico', 'Intermediário', 'Avançado']:
                        if not any(skip in next_line.lower() for skip in [
                            'nível', 'básico', 'intermediário', 'avançado',
                            'saiba mais', 'desde', 'perfil', 'verificad'
                        ]):
                            result['advertiser_name'] = next_line
                            break

            # Advertiser since - "Na OLX desde outubro de 2021" or "Na OLX desde 2020"
            if 'olx desde' in line_stripped.lower():
                # Extract full date: "outubro de 2021" or just year "2020"
                since_match = re.search(r'desde\s+(.+?)$', line_stripped, re.I)
                if since_match:
                    result['advertiser_since'] = since_match.group(1).strip()

        # Strategy 2: Try CSS selectors for advertiser section
        if not result['advertiser_type'] or not result['advertiser_name']:
            advertiser_selectors = [
                '[class*="seller"]',
                '[class*="Seller"]',
                '[class*="advertiser"]',
                '[class*="UserInfo"]',
                '[class*="profile"]',
                '[class*="Profile"]',
            ]

            for selector in advertiser_selectors:
                section = page.locator(selector).first
                if await section.count() > 0:
                    text = await section.inner_text()

                    # Advertiser type (if not already found)
                    if not result['advertiser_type']:
                        if 'particular' in text.lower():
                            result['advertiser_type'] = 'Particular'
                        elif 'profissional' in text.lower():
                            result['advertiser_type'] = 'Profissional'

                    # Advertiser since (if not already found)
                    if not result['advertiser_since']:
                        since_match = re.search(r'desde\s+(.+?)(?:\n|$)', text, re.I)
                        if since_match:
                            result['advertiser_since'] = since_match.group(1).strip()
                    break

    except Exception:
        pass

    return result


async def extract_ad_metadata(page: Page) -> dict:
    """Extract ad metadata (ID, dates, views).

    Args:
        page: Playwright page instance

    Returns:
        Dictionary with metadata
    """
    result = {
        'ad_id': None,
        'date_published': None,
        'date_display': '',
        'views': None,
        'favorites': None,
        'is_sponsored': False,
    }

    try:
        # Extract AD ID from URL
        result['ad_id'] = extract_ad_id_from_url(page.url)

        # Look for publication date - try selectors first
        date_selectors = [
            '[class*="date"]',
            '[class*="Date"]',
            'time',
            '[class*="publish"]',
        ]

        for selector in date_selectors:
            el = page.locator(selector).first
            if await el.count() > 0:
                text = await el.inner_text()
                result['date_display'] = text.strip()

                # Try to extract actual date
                date_match = re.search(r'(\d{1,2})\s+de\s+(\w+)', text, re.I)
                if date_match:
                    result['date_published'] = text.strip()
                break

        # Fallback: Search for date pattern in body text
        # Format: "25/11 às 09:26" or "25/11/2025, 10:57"
        if not result['date_display']:
            body_text = await page.locator('body').inner_text()

            # Pattern 1: "25/11 às 09:26"
            date_match = re.search(r'(\d{1,2}/\d{1,2})\s*às\s*(\d{1,2}:\d{2})', body_text)
            if date_match:
                result['date_display'] = f"{date_match.group(1)} às {date_match.group(2)}"
                result['date_published'] = result['date_display']
            else:
                # Pattern 2: "25/11/2025, 10:57"
                date_match = re.search(r'(\d{1,2}/\d{1,2}/\d{4}),?\s*(\d{1,2}:\d{2})', body_text)
                if date_match:
                    result['date_display'] = f"{date_match.group(1)}, {date_match.group(2)}"
                    result['date_published'] = result['date_display']
                else:
                    # Pattern 3: "Hoje, 14:28" or "Hoje às 14:28"
                    date_match = re.search(r'(Hoje),?\s*(?:às\s*)?(\d{1,2}:\d{2})', body_text, re.I)
                    if date_match:
                        result['date_display'] = f"Hoje, {date_match.group(2)}"
                        result['date_published'] = result['date_display']

        # Check for sponsored badge
        sponsored = page.locator('[class*="Impulsionado"], [class*="sponsored"], [class*="promoted"]')
        result['is_sponsored'] = await sponsored.count() > 0

        # Views count
        views_el = page.locator('[class*="views"], [class*="Views"]').first
        if await views_el.count() > 0:
            text = await views_el.inner_text()
            match = re.search(r'(\d+)', text.replace('.', '').replace(',', ''))
            if match:
                result['views'] = int(match.group(1))

    except Exception:
        pass

    return result


async def is_blocked_page(page: Page) -> bool:
    """Check if the page shows a blocked/captcha message."""
    try:
        # Check page title first
        title = await page.title()
        title_lower = title.lower()
        if any(ind in title_lower for ind in ['blocked', 'captcha', 'denied', 'error']):
            print(f"    [DEBUG] Blocked by title: {title}")
            return True

        # Get body text (limit to first 5000 chars for speed)
        body_text = await page.locator('body').inner_text()
        body_text = body_text[:5000].lower()

        # Specific blocked patterns (avoid false positives)
        blocked_patterns = [
            'sorry, you have been blocked',
            'access denied',
            'please complete the security check',
            'verify you are human',
            'cloudflare',
            'just a moment',
        ]

        for pattern in blocked_patterns:
            if pattern in body_text:
                print(f"    [DEBUG] Blocked by pattern: {pattern}")
                return True

        return False
    except Exception as e:
        print(f"    [DEBUG] Error checking blocked: {e}")
        return False


async def extract_individual_ad(page: Page, url: str) -> Optional[PropertyAd]:
    """Extract complete data from an individual ad page.

    This is the main function that combines all extraction methods.

    Args:
        page: Playwright page instance (should already be on the ad page)
        url: The ad URL

    Returns:
        PropertyAd with complete extracted data, or None if page is blocked
    """
    errors = []

    # Try to dismiss cookie consent or other overlays
    try:
        # Common cookie consent buttons
        consent_buttons = [
            'button:has-text("Aceitar")',
            'button:has-text("Concordo")',
            'button:has-text("OK")',
            'button:has-text("Continuar")',
            '[class*="cookie"] button',
            '[class*="consent"] button',
            '[id*="cookie"] button',
        ]
        for selector in consent_buttons:
            btn = page.locator(selector).first
            if await btn.count() > 0 and await btn.is_visible():
                await btn.click()
                await page.wait_for_timeout(500)
                break
    except:
        pass

    # Check if page is blocked
    if await is_blocked_page(page):
        print("    [DEBUG] Page detected as blocked")
        return None

    # Debug: print page title
    try:
        page_title = await page.title()
        print(f"    [DEBUG] Page title: {page_title[:50]}...")
    except:
        pass

    # Extract title - try multiple selectors
    title = ''
    try:
        # Skip texts that are clearly not ad titles
        skip_patterns = [
            'olx', 'entrar', 'login', 'menu', 'buscar', 'cookie', 'consent',
            'privacy', 'opt out', 'personal information', 'aceitar', 'continuar',
            'navegando', 'política', 'termos',
        ]

        title_selectors = [
            'main h1',
            '[class*="AdTitle"]',
            '[class*="adtitle"]',
            '[data-testid="ad-title"]',
            'h1[class*="ad"]',
            'h1',
        ]

        for selector in title_selectors:
            el = page.locator(selector).first
            if await el.count() > 0:
                text = (await el.inner_text()).strip()
                # Filter out generic texts and cookie consent
                if text and len(text) > 10 and not any(
                    skip in text.lower() for skip in skip_patterns
                ):
                    title = text
                    break

        # Fallback: extract from page title
        if not title or len(title) < 10:
            page_title = await page.title()
            if page_title and ' - ' in page_title:
                # OLX titles are usually "Ad Title - OLX"
                title = page_title.split(' - ')[0].strip()

        # Final fallback: extract from URL slug
        if not title or len(title) < 10 or any(skip in title.lower() for skip in skip_patterns):
            url_slug = url.split('/')[-1].split('?')[0]
            # Remove the ID suffix (e.g., -1454919444)
            slug_parts = url_slug.rsplit('-', 1)
            if slug_parts and not slug_parts[0].isdigit():
                title = slug_parts[0].replace('-', ' ').title()

    except Exception as e:
        errors.append(f"Title extraction: {e}")

    # Extract description
    description = await extract_full_description(page)
    if not description:
        errors.append("Could not extract description")

    # Extract property attributes
    attributes = await extract_property_attributes(page)

    # Extract pricing
    pricing = await extract_pricing_info(page)
    if not pricing['price']:
        errors.append("Could not extract main price")

    # Extract location
    location = await extract_location_info(page)

    # Extract features
    property_features, condo_features = await extract_property_features(page)

    # Extract all images
    image_urls = await extract_all_gallery_images(page)

    # Extract advertiser info
    advertiser = await extract_advertiser_info(page)

    # Extract metadata
    metadata = await extract_ad_metadata(page)

    # Calculate total monthly if we have enough data
    total_monthly = None
    if pricing['price']:
        total_monthly = pricing['price']
        if pricing['condominio']:
            total_monthly += pricing['condominio']
        if pricing['iptu']:
            total_monthly += pricing['iptu']

    return PropertyAd(
        url=url,
        ad_id=metadata['ad_id'],
        title=title or 'Untitled',
        description=description,

        # Property attributes
        bedrooms=attributes['bedrooms'],
        bathrooms=attributes['bathrooms'],
        area_m2=attributes['area_m2'],
        garages=attributes['garages'],
        suites=attributes['suites'],

        # Pricing
        price=pricing['price'],
        price_formatted=pricing['price_formatted'] or 'N/A',
        old_price=pricing['old_price'],
        old_price_formatted=pricing['old_price_formatted'],
        iptu=pricing['iptu'],
        condominio=pricing['condominio'],
        total_monthly=total_monthly,

        # Location
        city=location['city'] or 'Unknown',
        state=location['state'] or 'XX',
        neighborhood=location['neighborhood'],
        zone=location['zone'],
        address=location['address'],
        cep=location['cep'],
        location_raw=location['location_raw'],

        # Features
        property_features=property_features,
        condo_features=condo_features,

        # Images
        image_urls=image_urls,
        image_count=len(image_urls),

        # Advertiser
        advertiser_type=advertiser['advertiser_type'],
        advertiser_name=advertiser['advertiser_name'],
        advertiser_since=advertiser['advertiser_since'],
        phone_available=advertiser['phone_available'],
        whatsapp_available=advertiser['whatsapp_available'],

        # Metadata
        date_published=metadata['date_published'],
        date_display=metadata['date_display'],
        views=metadata['views'],
        favorites=metadata['favorites'],
        is_sponsored=metadata['is_sponsored'],

        # Scrape metadata
        scraped_at=datetime.now(),
        extraction_success=len(errors) == 0,
        extraction_errors=errors,
    )
