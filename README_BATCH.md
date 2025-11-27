# OLX Batch Scraper

A powerful wrapper for the OLX Brazil Property Scraper that enables scraping multiple neighborhoods/areas in a single run, with parallel or sequential processing.

## Quick Start

### Basic Usage

```bash
# Scrape 3 neighborhoods
python batch_scrape.py santa-teresa floresta centro

# Sequential processing (one at a time)
python batch_scrape.py --sequential santa-teresa floresta centro

# Custom settings
python batch_scrape.py --max-pages 5 --max-ads 50 santa-teresa floresta
```

### Help

```bash
python batch_scrape.py --help
```

## Features

✅ **Multiple Areas**: Scrape multiple neighborhoods in one run
✅ **Parallel & Sequential**: Choose concurrent or one-at-a-time processing
✅ **Consolidated Results**: Automatic batch summary with statistics
✅ **Flexible Configuration**: Override settings per run
✅ **Progress Tracking**: Real-time progress for each area
✅ **Error Handling**: Graceful handling of failures, partial results
✅ **Customizable Output**: Organize results in custom directories

## How It Works

1. **Base Configuration**: Loads settings from `config.yaml`
2. **URL Modification**: Replaces the area (last URL segment) for each target neighborhood
3. **Parallel/Sequential**: Processes areas concurrently or one-by-one
4. **Individual Results**: Saves each area's data to separate JSON files
5. **Batch Summary**: Creates consolidated summary with aggregate statistics

## Command Line Arguments

### Required Arguments

- `areas`: List of neighborhood names (e.g., `santa-teresa floresta centro`)

### Optional Arguments

| Argument | Description | Example |
|----------|-------------|---------|
| `--config`, `-c` | Config file path | `--config my_config.yaml` |
| `--sequential`, `-s` | Process areas one at a time | `--sequential` |
| `--output-dir`, `-o` | Custom output directory | `--output-dir results/batch1` |
| `--headless` | Browser visibility | `--headless true` |
| `--max-pages`, `-m` | Max pages per area | `--max-pages 10` |
| `--max-ads`, `-a` | Max ads per area | `--max-ads 100` |

## Examples

### Quick Survey

Scrape a few pages from each area:

```bash
python batch_scrape.py --max-pages 2 --max-ads 10 \
  santa-teresa floresta centro
```

### Deep Dive

Thorough scraping of specific areas:

```bash
python batch_scrape.py --sequential --max-pages 15 --max-ads 150 \
  santa-teresa floresta
```

### Production Run

Headless mode with custom output:

```bash
python batch_scrape.py \
  --headless true \
  --sequential \
  --output-dir results/2025-01-26 \
  --max-pages 10 \
  santa-teresa floresta centro savassi
```

### Zone-Based Search

Search all neighborhoods in a zone:

```bash
# Zona Leste (East Zone of Belo Horizonte)
python batch_scrape.py --sequential \
  santa-teresa floresta horto sagrada-familia sao-lucas
```

## Output Files

### Individual Area Results

Format: `olx_{area}_{timestamp}.json`

```json
{
  "metadata": {
    "breadcrumb": ["Brasil", "MG", "Belo Horizonte", "Santa Teresa"],
    "url": "https://...",
    "total_results": 234,
    "ads_scraped": 45,
    "pages_scraped": 5
  },
  "filters": { ... },
  "ads": [ ... ]
}
```

### Batch Summary

Format: `batch_summary_{timestamp}.json`

```json
{
  "batch_info": {
    "timestamp": "2025-01-26T14:30:00",
    "areas_requested": ["santa-teresa", "floresta", "centro"],
    "areas_successful": ["santa-teresa", "floresta"],
    "successful_count": 2
  },
  "aggregate_stats": {
    "total_ads": 93,
    "total_pages": 10,
    "price_range": {
      "min": 800,
      "max": 5500,
      "avg": 2350
    }
  },
  "areas": {
    "santa-teresa": {
      "ads_scraped": 45,
      "pages_scraped": 5,
      "sample_ads": [ ... ]
    }
  }
}
```

## Area Name Format

Area names should be:
- Lowercase
- Spaces replaced with hyphens
- No special characters

**Examples:**
- ✅ `santa-teresa`
- ✅ `floresta`
- ✅ `sao-paulo`
- ❌ `Santa Teresa` (has space)
- ❌ `Floresta` (uppercase)

## Parallel vs Sequential

### Parallel Mode (Default)

```bash
python batch_scrape.py santa-teresa floresta centro
```

**Pros:** Faster (all areas scrape simultaneously)
**Cons:** Higher resource usage, may trigger rate limits
**Best for:** 2-4 areas

### Sequential Mode

```bash
python batch_scrape.py --sequential santa-teresa floresta centro
```

**Pros:** Lower resource usage, more stable
**Cons:** Slower (processes one-by-one)
**Best for:** 5+ areas, stability concerns

## Advanced Usage

### Programmatic Usage

Use the `BatchScraper` class directly in Python:

```python
from batch_scrape import BatchScraper
import asyncio

async def main():
    scraper = BatchScraper(
        areas=['santa-teresa', 'floresta'],
        config_path='config.yaml',
        sequential=True,
        max_pages=5
    )

    results = await scraper.run()

    # Process results
    for area, result in results.items():
        print(f"{area}: {len(result.ads)} ads")

asyncio.run(main())
```

See `examples/programmatic_usage.py` for more examples.

### Scheduled Runs

#### Windows Task Scheduler

Create `run_daily.bat`:

```batch
@echo off
cd C:\_Lucx\Projects\olx_scraper\imovel
set OUTPUT_DIR=results\%DATE:~-4%%DATE:~-7,2%%DATE:~-10,2%
python batch_scrape.py --headless true --sequential ^
  --output-dir %OUTPUT_DIR% santa-teresa floresta centro
```

Schedule in Task Scheduler.

#### Linux Cron

```bash
# Daily at 2 AM
0 2 * * * cd /path/to/imovel && python batch_scrape.py --headless true --sequential santa-teresa floresta centro
```

## Tips & Best Practices

### 1. Start Small

Test with limited scope first:

```bash
python batch_scrape.py --max-pages 1 --max-ads 5 santa-teresa floresta
```

### 2. Use Sequential for Stability

When scraping many areas:

```bash
python batch_scrape.py --sequential santa-teresa floresta centro savassi funcionarios
```

### 3. Organize Output

Use dated directories:

```bash
python batch_scrape.py --output-dir results/$(date +%Y%m%d) santa-teresa floresta
```

### 4. Handle Interruptions

Press Ctrl+C to stop gracefully. The script will:
- Close browsers properly
- Save completed area results
- Generate summary of progress

## Common Issues

### "Failed to load listing page"

**Cause:** Invalid URL or area name
**Solution:** Verify area names are lowercase with hyphens

### Blocked/Captcha

**Cause:** Too many concurrent requests
**Solution:** Use `--sequential` mode or increase delays in config

### High Memory Usage

**Cause:** Too many parallel browsers
**Solution:** Use `--sequential` or reduce `max_pages`/`max_ads`

## File Structure

```
imovel/
├── batch_scrape.py          # Main batch scraper script
├── main.py                  # Original single-area scraper
├── config.yaml              # Base configuration
├── BATCH_USAGE.md          # Detailed usage guide
├── README_BATCH.md         # This file
├── examples/
│   ├── batch_examples.sh   # Shell script examples
│   ├── batch_examples.bat  # Windows batch examples
│   └── programmatic_usage.py # Python API examples
└── output/
    ├── olx_santa-teresa_*.json
    ├── olx_floresta_*.json
    └── batch_summary_*.json
```

## Related Documentation

- **[BATCH_USAGE.md](BATCH_USAGE.md)**: Comprehensive usage guide with examples
- **[examples/](examples/)**: Example scripts and templates
- **Main scraper README**: Documentation for single-area scraper

## Integration

### Data Analysis

```python
import json

# Load batch summary
with open('output/batch_summary_20250126.json') as f:
    summary = json.load(f)

# Analyze
total_ads = summary['aggregate_stats']['total_ads']
price_avg = summary['aggregate_stats']['price_range']['avg']

print(f"Scraped {total_ads} ads with average price: R$ {price_avg:,}")
```

### Command Line (jq)

```bash
# Total ads
jq '.aggregate_stats.total_ads' output/batch_summary_*.json

# Price statistics
jq '.aggregate_stats.price_range' output/batch_summary_*.json

# List successful areas
jq '.batch_info.areas_successful[]' output/batch_summary_*.json
```

## Requirements

Same as the main scraper:
- Python 3.9+
- patchright (stealth browser)
- pydantic
- PyYAML

```bash
pip install -r requirements.txt
```

## Performance

**Parallel mode (3 areas):**
- ~10-15 minutes total
- All areas scrape simultaneously
- Higher resource usage

**Sequential mode (3 areas):**
- ~30-45 minutes total
- One area at a time
- Lower resource usage

Times depend on `max_pages`, `max_ads`, and delays configured.

## Support

For issues or questions:
1. Check [BATCH_USAGE.md](BATCH_USAGE.md) for detailed examples
2. Review [examples/](examples/) for usage patterns
3. Test with `--headless false` to debug visually

## License

Same as the main OLX scraper project.
