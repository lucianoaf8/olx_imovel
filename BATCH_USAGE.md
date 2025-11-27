# Batch Scraper Usage Guide

## Overview

The `batch_scrape.py` script allows you to scrape multiple neighborhoods/areas at once, making it easy to collect property data from different locations in a single run.

## Basic Usage

### Simple Batch Scraping

Scrape multiple neighborhoods with default settings:

```bash
python batch_scrape.py santa-teresa floresta centro
```

This will:
- Use the base URL from `config.yaml`
- Replace the area (last URL segment) with each specified neighborhood
- Run in parallel (all areas scraping simultaneously)
- Save results to the configured output directory

### Sequential Processing

Process one area at a time (useful for avoiding rate limits or resource constraints):

```bash
python batch_scrape.py --sequential santa-teresa floresta centro
```

## Advanced Usage

### Custom Configuration

Use a different config file:

```bash
python batch_scrape.py --config config_bh.yaml santa-teresa floresta centro mangabeiras
```

### Override Settings

Override specific settings from the command line:

```bash
# Run in headless mode with limited pages
python batch_scrape.py --headless true --max-pages 3 santa-teresa floresta

# Scrape more ads per area
python batch_scrape.py --max-ads 50 --max-pages 10 santa-teresa floresta centro

# Custom output directory
python batch_scrape.py --output-dir results/2025-01-26 santa-teresa floresta
```

### Combining Options

```bash
python batch_scrape.py \
  --config config_bh.yaml \
  --output-dir results/batch_bh_east \
  --max-pages 5 \
  --max-ads 30 \
  --sequential \
  santa-teresa floresta savassi funcionarios
```

## Examples by Use Case

### 1. Quick Survey of Multiple Neighborhoods

Scrape a few pages from each area to get an overview:

```bash
python batch_scrape.py --max-pages 2 --max-ads 10 \
  santa-teresa floresta centro savassi funcionarios
```

### 2. Deep Dive into Specific Areas

Thorough scraping of fewer neighborhoods:

```bash
python batch_scrape.py --max-pages 20 --max-ads 200 \
  santa-teresa floresta
```

### 3. Entire Zone Search

Search all neighborhoods in a zone (e.g., Zona Leste of Belo Horizonte):

```bash
python batch_scrape.py --sequential --max-pages 10 \
  santa-teresa floresta horto sao-lucas sagrada-familia
```

### 4. Production/Scheduled Run

Headless mode with comprehensive scraping:

```bash
python batch_scrape.py \
  --headless true \
  --sequential \
  --output-dir results/$(date +%Y%m%d) \
  --max-pages 15 \
  santa-teresa floresta centro savassi
```

## Output Files

After running, you'll find:

1. **Individual area results**: `olx_{area}_{timestamp}.json`
   - One file per successfully scraped area
   - Contains all ads with full details

2. **Batch summary**: `batch_summary_{timestamp}.json`
   - Consolidated overview of all areas
   - Success/failure status
   - Aggregate statistics
   - Sample ads from each area

## Understanding the Output

### Batch Summary Structure

```json
{
  "batch_info": {
    "timestamp": "2025-01-26T14:30:00",
    "areas_requested": ["santa-teresa", "floresta", "centro"],
    "areas_successful": ["santa-teresa", "floresta"],
    "areas_failed": ["centro"],
    "successful_count": 2,
    "failed_count": 1
  },
  "configuration": {
    "max_pages": 5,
    "max_ads": 50,
    "headless": true
  },
  "areas": {
    "santa-teresa": {
      "ads_scraped": 45,
      "pages_scraped": 5,
      "total_results": 234,
      "sample_ads": [...]
    },
    "floresta": {
      "ads_scraped": 48,
      "pages_scraped": 5,
      "total_results": 189,
      "sample_ads": [...]
    }
  },
  "aggregate_stats": {
    "total_ads": 93,
    "total_pages": 10,
    "avg_ads_per_area": 46.5,
    "price_range": {
      "min": 800,
      "max": 5500,
      "avg": 2350
    }
  },
  "errors": {
    "centro": "Failed to load listing page"
  }
}
```

## Tips & Best Practices

### 1. Start Small

Test with a small number of areas and limited pages:

```bash
python batch_scrape.py --max-pages 1 --max-ads 5 santa-teresa floresta
```

### 2. Use Sequential for Stability

If scraping many areas or experiencing issues, use sequential mode:

```bash
python batch_scrape.py --sequential santa-teresa floresta centro
```

### 3. Organize Output by Date

Create dated output directories for better organization:

```bash
python batch_scrape.py --output-dir results/2025-01-26 santa-teresa floresta
```

### 4. Monitor Progress

The script provides real-time progress for each area:

```
[santa-teresa] Starting stealth browser...
[santa-teresa] Navigating to: https://...
[santa-teresa] Starting stealth scrape...
Scanning page 1...
  Found 20 ads (total URLs: 20)
```

### 5. Handle Interruptions

You can safely interrupt (Ctrl+C) and the script will:
- Close all browsers gracefully
- Save any completed area results
- Generate a summary of what was completed

## Parallel vs Sequential Mode

### Parallel Mode (Default)

**Advantages:**
- Faster - all areas scrape simultaneously
- Efficient use of time

**Disadvantages:**
- Higher resource usage (multiple browsers)
- May trigger rate limits if too many concurrent requests

### Sequential Mode (`--sequential`)

**Advantages:**
- Lower resource usage (one browser at a time)
- More stable, less likely to trigger detection
- Easier to monitor and debug

**Disadvantages:**
- Slower - areas processed one after another

**Recommendation:** Use parallel for 2-4 areas, sequential for 5+ areas or if experiencing issues.

## Common Issues & Solutions

### Issue: "Failed to load listing page"

**Solution:** The URL or area name is invalid. Check that:
- The base URL in config.yaml is valid
- Area names are spelled correctly (lowercase, hyphens)

### Issue: Blocked/Captcha

**Solution:**
- Use sequential mode: `--sequential`
- Increase delays in config.yaml
- Run fewer concurrent browsers
- Don't scrape too aggressively

### Issue: High memory usage

**Solution:**
- Use sequential mode: `--sequential`
- Reduce `max_pages` and `max_ads`
- Close other applications

### Issue: Incomplete results

**Solution:**
- Check `batch_summary_*.json` for errors
- Increase timeout in config.yaml
- Disable headless mode for debugging: `--headless false`

## Area Name Format

Area names should be:
- Lowercase
- Spaces replaced with hyphens
- No special characters

**Valid examples:**
- `santa-teresa`
- `floresta`
- `belo-horizonte`
- `sao-paulo`

**Invalid examples:**
- ~~`Santa Teresa`~~ (has space)
- ~~`Floresta`~~ (uppercase)
- ~~`são-paulo`~~ (special characters)

## Integration with Analysis Tools

The JSON output can be easily analyzed:

### Python

```python
import json

# Load batch summary
with open('output/batch_summary_20250126.json') as f:
    summary = json.load(f)

# Analyze price ranges by area
for area, data in summary['areas'].items():
    print(f"{area}: {data['ads_scraped']} ads")

# Load individual area results
with open('output/olx_santa-teresa_20250126.json') as f:
    santa_teresa_data = json.load(f)

# Filter by criteria
expensive_ads = [
    ad for ad in santa_teresa_data['ads']
    if ad['price'] and ad['price'] > 3000
]
```

### Command Line (jq)

```bash
# Count total ads
jq '.aggregate_stats.total_ads' output/batch_summary_*.json

# List all areas
jq '.batch_info.areas_successful[]' output/batch_summary_*.json

# Get price statistics
jq '.aggregate_stats.price_range' output/batch_summary_*.json
```

## Scheduling Automated Runs

### Windows Task Scheduler

Create a batch file `run_batch_scrape.bat`:

```batch
@echo off
cd C:\_Lucx\Projects\olx_scraper\imovel
python batch_scrape.py --headless true --sequential --output-dir results\%DATE% santa-teresa floresta centro
```

Schedule in Task Scheduler to run daily.

### Linux Cron

```bash
# Run daily at 2 AM
0 2 * * * cd /path/to/imovel && python batch_scrape.py --headless true --sequential santa-teresa floresta centro
```

## Next Steps

After scraping:

1. Review the batch summary file for overview
2. Analyze individual area JSON files for detailed data
3. Import into database or analysis tools
4. Compare prices across neighborhoods
5. Track changes over time with repeated runs
