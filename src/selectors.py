"""CSS selectors and patterns for OLX Brazil property pages.

This module provides resilient selectors that handle OLX's CSS module hash churn.
Uses class prefix matching and text-based anchors for stability.
"""


class OLXSelectors:
    """CSS selectors for OLX Brazil property listing pages."""

    # ==========================================================================
    # PATTERN-BASED SELECTORS (handles CSS module hash churn)
    # These use attribute prefix matching to survive hash changes
    # ==========================================================================

    # Filter panel container - matches FilterBoxClodoview_filters__XXXXX
    FILTER_PANEL = '[class^="FilterBoxClodoview_filters__"]'

    # Results container - multiple fallback patterns
    RESULTS_CONTAINER = '[class^="AdListing_adListContainer__"], [class*="adListContainer"], [class*="listing"], main section, [data-testid*="listing"], #listing-main'

    # Ad card media section - matches AdCard_media__XXXXX
    AD_CARD_MEDIA = '[class^="AdCard_media__"]'

    # ==========================================================================
    # STABLE SEMANTIC SELECTORS
    # These rely on OLX's design system classes which are more stable
    # ==========================================================================

    # Breadcrumb navigation
    BREADCRUMB_LIST = 'ol.olx-breadcrumb__list'
    BREADCRUMB_ITEM = 'ol.olx-breadcrumb__list li'

    # Ad cards in results
    AD_CARD = '.olx-adcard.olx-adcard__horizontal'
    AD_CARD_LINK = '.olx-adcard.olx-adcard__horizontal'  # Card itself is usually an <a>

    # ==========================================================================
    # FILTER SECTION TEXT ANCHORS (Portuguese labels)
    # Used to locate filter groups by their heading text
    # ==========================================================================

    FILTER_LABELS = {
        'property_type': 'Tipo do imóvel',
        'property_subtype': 'Subtipo do imóvel',
        'price': 'Preço',
        'condominium': 'Condomínio',
        'iptu': 'IPTU',
        'rooms': 'Número de quartos',
        'bathrooms': 'Número de banheiros',
        'parking': 'Vagas na garagem',
        'area': 'Área',
        'property_details': 'Detalhes do imóvel',
        'condo_details': 'Detalhes do condomínio',
        'advertiser_type': 'Tipo de anunciante',
        'sort_by': 'Ordenar por',
    }

    # ==========================================================================
    # PROPERTY DETAILS CHECKBOX LABELS
    # ==========================================================================

    PROPERTY_DETAILS = [
        'Academia',
        'Aquecimento',
        'Ar condicionado',
        'Área de serviço',
        'Armários na cozinha',
        'Armários no quarto',
        'Banheiro no quarto',
        'Churrasqueira',
        'Internet',
        'Mobiliado',
        'Piscina',
        'Porteiro 24h',
        'Quarto de serviço',
        'Salão de festas',
        'Tv a cabo',
        'Varanda',
    ]

    CONDO_DETAILS = [
        'Academia',
        'Área murada',
        'Condomínio fechado',
        'Elevador',
        'Permitido animais',
        'Piscina',
        'Portão eletrônico',
        'Portaria',
        'Salão de festas',
        'Segurança 24h',
    ]

    # ==========================================================================
    # PRICE/VALUE PATTERNS
    # ==========================================================================

    # Regex for parsing formatted prices
    PRICE_PATTERN = r'R\$\s*([\d.,]+)'

    # ==========================================================================
    # PAGINATION
    # ==========================================================================

    PAGINATION_CONTAINER = '[class*="Pagination"]'
    NEXT_PAGE_BUTTON = 'button[aria-label*="próxima"], a[aria-label*="próxima"]'

    # ==========================================================================
    # RESULTS METADATA
    # ==========================================================================

    # Results count text (e.g., "1 - 50 de 1.234 resultados")
    RESULTS_COUNT = '[class*="resultados"], [class*="results"]'

    # ==========================================================================
    # SPONSORED/BADGE INDICATORS
    # ==========================================================================

    SPONSORED_BADGE = '[class*="Impulsionado"], [class*="sponsored"]'
    FAVORITE_BUTTON = 'button[aria-label*="favorito"], button[aria-label*="Adicionar"]'


class AdCardSelectors:
    """Selectors for extracting data from individual ad cards."""

    # Title - usually in h2 or h3
    TITLE = 'h2, h3, [data-testid="ad-title"]'

    # Primary link (the card itself or main link)
    LINK = 'a[href*="/imoveis/"]'

    # Price elements
    PRICE_PRIMARY = 'h2[class*="price"], h3[class*="price"], [class*="Price"]'

    # Location text (City - State format)
    LOCATION = '[class*="location"], [class*="Location"]'

    # Date/time display
    DATE = '[class*="date"], [class*="Date"], [class*="time"]'

    # Image carousel
    IMAGE_CAROUSEL = '[class*="carousel"], [class*="Carousel"], [class*="gallery"]'
    IMAGE = 'img[src*="olx"], img[srcset]'


def get_filter_group_selector(label_text: str) -> str:
    """Generate a selector to find a filter group by its label text.

    Args:
        label_text: The Portuguese label text (e.g., 'Preço', 'Número de quartos')

    Returns:
        XPath or CSS selector string
    """
    # Using XPath for text matching
    return f'//*[contains(@class, "FilterBoxClodoview_filters")]//*[contains(text(), "{label_text}")]/ancestor::section[1]'


def build_class_prefix_selector(prefix: str) -> str:
    """Build a CSS selector that matches classes starting with a prefix.

    Args:
        prefix: The class name prefix (e.g., 'FilterBoxClodoview_filters__')

    Returns:
        CSS selector string
    """
    return f'[class^="{prefix}"], [class*=" {prefix}"]'
