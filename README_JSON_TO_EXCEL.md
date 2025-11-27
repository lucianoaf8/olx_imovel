# OLX JSON to Excel Converter

Converts OLX scraper JSON output files to Excel format with proper handling of image URLs.

## Features

- **Ads Only**: Processes only ads data, skips metadata and filters
- **Array Handling**: Converts arrays (property_features, condo_features) to comma-separated strings
- **Image URLs**: Places each image URL in a separate column at the end of each row
- **Batch Processing**: Convert multiple JSON files at once
- **Clean Output**: Professional Excel format ready for analysis

## Installation

Install required dependencies:

```bash
pip install pandas openpyxl
```

## Usage

### Convert Single File

```bash
# Basic usage - creates Excel file in same directory as JSON
python json_to_excel.py output\olx_zona_leste_santa_teresa_20251126_175112.json

# Custom output location
python json_to_excel.py input.json -o custom_output.xlsx
```

### Batch Convert All JSON Files

```bash
# Convert all JSON files in a directory
python json_to_excel.py --batch output/

# Batch convert with custom output directory
python json_to_excel.py --batch output/ -o excel_output/
```

## Excel Output Structure

### Regular Columns (in order)
1. `url` - Ad URL
2. `ad_id` - Unique ad identifier
3. `title` - Property title
4. `description` - Full description
5. `bedrooms` - Number of bedrooms
6. `bathrooms` - Number of bathrooms
7. `area_m2` - Area in square meters
8. `garages` - Number of parking spaces
9. `suites` - Number of suites
10. `price` - Monthly rent price
11. `price_formatted` - Formatted price (R$)
12. `old_price` - Previous price (if any)
13. `old_price_formatted` - Formatted old price
14. `iptu` - Property tax (IPTU)
15. `condominio` - Condo fee
16. `total_monthly` - Total monthly cost
17. `city` - City
18. `state` - State
19. `neighborhood` - Neighborhood
20. `zone` - Zone (if available)
21. `address` - Street address (if available)
22. `cep` - Postal code (if available)
23. `location_raw` - Raw location string
24. `advertiser_type` - Professional or Individual
25. `advertiser_name` - Advertiser name
26. `advertiser_since` - Member since date
27. `phone_available` - Phone contact available
28. `whatsapp_available` - WhatsApp available
29. `date_published` - Publication date
30. `date_display` - Display date
31. `views` - Number of views
32. `favorites` - Number of favorites
33. `is_sponsored` - Sponsored ad flag
34. `scraped_at` - Scraping timestamp
35. `extraction_success` - Extraction success flag
36. `property_features` - Property features (comma-separated)
37. `condo_features` - Condo features (comma-separated)
38. `extraction_errors` - Any extraction errors (comma-separated)
39. `image_count` - Total number of images

### Image Columns (at the end)
- `image_1` - First image URL
- `image_2` - Second image URL
- `image_3` - Third image URL
- ... (continues based on maximum images found across all ads)

## Example Output

For a file with 2 ads where one has 17 images and another has 20 images:
- Total columns: 59 (39 regular columns + 20 image columns)
- Each row contains all property data followed by image URLs

## Command Line Options

```
positional arguments:
  input                 Input JSON file or directory (with --batch)

options:
  -h, --help            Show help message
  -o, --output          Output Excel file or directory (with --batch)
  --batch               Batch convert all JSON files in input directory
```

## Examples

### Single File Conversion
```bash
python json_to_excel.py output\olx_zona_leste_santa_teresa_20251126_175112.json
```
Output:
```
Loading JSON file: output\olx_zona_leste_santa_teresa_20251126_175112.json
Found 2 ads in JSON file
Exporting to Excel: output\olx_zona_leste_santa_teresa_20251126_175112.xlsx
[SUCCESS] Created Excel file with 2 rows
   Columns: 59
   Output: output\olx_zona_leste_santa_teresa_20251126_175112.xlsx
```

### Batch Conversion
```bash
python json_to_excel.py --batch output/
```
Output:
```
Found 2 JSON files to convert
------------------------------------------------------------
Loading JSON file: output\olx_zona_leste_santa_teresa_20251126_173212.json
Found 2 ads in JSON file
Exporting to Excel: output\olx_zona_leste_santa_teresa_20251126_173212.xlsx
[SUCCESS] Created Excel file with 2 rows
   Columns: 59
   Output: output\olx_zona_leste_santa_teresa_20251126_173212.xlsx
------------------------------------------------------------
...
```

## Notes

- The script automatically determines the maximum number of images across all ads and creates that many image columns
- Empty cells are filled with empty strings for ads with fewer images
- All text encoding is handled properly (UTF-8)
- The script preserves all data types (numbers, booleans, strings, nulls)

## Troubleshooting

**ModuleNotFoundError: No module named 'pandas'**
```bash
pip install pandas openpyxl
```

**File not found error**
- Check that the file path is correct
- Use quotes around paths with spaces

**No JSON files found**
- Verify the directory path is correct
- Ensure files have .json extension
