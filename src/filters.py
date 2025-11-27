"""Filter interaction handlers for OLX Brazil property pages.

Uses text-based anchors for resilient filter location and interaction.
"""

import re
import asyncio
from typing import Optional
from playwright.async_api import Page, Locator, TimeoutError as PlaywrightTimeout

from .selectors import OLXSelectors


async def find_filter_group(page: Page, label_text: str, timeout: int = 5000) -> Optional[Locator]:
    """Find a filter section by its heading text.

    Args:
        page: Playwright page instance
        label_text: Portuguese label text (e.g., 'Preço', 'Número de quartos')
        timeout: Maximum wait time in milliseconds

    Returns:
        Locator for the filter group section, or None if not found
    """
    filter_root = page.locator(OLXSelectors.FILTER_PANEL)

    try:
        await filter_root.wait_for(timeout=timeout)
    except PlaywrightTimeout:
        return None

    # Find section containing the label text in a heading
    # OLX uses h2, h3, or legend elements for filter group headers
    headings = filter_root.locator('h2, h3, legend, label')
    count = await headings.count()

    for i in range(count):
        heading = headings.nth(i)
        text = await heading.inner_text()
        if label_text.lower() in text.lower():
            # Return the parent section/container
            parent = heading.locator('xpath=ancestor::section[1] | ancestor::div[contains(@class, "filter")][1]').first
            if await parent.count() > 0:
                return parent
            # Fallback: return the heading's direct parent
            return heading.locator('xpath=..')

    return None


async def set_range_filter(
    page: Page,
    label: str,
    min_val: Optional[int] = None,
    max_val: Optional[int] = None,
    timeout: int = 5000
) -> bool:
    """Set a min/max range filter (e.g., Preço, Área, Condomínio, IPTU).

    Args:
        page: Playwright page instance
        label: Filter label text (e.g., 'Preço')
        min_val: Minimum value (optional)
        max_val: Maximum value (optional)
        timeout: Maximum wait time in milliseconds

    Returns:
        True if filter was successfully set, False otherwise
    """
    group = await find_filter_group(page, label, timeout)
    if not group:
        return False

    try:
        # Find and fill min input
        if min_val is not None:
            min_input = group.get_by_placeholder(re.compile(r'mín', re.I)).or_(
                group.locator('input').first
            )
            await min_input.clear()
            await min_input.fill(str(min_val))

        # Find and fill max input
        if max_val is not None:
            max_input = group.get_by_placeholder(re.compile(r'máx', re.I)).or_(
                group.locator('input').last
            )
            await max_input.clear()
            await max_input.fill(str(max_val))

        # Click apply button
        apply_button = group.get_by_role('button', name=re.compile(f'aplicar.*{label}', re.I)).or_(
            group.locator('button').filter(has_text=re.compile(r'aplicar', re.I))
        )
        await apply_button.click()

        # Wait for page to update
        await page.wait_for_load_state('networkidle', timeout=timeout)
        return True

    except Exception:
        return False


async def set_discrete_filter(
    page: Page,
    label: str,
    values: list[int],
    timeout: int = 5000
) -> bool:
    """Set discrete option filters (e.g., Número de quartos, banheiros, vagas).

    These filters use buttons for each value (0, 1, 2, 3, 4, 5+).

    Args:
        page: Playwright page instance
        label: Filter label text (e.g., 'Número de quartos')
        values: List of values to select
        timeout: Maximum wait time in milliseconds

    Returns:
        True if filter was successfully set, False otherwise
    """
    group = await find_filter_group(page, label, timeout)
    if not group:
        return False

    try:
        for val in values:
            # Handle "5+" case
            button_text = '5+' if val >= 5 else str(val)

            # Find button by text or aria-label
            button = group.get_by_role('button', name=button_text).or_(
                group.locator(f'button:has-text("{button_text}")')
            )

            # Check if button exists and is not already active
            if await button.count() > 0:
                # Check if already active (pressed)
                is_pressed = await button.get_attribute('aria-pressed')
                has_active_class = await button.evaluate(
                    'el => el.className.includes("active") || el.className.includes("selected")'
                )

                if is_pressed != 'true' and not has_active_class:
                    await button.click()
                    await asyncio.sleep(0.2)  # Small delay between clicks

        await page.wait_for_load_state('networkidle', timeout=timeout)
        return True

    except Exception:
        return False


async def set_checkbox_filter(
    page: Page,
    label: str,
    options: list[str],
    timeout: int = 5000
) -> bool:
    """Set checkbox filters (e.g., Detalhes do imóvel, Detalhes do condomínio).

    Args:
        page: Playwright page instance
        label: Filter group label text
        options: List of options to check (e.g., ['Mobiliado', 'Piscina'])
        timeout: Maximum wait time in milliseconds

    Returns:
        True if filter was successfully set, False otherwise
    """
    group = await find_filter_group(page, label, timeout)
    if not group:
        return False

    try:
        for option in options:
            # Find checkbox by label text
            checkbox = group.locator(f'label:has-text("{option}") input[type="checkbox"]').or_(
                group.locator(f'input[type="checkbox"]').filter(
                    has=page.locator(f'text="{option}"')
                )
            ).or_(
                group.get_by_role('checkbox', name=option)
            )

            if await checkbox.count() > 0:
                is_checked = await checkbox.is_checked()
                if not is_checked:
                    await checkbox.check()
                    await asyncio.sleep(0.2)

        await page.wait_for_load_state('networkidle', timeout=timeout)
        return True

    except Exception:
        return False


async def set_radio_filter(
    page: Page,
    label: str,
    option: str,
    timeout: int = 5000
) -> bool:
    """Set single-choice radio/button filters (e.g., Tipo de anunciante, Ordenar por).

    Args:
        page: Playwright page instance
        label: Filter group label text
        option: Option to select (e.g., 'Particular', 'Mais Recentes')
        timeout: Maximum wait time in milliseconds

    Returns:
        True if filter was successfully set, False otherwise
    """
    group = await find_filter_group(page, label, timeout)
    if not group:
        return False

    try:
        # Find button/radio by text
        selector = group.get_by_role('button', name=option).or_(
            group.get_by_role('radio', name=option)
        ).or_(
            group.locator(f'button:has-text("{option}")')
        )

        if await selector.count() > 0:
            await selector.click()
            await page.wait_for_load_state('networkidle', timeout=timeout)
            return True

        return False

    except Exception:
        return False


async def set_property_type_filter(
    page: Page,
    types: list[str],
    timeout: int = 5000
) -> bool:
    """Set property type filter (Apartamentos, Casas, Quartos).

    Args:
        page: Playwright page instance
        types: List of property types to select
        timeout: Maximum wait time in milliseconds

    Returns:
        True if successful
    """
    return await set_checkbox_filter(
        page,
        OLXSelectors.FILTER_LABELS['property_type'],
        types,
        timeout
    )


async def get_active_filters(page: Page, timeout: int = 5000) -> dict:
    """Extract currently active filter values from the page.

    Args:
        page: Playwright page instance
        timeout: Maximum wait time in milliseconds

    Returns:
        Dictionary of active filter values
    """
    filters = {}
    filter_root = page.locator(OLXSelectors.FILTER_PANEL)

    try:
        await filter_root.wait_for(timeout=timeout)

        # Check for active buttons (discrete filters)
        active_buttons = filter_root.locator(
            'button[aria-pressed="true"], button.active, button.selected'
        )
        active_count = await active_buttons.count()

        for i in range(active_count):
            button = active_buttons.nth(i)
            text = await button.inner_text()
            # Try to find which filter group this belongs to
            parent_label = await button.evaluate('''
                el => {
                    let parent = el.closest('section, div[class*="filter"]');
                    if (parent) {
                        let heading = parent.querySelector('h2, h3, legend');
                        return heading ? heading.innerText : null;
                    }
                    return null;
                }
            ''')
            if parent_label:
                if parent_label not in filters:
                    filters[parent_label] = []
                filters[parent_label].append(text)

        # Check for checked checkboxes
        checked = filter_root.locator('input[type="checkbox"]:checked')
        checked_count = await checked.count()

        for i in range(checked_count):
            checkbox = checked.nth(i)
            label_text = await checkbox.evaluate('''
                el => {
                    let label = el.closest('label');
                    return label ? label.innerText : el.getAttribute('aria-label');
                }
            ''')
            if label_text:
                if 'checkboxes' not in filters:
                    filters['checkboxes'] = []
                filters['checkboxes'].append(label_text.strip())

        # Get range filter values
        range_inputs = filter_root.locator('input[type="text"], input[type="number"]')
        range_count = await range_inputs.count()

        for i in range(range_count):
            input_el = range_inputs.nth(i)
            value = await input_el.input_value()
            if value:
                placeholder = await input_el.get_attribute('placeholder') or ''
                filters[f'input_{placeholder}_{i}'] = value

    except Exception:
        pass

    return filters


async def validate_filters_applied(
    page: Page,
    expected_url_params: Optional[dict] = None,
    timeout: int = 5000
) -> bool:
    """Validate that filters were successfully applied.

    Checks URL parameters and filter UI state.

    Args:
        page: Playwright page instance
        expected_url_params: Expected URL query parameters
        timeout: Maximum wait time in milliseconds

    Returns:
        True if filters appear to be applied correctly
    """
    current_url = page.url

    # Check URL parameters if provided
    if expected_url_params:
        for param, value in expected_url_params.items():
            if f'{param}=' not in current_url:
                return False

    # Check that results container exists (page loaded properly)
    try:
        results = page.locator(OLXSelectors.RESULTS_CONTAINER)
        await results.wait_for(timeout=timeout)
        return True
    except PlaywrightTimeout:
        return False
