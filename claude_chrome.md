
Perfect! Now I have all the information needed to create comprehensive documentation. Let me compile everything:

# OLX Brazil Property Listings - Complete Technical Documentation

## Overview

This documentation provides a detailed guide for web scraping and automation on OLX Brazil's property rental listings page. It covers the location breadcrumb navigation, filter system, and results extraction.

---

## 1. PAGE STRUCTURE ANALYSIS

### 1.1 URL Structure

**Current URL Example:**

```
https://www.olx.com.br/imoveis/aluguel/mobiliado/estado-mg/belo-horizonte-e-regiao/zona-leste/santa-teresa?pe=3200&ret=1020&ret=1040&rts=300&rts=301&rts=302&rts=303&rts=306
```

**URL Components:**

* Base: `https://www.olx.com.br/imoveis/aluguel/mobiliado`
* Location hierarchy: `/estado-mg/belo-horizonte-e-regiao/zona-leste/santa-teresa`
* Query parameters:
  * `pe=3200` - Property type parameter
  * `ret=1020&ret=1040` - Property subtype filters (multiple allowed)
  * `rts=300&rts=301&rts=302&rts=303&rts=306` - Additional filters

---

## 2. LOCATION BREADCRUMB NAVIGATION

### 2.1 HTML Structure

**Container:** Navigation element labeled "Atalhos de navegação"
**Accessibility Reference:** `ref_437`

### 2.2 Breadcrumb Hierarchy

```
Brasil > MG > DDD 31 - Belo Horizonte e região > Zona Leste > Santa Teresa
```

### 2.3 Extraction Method

**Using Accessibility Tree:**

javascript

```javascript
// The breadcrumb is a navigation element containing a list (ref_438)
Navigation[ref_437] → list [ref_438] → listitem elements [ref_439-448]
```

**Each breadcrumb item contains:**

- `listitem` element
- `link` element with:
  - **href**: URL to navigate to that level
  - **Text content**: Location name

**Example Structure:**

```
listitem [ref_439]
  link "Brasil"[ref_440] 
    href="/imoveis/aluguel/mobiliado?pe=3200&rts=300&rts=301&rts=302&rts=303&rts=306"

listitem [ref_441]
  link "MG"[ref_442] 
    href="/imoveis/aluguel/mobiliado/estado-mg?pe=3200&rts=300&rts=301&rts=302&rts=303&rts=306"

listitem [ref_443]
  link "DDD 31 - Belo Horizonte e região"[ref_444]
    href="/imoveis/aluguel/mobiliado/estado-mg/belo-horizonte-e-regiao?pe=3200&..."

listitem [ref_445]
  link "Zona Leste"[ref_446]
    href="/imoveis/aluguel/mobiliado/estado-mg/belo-horizonte-e-regiao/zona-leste?pe=3200&..."

listitem [ref_447]
  link "Santa Teresa"[ref_448]
    href="/imoveis/aluguel/mobiliado/estado-mg/.../santa-teresa?pe=3200&..."
```

### 2.4 Setting Location

**Method 1: Click breadcrumb links**

python

```python
# Using accessibility references
click(ref_440)# Navigate to Brasil level
click(ref_442)# Navigate to MG level
# etc.
```

**Method 2: Use the Location Search Box**
-**Label:**"Localização"with"Novo" badge (ref_461)
-**Search Form:** ref_463
-**Input field:** Combobox with placeholder "Santa Teresa"(ref_108)
-**Clear button:** Available (ref_109, ref_110)

**Validation:**

- Current location displayed in breadcrumb navigation
- Location badge shows in the "Localização" section with pin icon
- URL updates to reflect new location hierarchy

---

## 3. FILTER PANEL STRUCTURE

### 3.1 Main Filter Container

**Note:** The class `FilterBoxClodoview_filters__u7_jv` is likely dynamically generated. The filters are contained in the left sidebar panel.

### 3.2 Filter Types and Structure

#### A. FESTIVAL DA MUDANÇA (Special Campaign)

```
label [ref_128]
  generic "Festival da Mudança"[ref_129]
  checkbox [ref_130]type="checkbox"
```

---

#### B. TIPO DO IMÓVEL (Property Type)

**Label:**"Tipo do imóvel"[ref_132]
**List:** ref_133

**Options:**

```
1. Apartamentos para alugar [ref_135]
- checkbox [ref_137]type="checkbox"
   
2. Casas para alugar [ref_140]
- checkbox [ref_142]type="checkbox"
   
3. Quartos para alugar [ref_145]
- checkbox [ref_147]type="checkbox"
```

**Current State:** ✓ Apartamentos and ✓ Casas are checked

---

#### C. SUBTIPO DO IMÓVEL (Property Subtype)

**Label:**"Subtipo do imóvel"[ref_149]
**List:** ref_150

**Options:**

```
1. Casa de condomínio [ref_151]
- checkbox [ref_152] 
- label [ref_153]
- Currently: ✓ CHECKED

2. Casa de vila [ref_155]
- checkbox [ref_156]
- Currently: ✓ CHECKED

3. Cobertura [ref_159]
- checkbox [ref_160]
- Currently: ✓ CHECKED

4. Duplex ou triplex [ref_163]
- checkbox [ref_164]
- Currently: ✓ CHECKED

5. Kitnet [ref_167]
- checkbox [ref_168]
- Currently: UNCHECKED

6. Loft [ref_171]
- checkbox [ref_172]
- Currently: UNCHECKED

7. Padrão [ref_175]
- checkbox [ref_176]
- Currently: ✓ CHECKED
```

---

#### D. PREÇO (Price Range)

**Label:**"Preço"[ref_179]
**Container:** ref_180

**Inputs:**

```
- Min textbox [ref_181]type="text" placeholder="Min."
- Max textbox [ref_182]type="text" placeholder="Máx."
- Current value:"3.200"
- Apply button [ref_183]
- Contains: generic "aplicar filtro Preço"[ref_184]
```

---

#### E. CONDOMÍNIO (Condo Fee Range)

**Label:**"Condomínio"[ref_185]
**Container:** ref_186

**Inputs:**

```
- Min textbox [ref_187]type="text" placeholder="Min."
- Max textbox [ref_188]type="text" placeholder="Máx."
- Apply button [ref_189]
```

---

#### F. IPTU (Property Tax Range)

**Label:**"IPTU"[ref_191]
**Container:** ref_192

**Inputs:**

```
- Min textbox [ref_193]type="text" placeholder="Min."
- Max textbox [ref_194]type="text" placeholder="Máx."
- Apply button [ref_195]
```

---

#### G. NÚMERO DE QUARTOS (Number of Bedrooms)

**Label:**"Número de quartos"[ref_197]
**List:** ref_198

**Options:**0,1,2,3,4,5+(button-style selectors)

```
listitem [ref_199]-"0"
listitem [ref_202]-"1"
listitem [ref_205]-"2"
listitem [ref_208]-"3"
listitem [ref_211]-"4"
listitem [ref_214]-"5+"
```

---

#### H. NÚMERO DE BANHEIROS (Number of Bathrooms)

**Label:**"Número de banheiros"[ref_217]
**List:** ref_218

**Options:**0,1,2,3,4,5+(button-style selectors)

```
listitem [ref_219-234]- Same structure as bedrooms
```

---

#### I. VAGAS NA GARAGEM (Parking Spaces)

**Label:**"Vagas na garagem"[ref_237]
**List:** ref_238

**Options:**0,1,2,3,4,5+(button-style selectors)

```
listitem [ref_239-254]- Same structure as bedrooms
```

---

#### J. ÁREA (Area Range in m²)

**Label:**"Área"[ref_257]
**Container:** ref_258

**Inputs:**

```
- Min textbox [ref_259]type="text" placeholder="Min."
- Max textbox [ref_260]type="text" placeholder="Máx."
- Apply button [ref_261]
```

---

#### K. DETALHES DO IMÓVEL (Property Details)

**Label:**"Detalhes do imóvel"[ref_263]
**List:** ref_264

**Checkbox Options (16 total):**

```
1. Academia [ref_265]- checkbox [ref_268]
2. Aquecimento [ref_270]- checkbox [ref_273]
3. Ar condicionado [ref_275]- checkbox [ref_278]
4. Área de serviço [ref_280]- checkbox [ref_283]
5. Armários na cozinha [ref_285]- checkbox [ref_288]
6. Armários no quarto [ref_290]- checkbox [ref_293]
7. Banheiro no quarto [ref_295]- checkbox [ref_298]
8. Churrasqueira [ref_300]- checkbox [ref_303]
9. Internet [ref_305]- checkbox [ref_308]
10. Mobiliado [ref_310]- checkbox [ref_313] ✓ CURRENTLY CHECKED
11. Piscina [ref_315]- checkbox [ref_318]
12. Porteiro 24h [ref_320]- checkbox [ref_323]
13. Quarto de serviço [ref_325]- checkbox [ref_328]
14. Salão de festas [ref_330]- checkbox [ref_333]
15. Tv a cabo [ref_335]- checkbox [ref_338]
16. Varanda [ref_340]- checkbox [ref_343]
```

---

#### L. DETALHES DO CONDOMÍNIO (Condo Details)

**Label:**"Detalhes do condomínio"[ref_345]
**List:** ref_346

**Checkbox Options (10 total):**

```
1. Academia [ref_347]- checkbox within label [ref_348]
2. Área murada [ref_352]
3. Condomínio fechado [ref_357]
4. Elevador [ref_362]
5. Permitido animais [ref_367]
6. Piscina [ref_372]
7. Portão eletrônico [ref_377]
8. Portaria [ref_382]
9. Salão de festas [ref_387]
10. Segurança 24h [ref_392]
```

---

#### M. TIPO DE ANUNCIANTE (Advertiser Type)

**Label:**"Tipo de anunciante"[ref_397]
**List:** ref_398

**Options:**

```
listitem [ref_399]-"Ambos"
listitem [ref_403]-"Particular"
listitem [ref_407]-"Profissional"
```

---

#### N. ORDENAR POR (Sort Order)

**Label:**"Ordenar por"[ref_411]
**List:** ref_412

**Options:**

```
listitem [ref_413]-"Mais Relevantes"
listitem [ref_417]-"Mais Recentes"
listitem [ref_421]-"Menor Preço"
listitem [ref_425]-"Maior Preço"
```

---

### 3.3 Filter Interaction Methods

**Setting Checkbox Filters:**

python

```python
# Method 1: Using form_input tool
form_input(ref="ref_313", value=True, tabId=XXX)# Check "Mobiliado"
form_input(ref="ref_313", value=False, tabId=XXX)# Uncheck "Mobiliado"

# Method 2: Using click
left_click(ref="ref_313", tabId=XXX)
```

**Setting Text Range Filters (Price, IPTU, etc.):**

python

```python
# Set minimum price
form_input(ref="ref_181", value="1000", tabId=XXX)
# Set maximum price
form_input(ref="ref_182", value="5000", tabId=XXX)
# Click apply button
left_click(ref="ref_183", tabId=XXX)
```

**Setting Number Selectors (Bedrooms, Bathrooms, etc.):**

python

```python
# Click on the desired number option
left_click(ref="ref_205", tabId=XXX)# Select 2 bedrooms
```

---

### 3.4 Filter Validation

**Verify filter application by checking:**
1.**URL parameters**- Query string should update
2.**Filter visual state**- Checkboxes show check marks, buttons show selected state
3.**Results count**-"1 - 2 de 2 resultados" updates
4.**Results content**- Listings matchfilter criteria

---

## 4. RESULTS PANEL STRUCTURE

### 4.1 Results Container

**Main Container:** `<main>` element [ref_429]
**Results Section:** Located after sorting controls

### 4.2 Results Header Information

**Title:**"Imóveis para alugar - Santa Teresa, Zona Leste - MG"[ref_468]
**Results Count:**"1 - 2 de 2 resultados"[ref_469]

**Sorting Controls:**

```
- Tipos de anúncio [ref_470]
- Combobox [ref_471]:"Todos os anúncios"/"Particulares"/"Profissionais"
  
- Ordenar por [ref_475]
- Combobox [ref_476]:"Mais Recentes"/"Mais Relevantes"/"Menor Preço"/"Maior Preço"
```

**View Toggle Buttons:**

```
- List view button [ref_481]- Currently active
- Grid view button [ref_483]
```

---

### 4.3 Individual Ad Card Structure

**Class Pattern:** `olx-adcard olx-adcard__horizontal`

**Each ad is contained in a `region` element:**

#### Ad #1 Structure (ref_486):

```
region [ref_486]
  ├── link [ref_487]- Main ad link
  │   └── heading "Apartamento com 3 quartos..."[ref_488]
  │
  ├── Property Attributes:
  │   ├── generic "3 quartos"[ref_489]
  │   ├── generic "70 metros quadrados"[ref_490]
  │   ├── generic "1 vaga de garagem"[ref_491]
  │   └── generic "1 banheiro"[ref_492]
  │
  ├── Pricing Information:
  │   ├── heading "R$ 3.000"[ref_493]
  │   ├── generic "IPTU R$ 80"[ref_494]
  │   └── generic "Condomínio R$ 610"[ref_495]
  │
  ├── Location & Date:
  │   ├── generic "Belo Horizonte, Santa Tereza"[ref_496]
  │   └── generic "19 de nov, 09:02"[ref_497]
  │
  ├── Image Gallery Controls:
  │   ├── button "Ir para o slide anterior"[ref_498]
  │   ├── button "Ir para o próximo slide"[ref_500]
  │   ├── image [ref_502]- Main property image
  │   └── list[ref_503]- Slide indicators
  │       ├── listitem "Slide 1"[ref_504, ref_505]
  │       ├── listitem "Slide 2"[ref_506, ref_507]
  │       ├── listitem "Slide 3"[ref_508, ref_509]
  │       ├── listitem "Slide 4"[ref_510, ref_511]
  │       ├── listitem "Slide 5"[ref_512, ref_513]
  │       └── listitem "Slide 6"[ref_514, ref_515]
  │
  └── button "Adicionar aos favoritos"[ref_516, ref_517]
```

#### Ad #2 Structure (ref_518):

```
region [ref_518]
  ├── link "CASA ANTGA EM PONTO NOBRE..."[ref_519]
  │   └── heading [ref_520]
  │
  ├── Property Attributes:
  │   ├── generic "2 quartos"[ref_521]
  │   ├── generic "227 metros quadrados"[ref_522]
  │   ├── generic "1 vaga de garagem"[ref_523]
  │   └── generic "2 banheiros"[ref_524]
  │
  ├── Pricing:
  │   ├── heading "R$ 3.000"[ref_525]
  │   └── generic "IPTU R$ 186"[ref_526]
  │       (Note: No condominium fee listed)
  │
  ├── Location & Date:
  │   ├── generic "Belo Horizonte, Santa Tereza"[ref_527]
  │   └── generic "21 de mar, 16:53"[ref_528]
  │
  └── [Similar image gallery and favorite button structure]
```

---

### 4.4 Data Extraction Pattern

**For each ad region, extract:**

python

```python
{
"title":"Text from heading element",
"url":"href from main link element",
"bedrooms":"Extract number from 'X quartos' generic",
"area_m2":"Extract number from 'X metros quadrados' generic",
"parking":"Extract number from 'X vaga de garagem' generic",
"bathrooms":"Extract number from 'X banheiro(s)' generic",
"price":"Extract from 'R$ X.XXX' heading",
"iptu":"Extract from 'IPTU R$ X' generic",
"condominium":"Extract from 'Condomínio R$ X' generic (may be absent)",
"location":"Text from location generic",
"date_posted":"Text from date generic",
"image_count":"Count of slide listitems",
"image_url":"src from image element"
}
```

---

### 4.5 Iterating Through Results

**Method 1: Using region references**

python

```python
# Results appear as sequential region elements starting from ref_486
for ref_id in[486,518,...]:# Continue sequence
    ad_data = extract_ad_data(ref_id)
```

**Method 2: Finding all ad regions**

python

```python
# Use find tool to locate all ad cards
find(query="property listing card", tabId=XXX)
# Or search for region elements with specific patterns
```

**Method 3: Scrolling and pagination**

python

```python
# Check for pagination controls
# Look for "Próxima página" button
# Navigate to next page and repeat extraction
```

---

## 5. COMPLETE WORKFLOW EXAMPLE

### 5.1 Setting Filters

python

```python
# Step 1: Set location via breadcrumb
left_click(ref="ref_446", tabId=XXX)# Click "Zona Leste"

# Step 2: Apply property type filters
form_input(ref="ref_137", value=True, tabId=XXX)# Apartamentos
form_input(ref="ref_142", value=True, tabId=XXX)# Casas

# Step 3: Set price range
form_input(ref="ref_181", value="1000", tabId=XXX)# Min
form_input(ref="ref_182", value="5000", tabId=XXX)# Max
left_click(ref="ref_183", tabId=XXX)# Apply

# Step 4: Select bedrooms
left_click(ref="ref_205", tabId=XXX)# 2 bedrooms

# Step 5: Check specific amenities
form_input(ref="ref_313", value=True, tabId=XXX)# Mobiliado

# Step 6: Set sorting
# Click on sorting combobox and select option
```

### 5.2 Validating Filters

python

```python
# Check URL contains expected parameters
current_url = get_current_url()
assert"estado-mg"in current_url
assert"zona-leste"in current_url

# Verify breadcrumb shows correct location
breadcrumb = read_page(ref_id="ref_437")
assert"Zona Leste"in breadcrumb

# Check results count updated
results_count = read_page(ref_id="ref_469")
# Parse count from "1 - 2 de 2 resultados"
```

### 5.3 Extracting Results

python

```python
# Read first ad
ad1 = read_page(ref_id="ref_486", depth=10)

# Extract data points
title = extract_text(ad1, ref="ref_488")
price = extract_text(ad1, ref="ref_493")
bedrooms = extract_number(ad1, ref="ref_489")
area = extract_number(ad1, ref="ref_490")
location = extract_text(ad1, ref="ref_496")
url = extract_href(ad1, ref="ref_487")

# Continue for all ads
all_ads =[]
for ref in[486,518,...]:
    ad_data = extract_ad(ref)
    all_ads.append(ad_data)
```

---

## 6. IMPORTANT NOTES

### 6.1 Dynamic Content

* The page may load additional content via JavaScript
* Use wait/scroll actions to ensure all content is loaded
* Some class names (like `FilterBoxClodoview_filters__u7_jv`) may be dynamically generated and change

### 6.2 Accessibility References

* Reference IDs (ref_XXX) are stable within a page load session
* After page navigation or refresh, references will change
* Always re-read the page after filter changes

### 6.3 Mobile vs Desktop

* The filter panel may be hidden in a modal on mobile
* Use the "Filtros" button [ref_432] to open filters on mobile
* The structure remains similar but container elements differ

### 6.4 Rate Limiting

* Implement delays between requests to avoid blocking
* OLX may have anti-scraping measures
* Consider using proper user-agent headers

---

## 7. SUMMARY CHECKLIST

### Location Management:

* ✅ Breadcrumb navigation identified (ref_437)
* ✅ Location search box documented (ref_463)
* ✅ URL structure analyzed
* ✅ Validation methods defined

### Filter System:

* ✅ All 14 filter types documented
* ✅ Checkbox filters mapped (property types, amenities)
* ✅ Range filters mapped (price, area, IPTU)
* ✅ Number selectors mapped (bedrooms, bathrooms, parking)
* ✅ Interaction methods defined
* ✅ Validation approach documented

### Results Extraction:

* ✅ Results container identified
* ✅ Individual ad structure mapped
* ✅ All data fields documented (11+ fields per ad)
* ✅ Image gallery structure analyzed
* ✅ Extraction pattern provided

---

**Documentation Complete** ✓

This documentation provides all necessary information to build robust scrapers or automation tools for OLX Brazil property listings, with detailed element references and interaction patterns.
