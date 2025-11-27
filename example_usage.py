#!/usr/bin/env python3
"""
Example usage of the json_to_excel converter

This script demonstrates how to use the converter programmatically
in your own Python scripts.
"""

from json_to_excel import convert_json_to_excel, batch_convert
from pathlib import Path


def example_single_file():
    """Convert a single JSON file to Excel."""
    print("=" * 60)
    print("Example 1: Convert single file")
    print("=" * 60)

    json_file = "output/olx_zona_leste_santa_teresa_20251126_175112.json"
    output_file = convert_json_to_excel(json_file)

    print(f"\nConverted: {json_file}")
    print(f"Output: {output_file}\n")


def example_single_file_custom_output():
    """Convert a single JSON file with custom output path."""
    print("=" * 60)
    print("Example 2: Convert with custom output path")
    print("=" * 60)

    json_file = "output/olx_zona_leste_santa_teresa_20251126_173212.json"
    output_file = "custom_output.xlsx"

    result = convert_json_to_excel(json_file, output_file)

    print(f"\nConverted: {json_file}")
    print(f"Output: {result}\n")


def example_batch_conversion():
    """Batch convert all JSON files in a directory."""
    print("=" * 60)
    print("Example 3: Batch convert all files")
    print("=" * 60)

    input_dir = "output"

    print(f"\nBatch converting all JSON files in: {input_dir}")
    batch_convert(input_dir)
    print()


def example_batch_with_output_dir():
    """Batch convert with separate output directory."""
    print("=" * 60)
    print("Example 4: Batch convert with output directory")
    print("=" * 60)

    input_dir = "output"
    output_dir = "excel_exports"

    # Create output directory if it doesn't exist
    Path(output_dir).mkdir(exist_ok=True)

    print(f"\nBatch converting:")
    print(f"  Input: {input_dir}")
    print(f"  Output: {output_dir}")

    batch_convert(input_dir, output_dir)
    print()


def example_integration():
    """
    Example of integrating the converter into a larger workflow.

    This could be part of your scraping pipeline where you automatically
    convert JSON files to Excel after scraping is complete.
    """
    print("=" * 60)
    print("Example 5: Integration into scraping workflow")
    print("=" * 60)

    # Simulate scraping workflow
    scraping_output_dir = "output"
    excel_export_dir = "exports"

    print("\nWorkflow:")
    print("1. Run OLX scraper (simulated)")
    print("2. Check for new JSON files")
    print("3. Convert to Excel automatically")

    # Create export directory
    Path(excel_export_dir).mkdir(exist_ok=True)

    # Find all JSON files in output directory
    json_files = list(Path(scraping_output_dir).glob("*.json"))

    print(f"\nFound {len(json_files)} JSON files to convert")

    # Convert each file
    for json_file in json_files:
        output_file = Path(excel_export_dir) / f"{json_file.stem}.xlsx"

        # Check if Excel file already exists and is newer than JSON
        if output_file.exists():
            json_time = json_file.stat().st_mtime
            excel_time = output_file.stat().st_mtime

            if excel_time > json_time:
                print(f"  Skipping {json_file.name} (Excel file is up to date)")
                continue

        # Convert
        print(f"  Converting {json_file.name}...")
        convert_json_to_excel(str(json_file), str(output_file))

    print("\nWorkflow complete!")
    print(f"Excel files available in: {excel_export_dir}/\n")


if __name__ == "__main__":
    # Run all examples
    # Uncomment the examples you want to run:

    example_single_file()
    # example_single_file_custom_output()
    # example_batch_conversion()
    # example_batch_with_output_dir()
    # example_integration()

    print("\n" + "=" * 60)
    print("Examples complete!")
    print("=" * 60)
