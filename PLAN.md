# OLX Brazil Property Scraper - Implementation Plan

## Project Overview

**Goal**: Build an automated scraper for OLX Brazil property listings using Playwright (Python)
**Source Spec**: `chart_gpt.md` (DOM-based approach with stable selectors)
**Target**: Extract property ads with filters, location, pricing, attributes, and images

---

## Architecture

```
olx_scraper/
├── src/
│   ├── __init__.py
│   ├── scraper.py          # Main scraper class
│   ├── selectors.py        # CSS selectors & patterns
│   ├── extractors.py       # Data extraction functions
│   ├── filters.py          # Filter configuration & application
│   └── models.py           # Pydantic data models
├── tests/
│   ├── __init__.py
│   ├── test_selectors.py   # Selector validation tests
│   └── test_extraction.py  # Extraction accuracy tests
├── output/                  # Scraped data output
├── requirements.txt
├── config.yaml             # Scraper configuration
└── main.py                 # Entry point
```

---

## Phase 1: Core Infrastructure (Tasks 1-3)

### Task 1.1: Project Setup
- [ ] Create directory structure
- [ ] Initialize `requirements.txt`:
  ```
  playwright>=1.40.0
  pydantic>=2.0.0
  pyyaml>=6.0
  ```
- [ ] Create `config.yaml` for scraper settings

### Task 1.2: Data Models (`models.py`)
Define Pydantic models matching `chart_gpt.md` JSON schema:

```python
class PropertyAd:
    url: str
    title: str
    bedrooms: int | None
    area_m2: int | None
    bathrooms: int | None
    garages: int | None
    advertiser_type: str | None
    price: int | None
    price_formatted: str
    old_price_formatted: str | None
    iptu: int | None
    condominio: int | None
    city: str
    state: str
    location_raw: str
    date_display: str
    is_sponsored: bool
    image_urls: list[str]

class FilterConfig:
    tipo_imovel: list[str]
    preco_min: int | None
    preco_max: int | None
    quartos: list[int]
    banheiros: list[int]
    vagas: list[int]
    area_min: int | None
    area_max: int | None
    detalhes_imovel: list[str]
    tipo_anunciante: str

class ScrapedResult:
    breadcrumb: list[str]
    filters: FilterConfig
    ads: list[PropertyAd]
    total_results: int
    scraped_at: datetime
```

### Task 1.3: Selectors Module (`selectors.py`)
Implement resilient selector patterns from `chart_gpt.md`:

```python
class OLXSelectors:
    # Pattern-based (handles hash churn)
    FILTER_PANEL = '[class^="FilterBoxClodoview_filters__"]'
    RESULTS_CONTAINER = '[class^="AdListing_adListContainer__"]'
    AD_CARD_MEDIA = '[class^="AdCard_media__"]'

    # Stable semantic selectors
    BREADCRUMB_LIST = 'ol.olx-breadcrumb__list'
    AD_CARD = '.olx-adcard.olx-adcard__horizontal'

    # Text-based anchors for filters
    FILTER_LABELS = {
        'price': 'Preço',
        'rooms': 'Número de quartos',
        'bathrooms': 'Número de banheiros',
        'parking': 'Vagas na garagem',
        'area': 'Área',
        'property_type': 'Tipo do imóvel',
        'property_subtype': 'Subtipo do imóvel',
        'property_details': 'Detalhes do imóvel',
        'condo_details': 'Detalhes do condomínio',
        'advertiser_type': 'Tipo de anunciante',
    }
```

---

## Phase 2: Core Scraper (Tasks 4-6)

### Task 2.1: Filter Handler (`filters.py`)
Implement filter interaction using text anchors:

```python
async def find_filter_group(page, label_text: str) -> Locator:
    """Find filter section by heading text (stable anchor)"""
    filter_root = page.locator(OLXSelectors.FILTER_PANEL)
    sections = filter_root.locator('section, div')
    # Find section containing heading with label_text
    ...

async def set_range_filter(page, label: str, min_val: int, max_val: int):
    """Set min/max range filters (Preço, Área, etc.)"""
    group = await find_filter_group(page, label)
    await group.get_by_placeholder('Mínimo').fill(str(min_val))
    await group.get_by_placeholder('Máximo').fill(str(max_val))
    await group.get_by_role('button', name=re.compile(f'aplicar filtro {label}', re.I)).click()

async def set_discrete_filter(page, label: str, values: list[int]):
    """Set discrete option filters (quartos, banheiros, etc.)"""
    group = await find_filter_group(page, label)
    for val in values:
        button = group.get_by_role('button', name=str(val))
        await button.click()
```

### Task 2.2: Data Extractors (`extractors.py`)
Implement extraction functions per `chart_gpt.md` spec:

```python
async def extract_breadcrumb(page) -> list[str]:
    """Extract location hierarchy from breadcrumb"""
    items = page.locator(f'{OLXSelectors.BREADCRUMB_LIST} li')
    return [await item.inner_text() for item in await items.all()]

async def extract_ad_card(card: Locator) -> PropertyAd:
    """Extract all data from a single ad card"""
    # URL & Title
    url = await card.get_attribute('href')
    title = await card.locator('h2, h3').first.inner_text()

    # Property attributes (bedrooms, area, etc.)
    meta_items = await extract_meta_row(card)

    # Pricing
    price_data = await extract_prices(card)

    # Location & Date
    location_date = await extract_location_date(card)

    # Images
    images = await extract_images(card)

    return PropertyAd(...)

async def extract_images(card: Locator) -> list[str]:
    """Extract image URLs from card media section"""
    media = card.locator(OLXSelectors.AD_CARD_MEDIA)
    urls = set()

    # Direct img tags
    for img in await media.locator('img').all():
        src = await img.get_attribute('src')
        srcset = await img.get_attribute('srcset')
        if src: urls.add(src)
        if srcset: urls.update(parse_srcset(srcset))

    # Background images (fallback)
    for el in await media.locator('*').all():
        style = await el.get_attribute('style')
        if style and 'background-image' in style:
            urls.add(extract_url_from_style(style))

    return list(urls)
```

### Task 2.3: Main Scraper Class (`scraper.py`)
Orchestration logic:

```python
class OLXScraper:
    def __init__(self, config: ScraperConfig):
        self.config = config
        self.browser = None
        self.page = None

    async def start(self):
        """Initialize Playwright browser"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=self.config.headless)
        self.page = await self.browser.new_page()

    async def navigate_to_listing(self, url: str):
        """Navigate and wait for results to load"""
        await self.page.goto(url)
        await self.page.wait_for_selector(OLXSelectors.RESULTS_CONTAINER)

    async def apply_filters(self, filters: FilterConfig):
        """Apply all configured filters"""
        if filters.preco_min or filters.preco_max:
            await set_range_filter(self.page, 'Preço', filters.preco_min, filters.preco_max)
        if filters.quartos:
            await set_discrete_filter(self.page, 'Número de quartos', filters.quartos)
        # ... continue for all filters

    async def scrape_current_page(self) -> list[PropertyAd]:
        """Extract all ads from current results page"""
        cards = self.page.locator(OLXSelectors.AD_CARD)
        return [await extract_ad_card(card) for card in await cards.all()]

    async def scrape_all_pages(self, max_pages: int = 10) -> list[PropertyAd]:
        """Scrape with pagination handling"""
        all_ads = []
        page_num = 1

        while page_num <= max_pages:
            ads = await self.scrape_current_page()
            all_ads.extend(ads)

            # Check for next page
            if not await self.has_next_page():
                break

            await self.goto_next_page()
            page_num += 1

        return all_ads
```

---

## Phase 3: Validation & Quality (Tasks 7-8)

### Task 3.1: Selector Validation Tests
```python
# tests/test_selectors.py
async def test_filter_panel_exists(live_page):
    """Verify filter panel selector matches"""
    panel = live_page.locator(OLXSelectors.FILTER_PANEL)
    assert await panel.count() == 1

async def test_filter_groups_by_label(live_page):
    """Verify all expected filter groups are findable by text"""
    for key, label in OLXSelectors.FILTER_LABELS.items():
        group = await find_filter_group(live_page, label)
        assert group is not None, f"Filter group '{label}' not found"
```

### Task 3.2: Extraction Validation
```python
# tests/test_extraction.py
async def test_ad_card_extraction_completeness(live_page):
    """Verify all expected fields are extracted from ads"""
    cards = live_page.locator(OLXSelectors.AD_CARD)
    first_card = cards.first

    ad = await extract_ad_card(first_card)

    assert ad.url is not None
    assert ad.title is not None
    assert ad.price_formatted is not None
    assert len(ad.image_urls) > 0
```

---

## Phase 4: Entry Point & Config (Task 9)

### Task 4.1: Configuration (`config.yaml`)
```yaml
scraper:
  headless: true
  timeout: 30000
  user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ..."

filters:
  tipo_imovel: ["Apartamentos", "Casas"]
  preco_max: 3200
  quartos: [1, 2, 3]
  detalhes_imovel: ["Mobiliado"]

output:
  format: json  # or csv
  directory: ./output
  filename_pattern: "olx_{location}_{timestamp}"

pagination:
  max_pages: 10
  delay_between_pages: 2  # seconds
```

### Task 4.2: Main Entry Point (`main.py`)
```python
async def main():
    config = load_config('config.yaml')
    scraper = OLXScraper(config)

    await scraper.start()
    await scraper.navigate_to_listing(config.start_url)
    await scraper.apply_filters(config.filters)

    results = await scraper.scrape_all_pages()

    # Validation
    validate_results(results)

    # Export
    export_results(results, config.output)

    await scraper.close()
```

---

## Implementation Order

| Order | Task | Estimated Effort | Dependencies |
|-------|------|------------------|--------------|
| 1 | Project setup & requirements | 10 min | None |
| 2 | Data models (`models.py`) | 20 min | None |
| 3 | Selectors module (`selectors.py`) | 15 min | None |
| 4 | Filter handler (`filters.py`) | 30 min | 3 |
| 5 | Data extractors (`extractors.py`) | 45 min | 2, 3 |
| 6 | Main scraper class (`scraper.py`) | 30 min | 4, 5 |
| 7 | Configuration & entry point | 15 min | 6 |
| 8 | Validation tests | 30 min | All above |

**Total estimated effort**: ~3-4 hours

---

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| Class hash changes | Use `[class^="prefix"]` pattern matching |
| Rate limiting | Add configurable delays, respect robots.txt |
| Dynamic content loading | Use Playwright auto-wait + explicit waits |
| Missing elements | Graceful handling with `None` defaults |
| Selector breakage | Validation tests catch issues early |

---

## Success Criteria

- [ ] Successfully navigate to OLX listing page
- [ ] Apply filters via text-based anchors
- [ ] Extract all 11+ fields per ad as defined in `chart_gpt.md`
- [ ] Extract all image URLs from ad cards
- [ ] Handle pagination (at least 5 pages)
- [ ] Export to JSON with defined schema
- [ ] Validation tests pass against live site
