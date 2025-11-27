Below is a DOM-level spec you can use to drive an automated extractor (Playwright/Selenium/Puppeteer/JS injection, etc.) for OLX BR listing pages using the classes you saw in DevTools.

Because OLX is a React SPA with CSS modules, some classes (e.g. `FilterBoxClodoview_filters__u7_jv`, `AdListing_adListContainer__ALQla`, `AdCard_media__0T37N`) only exist in the live DOM, not in “View Source”. The overall structure and semantics below are stable even if the hash suffixes change. The textual labels in the filters and cards (e.g. “Preço”, “Número de quartos”, “IPTU”, “Casas à venda no Brasil”) are visible in the HTML and can be used as anchors. ([OLX][1])

---

## 1. High-level page structure

On a typical listing page (e.g. “Casas à venda no Brasil”):

* Header / navigation
* Left column: filter panel (your `FilterBoxClodoview_filters__u7_jv`)
* Main column:

  * Breadcrumb navigation with location (`olx-breadcrumb__list`)
  * Summary: title (`# Casas à venda no Brasil`), result count text (`1 - 50 de XXXX resultados`)
  * Filter pills / sort controls (“Ordenar por”, “Tipos de anúncio”)
  * Results list container (`AdListing_adListContainer__ALQla`)

    * Multiple ad cards (`olx-adcard olx-adcard__horizontal …`)
    * Each card contains media (`AdCard_media__0T37N`) and structured info (price, area, rooms, city/UF, etc.) ([OLX][1])

Your automation should treat:

* Filter panel: primary source of **filter configuration**.
* Breadcrumb: ground-truth for **location**.
* Result cards: source of **ad data**, including pictures.

---

## 2. Filter panel (`FilterBoxClodoview_filters__u7_jv`)

### 2.1. Locating the filter container

In the live DOM:

```css
div.FilterBoxClodoview_filters__u7_jv
```

This `div` usually sits in a left column and contains multiple filter groups rendered as sections (sometimes `<section>`, `<div>`, or `<fieldset>` depending on React component structure).

Inside you will see headings like (examples from “casas à venda”): ([OLX][1])

* `Tipo do imóvel`
* `Subtipo do imóvel`
* `Preço`
* `Condomínio`
* `IPTU`
* `Número de quartos`
* `Número de banheiros`
* `Vagas na garagem`
* `Área`
* `Detalhes do imóvel`
* `Detalhes do condomínio`
* `Tipo de anunciante`
* `Ordenar por` (also appears in the top controls)

Use these headings’ text, not just the hashed classes, as stable anchors.

Example generic structure (conceptual):

```html
<div class="FilterBoxClodoview_filters__u7_jv">
  <section>
    <h2>Preço</h2>
    <form>
      <input type="text" name="min" ...>
      <input type="text" name="max" ...>
      <button>aplicar filtro Preço</button>
    </form>
  </section>
  <section>
    <h2>Número de quartos</h2>
    <button>0</button>
    <button class="is-active">1</button>
    ...
  </section>
  ...
</div>
```

### 2.2. Programmatically reading filter state

To **read** which filters are active:

1. **Locate the panel**:

   ```js
   const filterRoot = document.querySelector('div.FilterBoxClodoview_filters__u7_jv');
   ```

2. **Identify each filter group by header text** (safer than relying on internal classes):

   ```js
   function findFilterGroup(labelText) {
     return [...filterRoot.querySelectorAll('section, div')]
       .find(sec => sec.querySelector('h2, h3, legend')?.textContent?.trim().includes(labelText));
   }
   ```

3. For each group, extract its selections:

   * **Range filters** (Preço, Condomínio, IPTU, Área): look for `input[type="number"]` or `input[type="text"]` with min/max semantics + “aplicar filtro” button.
   * **Discrete options** (Número de quartos/banheiros, Vagas): look for buttons / checkboxes with an “active” state.

     * Active states typically indicated via:

       * `aria-pressed="true"` or `aria-checked="true"`
       * An “active” class (e.g. `Button_button__...--active`)
   * **Checkbox lists** (Detalhes do imóvel, Detalhes do condomínio): checked `<input type="checkbox">` or toggled buttons.
   * **Radio / segmented controls** (Tipo de anunciante): one of `Ambos`, `Particular`, `Profissional` active.

Example pseudo-extraction:

```js
function getActiveOptions(groupLabel) {
  const group = findFilterGroup(groupLabel);
  if (!group) return [];

  const activeButtons = group.querySelectorAll('button[aria-pressed="true"], button.active, input[type="checkbox"]:checked, input[type="radio"]:checked');
  return [...activeButtons].map(el => el.textContent.trim() || el.value);
}

const activeRooms = getActiveOptions('Número de quartos');
const activeBaths = getActiveOptions('Número de banheiros');
// ...
```

### 2.3. Setting filters (automation layer)

If you are using Playwright/Selenium/Puppeteer, the safest way to **set filters** is to **interact with the same UI elements the user would**:

* Click the filter expansion header if the section is collapsible.
* Fill in input boxes (e.g. min/max price).
* Click the “aplicar filtro” button where present.
* Toggle buttons/checkboxes for discrete options.

Example (Playwright-style pseudo-selectors):

```ts
// Open price filter and set range
await page.getByRole('heading', { name: /Preço/i }).click();
await page.getByPlaceholder('Mínimo').fill('500');
await page.getByPlaceholder('Máximo').fill('2500');
await page.getByRole('button', { name: /aplicar filtro Preço/i }).click();
```

(Exact `placeholder` and role names may vary; inspect once and then parameterize.)

### 2.4. Confirming filters are applied

Validation strategies:

1. **Filter group state**: after interaction, re-query the filter group and confirm:

   * Inputs have expected values.
   * Buttons/checks show active state.
2. **Applied filter summary**: OLX usually exposes a “Filtros” area or filter pills near the results (“Filtros”, then chips with applied constraints). ([OLX][1])
3. **Result text**: confirm the header still matches the page type (“Casas à venda no Brasil”, “Apartamentos para alugar no Brasil”, etc.) and that the result count text updates (“1 - 50 de X resultados”). ([OLX][1])

---

## 3. Location / breadcrumbs (`olx-breadcrumb__list`)

### 3.1. Locating the breadcrumb

In the DOM, there is usually a `<nav>` region near the top of the content containing an ordered list:

```html
<nav ...>
  <ol class="olx-breadcrumb__list">
    <li> <a href="...">Início</a> </li>
    <li> <a href="...">Imóveis</a> </li>
    <li> <a href="...">Brasil</a> </li>
    <li> <a href="...">Minas Gerais</a> </li>
    <li> <a href="...">Belo Horizonte e região</a> </li>
    <li aria-current="page">
      <span>Belo Horizonte</span>
    </li>
  </ol>
</nav>
```

(Items and depth vary based on your chosen location.)

### 3.2. Reading location programmatically

Selectors:

```js
const breadcrumbItems = document.querySelectorAll('ol.olx-breadcrumb__list li');
const locSegments = [...breadcrumbItems].map(li => {
  const active = li.querySelector('span') || li.querySelector('a');
  return active?.textContent?.trim();
}).filter(Boolean);
```

Result example:

```json
[
  "Início",
  "Imóveis",
  "Brasil",
  "Minas Gerais",
  "Belo Horizonte e região",
  "Belo Horizonte"
]
```

### 3.3. Validating location

For every request, validate:

1. **Breadcrumb path** matches your expected hierarchy (e.g. ends with `["Brasil", "Minas Gerais", "Belo Horizonte"]`).
2. **URL path** segments: OLX uses location slugs in the URL (e.g. `/imoveis/estado-mg/belo-horizonte-e-regiao/belo-horizonte`) even though we can’t see your exact URL here. Cross-check breadcrumb vs URL segments.
3. Optional: keep both the **human text** and **href** for each breadcrumb level in your dataset, to document exactly where each scrape came from.

---

## 4. Results list (`AdListing_adListContainer__ALQla`)

### 4.1. Locating the result container

Root list container:

```css
div.AdListing_adListContainer__ALQla
```

Inside it, each ad is typically wrapped in an anchor (`<a>`) or article with classes like:

```html
<a class="olx-adcard olx-adcard__horizontal ...">
  <!-- media, meta, price, location, etc. -->
</a>
```

You may also see separators or labels like “publicidade” between sections; those should be excluded as ads from external networks, not property listings. ([OLX][1])

Selector for cards:

```js
const listRoot = document.querySelector('div.AdListing_adListContainer__ALQla');
const cards    = listRoot ? listRoot.querySelectorAll('.olx-adcard.olx-adcard__horizontal') : [];
```

### 4.2. Ad card structure (conceptual)

Inside each `olx-adcard` you’ll typically find:

* **Media block** (`AdCard_media__0T37N`)
* **Title**: usually in a heading (`h2`, `h3`) or `<p>` with strong emphasis.
* **Key attributes** (order may vary):

  * Bedrooms (e.g. `3`)
  * Area (e.g. `116m²`)
  * Bathrooms (e.g. `2`)
  * Garage spots (e.g. `3`)
  * Advertiser type (e.g. `Direto com o proprietário`)
* **Prices**:

  * Primary price (e.g. `### R$ 390.000`)
  * Possible old price (`R$ 550` then `### R$ 450`) ([OLX][1])
  * IPTU (e.g. `IPTU R$ 550`)
  * Condomínio (e.g. `Condomínio R$ 210`)
* **Location**:

  * City and state (e.g. `Aparecida de Goiânia - GO`)
  * Sometimes “Online” / “Direto com o proprietário`
* **Date/time**:

  * e.g. `Hoje, 10:16` or `Ontem, 19:04`
* **Badges**:

  * `Impulsionado` (sponsored)
  * `Adicionar aos favoritos`

Your extractor should be resilient to variations in component nesting and the presence/absence of optional fields.

---

## 5. Media / pictures (`AdCard_media__0T37N`)

### 5.1. Locating the media element

Within each ad card:

```js
const media = card.querySelector('.AdCard_media__0T37N');
```

Typical structure:

```html
<div class="AdCard_media__0T37N">
  <div class="carousel">
    <img src="..." srcset="..." alt="..." />
    <!-- or -->
    <div style="background-image: url('...');"></div>
    <!-- plus slide navigation dots/buttons -->
  </div>
</div>
```

You must handle:

* `img` tags with `src`/`srcset`.
* `div` elements using `background-image: url("...")`.

### 5.2. Extracting picture URLs

Pseudo-logic per card:

```js
function extractImageUrls(card) {
  const media = card.querySelector('.AdCard_media__0T37N');
  if (!media) return [];

  const urls = new Set();

  // 1. Direct <img> tags
  media.querySelectorAll('img').forEach(img => {
    if (img.src) urls.add(img.src);
    // optionally parse srcset for higher-res variants
    if (img.srcset) {
      img.srcset.split(',').forEach(part => {
        const [url] = part.trim().split(/\s+/);
        if (url) urls.add(url);
      });
    }
  });

  // 2. Background images
  media.querySelectorAll('*').forEach(el => {
    const bg = getComputedStyle(el).backgroundImage;
    if (bg && bg !== 'none') {
      const match = bg.match(/url\(["']?(.*?)["']?\)/);
      if (match?.[1]) urls.add(match[1]);
    }
  });

  return [...urls];
}
```

For automation via Playwright/Selenium, you can either run a similar snippet via `page.evaluate` or parse the element attributes directly.

---

## 6. Field-level extraction spec

For each `olx-adcard`:

1. **Root info**

   * `ad_url`: `card.getAttribute('href')` (absolute or relative); resolve relative URLs.
   * `ad_id`: if available in `data-*` attributes or from URL pattern (e.g. last segment / numeric ID).

2. **Title**

   * Selector: first heading or link text inside card:

     ```js
     const titleEl = card.querySelector('h2, h3, [data-testid="ad-title"], strong');
     const title   = titleEl?.textContent.trim();
     ```

3. **Primary meta (rooms, area, baths, garage, advertiser type)**

   * Appears as a row of short text labels (e.g. `3`, `116m²`, `2`, `3`, `Direto com o proprietário`). ([OLX][1])
   * Strategy:

     * Grab the line that sits immediately after the title and before price, split by separators or treat as ordered list, mapping by position:

       * [0] bedrooms
       * [1] area
       * [2] bathrooms
       * [3] garage
       * [4] advertiser type / extra tag

4. **Price block**

   * Primary price: element containing `R$` and formatted as prominent text:

     ```js
     const priceEl = [...card.querySelectorAll('*')]
       .find(el => /R\$\s*\d/.test(el.textContent) && el.tagName.match(/^H\d|STRONG|P$/));
     ```

   * Additional prices:

     * Old price vs new price (when there is a discount).
     * IPTU and Condomínio lines: text starting with `IPTU` or `Condomínio`.

5. **Location and date**

   * Location line: pattern `Cidade - UF` (e.g. `Rio de Janeiro - RJ`) or with “Online” above it. ([OLX][1])
   * Date/time line: `Hoje`, `Ontem`, or a date.

6. **Badges / labels**

   * `Impulsionado` indicates a sponsored ad.
   * Use these flags to either filter out or tag records.

7. **Images**

   * `image_urls`: result of `extractImageUrls(card)` as above.

Define a final record structure, e.g.:

```json
{
  "breadcrumb": ["Brasil", "Minas Gerais", "Belo Horizonte"],
  "filters": {
    "tipo_imovel": "Casas à venda",
    "preco_min": 500,
    "preco_max": 2500,
    "quartos": [2, 3],
    "banheiros": [1, 2],
    "vagas": [1, 2],
    "tipo_anunciante": "Particular",
    "detalhes_imovel": ["Mobiliado", "Piscina"]
  },
  "ad": {
    "url": "https://sp.olx.com.br/...",
    "title": "Casa térrea de esquina",
    "bedrooms": 3,
    "area_m2": 89,
    "bathrooms": 3,
    "garages": 2,
    "advertiser_type": "Direto com o proprietário",
    "price": 499000,
    "price_formatted": "R$ 499.000",
    "old_price_formatted": "R$ 510.000",
    "iptu": 4944,
    "condominio": 433,
    "city": "Itupeva",
    "state": "SP",
    "location_raw": "Itupeva - SP",
    "date_display": "Hoje, 09:09",
    "is_sponsored": false,
    "image_urls": ["https://images.olx.com.br/..."]
  }
}
```

---

## 7. Validation and health-check steps

For each scrape run:

1. **Location check**

   * Compare final `breadcrumb` list against expected location.
   * Verify URL path includes consistent location segments.

2. **Filter check**

   * After setting filters, re-query the filter panel and applied filter pills.
   * Persist a snapshot of filter state with each run.

3. **Card count check**

   * Compare:

     * Number of extracted cards (`cards.length`)
     * Visible cards on screen
     * Range text (`"1 - 50 de XXXX resultados"`) for sanity. ([OLX][1])

4. **Spot manual sample**

   * Manually pick 1–3 random ads, copy:

     * Title
     * Price
     * City/UF
     * Bedrooms
   * Ensure your extracted JSON matches exactly (string equality on normalized values).

5. **Image extraction check**

   * For a few cards, open `image_urls[0]` in a browser to ensure:

     * Image is accessible.
     * It matches the thumbnail shown in the UI.

6. **Change detection**

   * Because OLX uses hashed CSS modules, periodically verify:

     * `FilterBoxClodoview_filters__*`
     * `AdListing_adListContainer__*`
     * `AdCard_media__*`
   * If hashes change, fall back to more semantic selectors (e.g. searching by headings text + relative selectors).

---

## 8. Risks and edge cases

* **Legal / ToS**: confirm OLX’s Terms of Service and robots.txt allow automated access for your use case.
* **Class hash churn**: `FilterBoxClodoview_filters__u7_jv`, `AdListing_adListContainer__ALQla`, `AdCard_media__0T37N` may change on deploy; build a layer that:

  * Searches for classes starting with `FilterBoxClodoview_filters__`, `AdListing_adListContainer__`, `AdCard_media__`.
  * Or anchors primarily on headings and structural patterns instead of hashes.
* **Lazy loading / infinite scroll**:

  * You must scroll the page or paginate (`?o=2`, `?o=3`, etc.) to load more results.
  * For infinite scroll, loop: scroll → wait for network idle → re-scan cards until no new ones appear.
* **Sponsored / banner ads**:

  * Interspersed “publicidade” blocks and banners should be identified and excluded or separately tagged. ([OLX][1])
* **Missing fields**:

  * Some ads may lack IPTU, Condomínio, or full meta; code must tolerate absent elements.

If you want, next step I can turn this spec into a concrete scraper skeleton (e.g. Playwright JS or Python) that uses these selectors and includes built-in validation.

[1]: https://www.olx.com.br/imoveis/venda/casas "Casas à venda no Brasil | OLX"
