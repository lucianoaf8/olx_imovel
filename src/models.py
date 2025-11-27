"""Pydantic data models for OLX scraper."""

from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from typing import Optional
import re


class PropertyAdPreview(BaseModel):
    """Preview data from search result card (limited info)."""

    url: str = Field(..., description="Full URL to the ad listing")
    title: str = Field(..., description="Ad title/headline (may be truncated)")

    # Basic attributes from preview card
    bedrooms: Optional[int] = Field(None, ge=0)
    area_m2: Optional[int] = Field(None, ge=0)
    bathrooms: Optional[int] = Field(None, ge=0)
    garages: Optional[int] = Field(None, ge=0)

    # Basic pricing from preview
    price: Optional[int] = Field(None, ge=0)
    price_formatted: str = Field('')

    # Preview location
    location_raw: str = Field('')

    # Thumbnail only
    thumbnail_url: Optional[str] = Field(None)


class PropertyAd(BaseModel):
    """COMPLETE property ad data extracted from individual ad page."""

    # === IDENTIFICATION ===
    url: str = Field(..., description="Full URL to the ad listing")
    ad_id: Optional[str] = Field(None, description="OLX ad ID (from URL or page)")

    # === TITLE & DESCRIPTION ===
    title: str = Field(..., description="Full ad title")
    description: Optional[str] = Field(None, description="Complete property description text")

    # === PROPERTY ATTRIBUTES ===
    bedrooms: Optional[int] = Field(None, ge=0, description="Number of bedrooms")
    bathrooms: Optional[int] = Field(None, ge=0, description="Number of bathrooms")
    area_m2: Optional[int] = Field(None, ge=0, description="Total area in square meters")
    garages: Optional[int] = Field(None, ge=0, description="Number of parking spaces")
    suites: Optional[int] = Field(None, ge=0, description="Number of suites (bedrooms with bathroom)")

    # === PRICING ===
    price: Optional[int] = Field(None, ge=0, description="Rent/sale price as integer")
    price_formatted: str = Field(..., description="Original formatted price (e.g., 'R$ 3.000')")
    old_price: Optional[int] = Field(None, ge=0, description="Previous price if discounted")
    old_price_formatted: Optional[str] = Field(None)
    iptu: Optional[int] = Field(None, ge=0, description="IPTU (property tax) monthly value")
    condominio: Optional[int] = Field(None, ge=0, description="Condo fee monthly value")
    total_monthly: Optional[int] = Field(None, ge=0, description="Total monthly cost (rent + condo + iptu)")

    # === LOCATION ===
    city: str = Field('', description="City name")
    state: str = Field('', description="State abbreviation (e.g., 'MG')")
    neighborhood: Optional[str] = Field(None, description="Neighborhood/bairro")
    zone: Optional[str] = Field(None, description="Zone (e.g., 'Zona Leste')")
    address: Optional[str] = Field(None, description="Street address if available")
    cep: Optional[str] = Field(None, description="Postal code (CEP)")
    location_raw: str = Field('', description="Raw location string from page")

    # === FEATURES & AMENITIES ===
    property_features: list[str] = Field(
        default_factory=list,
        description="Property features (e.g., 'Mobiliado', 'Ar condicionado', 'Churrasqueira')"
    )
    condo_features: list[str] = Field(
        default_factory=list,
        description="Building/condo features (e.g., 'Portaria 24h', 'Academia', 'Piscina')"
    )

    # === IMAGES ===
    image_urls: list[str] = Field(
        default_factory=list,
        description="ALL image URLs from the ad gallery"
    )
    image_count: int = Field(0, description="Total number of images")

    # === ADVERTISER INFO ===
    advertiser_type: Optional[str] = Field(
        None,
        description="Type: 'Particular', 'Profissional', 'Imobiliária'"
    )
    advertiser_name: Optional[str] = Field(None, description="Advertiser/agent name")
    advertiser_since: Optional[str] = Field(None, description="Member since date")
    phone_available: bool = Field(False, description="Whether phone number is visible")
    whatsapp_available: bool = Field(False, description="Whether WhatsApp contact is available")

    # === METADATA ===
    date_published: Optional[str] = Field(None, description="Publication date")
    date_display: str = Field('', description="Display date (e.g., 'Hoje, 10:16')")
    views: Optional[int] = Field(None, ge=0, description="Number of views")
    favorites: Optional[int] = Field(None, ge=0, description="Number of favorites")
    is_sponsored: bool = Field(False, description="Whether ad is sponsored/impulsionado")

    # === SCRAPE METADATA ===
    scraped_at: datetime = Field(default_factory=datetime.now)
    extraction_success: bool = Field(True, description="Whether full extraction succeeded")
    extraction_errors: list[str] = Field(default_factory=list, description="Any extraction errors")

    @field_validator('price', 'old_price', 'iptu', 'condominio', mode='before')
    @classmethod
    def parse_price(cls, v):
        """Parse price from formatted string if needed."""
        if isinstance(v, str):
            cleaned = re.sub(r'[^\d]', '', v)
            return int(cleaned) if cleaned else None
        return v

    def calculate_total_monthly(self) -> int:
        """Calculate total monthly cost."""
        total = self.price or 0
        total += self.condominio or 0
        total += self.iptu or 0
        return total


class FilterConfig(BaseModel):
    """Configuration for search filters."""

    tipo_imovel: list[str] = Field(
        default_factory=list,
        description="Property types (e.g., ['Apartamentos', 'Casas'])"
    )
    subtipo_imovel: list[str] = Field(
        default_factory=list,
        description="Property subtypes"
    )
    preco_min: Optional[int] = Field(None, ge=0, description="Minimum price")
    preco_max: Optional[int] = Field(None, ge=0, description="Maximum price")
    condominio_min: Optional[int] = Field(None, ge=0, description="Minimum condo fee")
    condominio_max: Optional[int] = Field(None, ge=0, description="Maximum condo fee")
    iptu_min: Optional[int] = Field(None, ge=0, description="Minimum IPTU")
    iptu_max: Optional[int] = Field(None, ge=0, description="Maximum IPTU")
    quartos: list[int] = Field(default_factory=list, description="Number of bedrooms filter")
    banheiros: list[int] = Field(default_factory=list, description="Number of bathrooms filter")
    vagas: list[int] = Field(default_factory=list, description="Number of parking spaces filter")
    area_min: Optional[int] = Field(None, ge=0, description="Minimum area in m²")
    area_max: Optional[int] = Field(None, ge=0, description="Maximum area in m²")
    detalhes_imovel: list[str] = Field(
        default_factory=list,
        description="Property details (e.g., ['Mobiliado', 'Piscina'])"
    )
    detalhes_condominio: list[str] = Field(
        default_factory=list,
        description="Condo details (e.g., ['Academia', 'Portaria'])"
    )
    tipo_anunciante: Optional[str] = Field(
        None,
        description="Advertiser type: 'Ambos', 'Particular', 'Profissional'"
    )
    ordenar_por: Optional[str] = Field(
        None,
        description="Sort order: 'Mais Relevantes', 'Mais Recentes', 'Menor Preço', 'Maior Preço'"
    )


class ScrapedResult(BaseModel):
    """Complete result from a scraping session."""

    breadcrumb: list[str] = Field(default_factory=list, description="Location hierarchy from breadcrumb")
    url: str = Field(..., description="URL that was scraped")
    filters: FilterConfig = Field(default_factory=FilterConfig, description="Filters that were applied")
    ads: list[PropertyAd] = Field(default_factory=list, description="Extracted ads with FULL details")
    total_results: int = Field(0, ge=0, description="Total results count from page")
    ads_scraped: int = Field(0, ge=0, description="Number of ads successfully scraped")
    pages_scraped: int = Field(1, ge=1, description="Number of search result pages scraped")
    scraped_at: datetime = Field(default_factory=datetime.now, description="Timestamp of scrape")
    errors: list[str] = Field(default_factory=list, description="Any errors during scraping")

    def to_export_dict(self) -> dict:
        """Convert to dictionary suitable for JSON export."""
        return {
            "metadata": {
                "breadcrumb": self.breadcrumb,
                "url": self.url,
                "total_results": self.total_results,
                "ads_scraped": len(self.ads),
                "pages_scraped": self.pages_scraped,
                "scraped_at": self.scraped_at.isoformat(),
                "errors": self.errors,
            },
            "filters": self.filters.model_dump(exclude_none=True),
            "ads": [self._serialize_ad(ad) for ad in self.ads]
        }

    def _serialize_ad(self, ad: PropertyAd) -> dict:
        """Serialize a PropertyAd to JSON-compatible dict."""
        data = ad.model_dump()
        # Convert datetime to ISO string
        if data.get('scraped_at'):
            data['scraped_at'] = data['scraped_at'].isoformat()
        return data


class ScraperConfig(BaseModel):
    """Configuration for the scraper behavior."""

    headless: bool = Field(True, description="Run browser in headless mode")
    timeout: int = Field(30000, ge=1000, description="Default timeout in milliseconds")
    user_agent: Optional[str] = Field(None, description="Custom user agent string")
    start_url: str = Field(..., description="Starting URL for scraping")
    max_pages: int = Field(10, ge=1, description="Maximum search result pages to scrape")
    max_ads: int = Field(100, ge=1, description="Maximum individual ads to scrape")
    delay_between_pages: float = Field(2.0, ge=0, description="Delay between page navigations")
    delay_between_ads: float = Field(1.5, ge=0, description="Delay between individual ad visits")
    output_format: str = Field("json", description="Output format: 'json' or 'csv'")
    output_directory: str = Field("./output", description="Output directory path")
    extract_full_details: bool = Field(True, description="Visit each ad page for full details")
