#!/usr/bin/env python3
"""
OLX JSON to Excel Converter

Converts OLX scraper JSON output files to Excel format.
- Processes only ads data (skips metadata and filters)
- Handles array fields as comma-separated strings
- Places image URLs as separate columns at the end of each row
"""

import json
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any
import argparse
from datetime import datetime


def load_json_file(filepath: str) -> Dict[str, Any]:
    """Load and parse JSON file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def process_ads_data(ads: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Process ads data into a pandas DataFrame.

    Args:
        ads: List of ad dictionaries from JSON

    Returns:
        DataFrame with processed ad data
    """
    if not ads:
        print("Warning: No ads found in JSON file")
        return pd.DataFrame()

    # Find maximum number of images across all ads
    max_images = max((len(ad.get('image_urls', [])) for ad in ads), default=0)

    processed_rows = []

    for ad in ads:
        # Create base row with all non-array, non-image fields
        row = {
            'url': ad.get('url', ''),
            'ad_id': ad.get('ad_id', ''),
            'title': ad.get('title', ''),
            'description': ad.get('description', ''),
            'bedrooms': ad.get('bedrooms'),
            'bathrooms': ad.get('bathrooms'),
            'area_m2': ad.get('area_m2'),
            'garages': ad.get('garages'),
            'suites': ad.get('suites'),
            'price': ad.get('price'),
            'price_formatted': ad.get('price_formatted', ''),
            'old_price': ad.get('old_price'),
            'old_price_formatted': ad.get('old_price_formatted', ''),
            'iptu': ad.get('iptu'),
            'condominio': ad.get('condominio'),
            'total_monthly': ad.get('total_monthly'),
            'city': ad.get('city', ''),
            'state': ad.get('state', ''),
            'neighborhood': ad.get('neighborhood', ''),
            'zone': ad.get('zone', ''),
            'address': ad.get('address', ''),
            'cep': ad.get('cep', ''),
            'location_raw': ad.get('location_raw', ''),
            'advertiser_type': ad.get('advertiser_type', ''),
            'advertiser_name': ad.get('advertiser_name', ''),
            'advertiser_since': ad.get('advertiser_since', ''),
            'phone_available': ad.get('phone_available'),
            'whatsapp_available': ad.get('whatsapp_available'),
            'date_published': ad.get('date_published', ''),
            'date_display': ad.get('date_display', ''),
            'views': ad.get('views'),
            'favorites': ad.get('favorites'),
            'is_sponsored': ad.get('is_sponsored'),
            'scraped_at': ad.get('scraped_at', ''),
            'extraction_success': ad.get('extraction_success'),
        }

        # Handle array fields - join as comma-separated strings
        property_features = ad.get('property_features', [])
        row['property_features'] = ', '.join(property_features) if property_features else ''

        condo_features = ad.get('condo_features', [])
        row['condo_features'] = ', '.join(condo_features) if condo_features else ''

        extraction_errors = ad.get('extraction_errors', [])
        row['extraction_errors'] = ', '.join(extraction_errors) if extraction_errors else ''

        row['image_count'] = ad.get('image_count', 0)

        # Add image URLs as separate columns at the end
        image_urls = ad.get('image_urls', [])
        for i in range(max_images):
            column_name = f'image_{i+1}'
            row[column_name] = image_urls[i] if i < len(image_urls) else ''

        processed_rows.append(row)

    return pd.DataFrame(processed_rows)


def convert_json_to_excel(json_filepath: str, output_filepath: str = None) -> str:
    """
    Convert OLX JSON file to Excel format.

    Args:
        json_filepath: Path to input JSON file
        output_filepath: Path to output Excel file (optional)

    Returns:
        Path to created Excel file
    """
    # Load JSON data
    print(f"Loading JSON file: {json_filepath}")
    data = load_json_file(json_filepath)

    # Extract ads
    ads = data.get('ads', [])
    print(f"Found {len(ads)} ads in JSON file")

    # Process ads into DataFrame
    df = process_ads_data(ads)

    if df.empty:
        print("No data to export")
        return None

    # Generate output filename if not provided
    if output_filepath is None:
        input_path = Path(json_filepath)
        output_filepath = input_path.parent / f"{input_path.stem}.xlsx"

    # Export to Excel
    print(f"Exporting to Excel: {output_filepath}")
    df.to_excel(output_filepath, index=False, engine='openpyxl')

    print(f"[SUCCESS] Created Excel file with {len(df)} rows")
    print(f"   Columns: {len(df.columns)}")
    print(f"   Output: {output_filepath}")

    return str(output_filepath)


def batch_convert(input_dir: str, output_dir: str = None):
    """
    Convert all JSON files in a directory to Excel.

    Args:
        input_dir: Directory containing JSON files
        output_dir: Directory for output Excel files (optional, defaults to input_dir)
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir) if output_dir else input_path

    # Create output directory if it doesn't exist
    output_path.mkdir(parents=True, exist_ok=True)

    # Find all JSON files
    json_files = list(input_path.glob('*.json'))

    if not json_files:
        print(f"No JSON files found in {input_dir}")
        return

    print(f"Found {len(json_files)} JSON files to convert")
    print("-" * 60)

    for json_file in json_files:
        output_file = output_path / f"{json_file.stem}.xlsx"
        try:
            convert_json_to_excel(str(json_file), str(output_file))
        except Exception as e:
            print(f"[ERROR] Error converting {json_file.name}: {e}")
        print("-" * 60)


def main():
    """Main entry point for CLI usage."""
    parser = argparse.ArgumentParser(
        description='Convert OLX JSON scraper output to Excel format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert single file
  python json_to_excel.py input.json

  # Convert single file with custom output
  python json_to_excel.py input.json -o output.xlsx

  # Batch convert all JSON files in directory
  python json_to_excel.py --batch output/

  # Batch convert with separate output directory
  python json_to_excel.py --batch output/ -o excel_output/
        """
    )

    parser.add_argument(
        'input',
        help='Input JSON file or directory (with --batch)'
    )

    parser.add_argument(
        '-o', '--output',
        help='Output Excel file or directory (with --batch)'
    )

    parser.add_argument(
        '--batch',
        action='store_true',
        help='Batch convert all JSON files in input directory'
    )

    args = parser.parse_args()

    try:
        if args.batch:
            batch_convert(args.input, args.output)
        else:
            convert_json_to_excel(args.input, args.output)
    except FileNotFoundError as e:
        print(f"[ERROR] File not found: {e}")
        return 1
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
