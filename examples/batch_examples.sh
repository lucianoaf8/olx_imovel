#!/bin/bash
# Batch Scraper Examples
# Common usage patterns for the OLX batch scraper

# ============================================
# BASIC EXAMPLES
# ============================================

# Example 1: Quick survey of 3 neighborhoods
python batch_scrape.py --max-pages 2 --max-ads 10 \
  santa-teresa floresta centro

# Example 2: Deep dive into 2 neighborhoods
python batch_scrape.py --max-pages 10 --max-ads 100 \
  santa-teresa floresta

# Example 3: All neighborhoods in Zona Leste (sequential)
python batch_scrape.py --sequential --max-pages 5 \
  santa-teresa floresta horto sagrada-familia sao-lucas

# ============================================
# PRODUCTION EXAMPLES
# ============================================

# Example 4: Headless mode for automated runs
python batch_scrape.py \
  --headless true \
  --sequential \
  --max-pages 10 \
  --output-dir "results/$(date +%Y%m%d)" \
  santa-teresa floresta centro savassi

# Example 5: Comprehensive neighborhood analysis
python batch_scrape.py \
  --config config.yaml \
  --output-dir "results/comprehensive_$(date +%Y%m%d_%H%M%S)" \
  --max-pages 15 \
  --max-ads 150 \
  --sequential \
  santa-teresa floresta centro savassi funcionarios mangabeiras

# ============================================
# SPECIALIZED EXAMPLES
# ============================================

# Example 6: Testing/debugging (visible browser, few results)
python batch_scrape.py \
  --headless false \
  --max-pages 1 \
  --max-ads 3 \
  santa-teresa floresta

# Example 7: Specific neighborhoods with custom config
python batch_scrape.py \
  --config config_luxury.yaml \
  --output-dir results/luxury_areas \
  --max-pages 8 \
  belvedere mangabeiras cidade-jardim

# Example 8: Budget-friendly areas
python batch_scrape.py \
  --config config_budget.yaml \
  --output-dir results/budget_areas \
  --sequential \
  horto floresta sao-lucas

# ============================================
# SCHEDULED RUN EXAMPLES
# ============================================

# Example 9: Daily morning run (for cron)
python batch_scrape.py \
  --headless true \
  --sequential \
  --output-dir "results/daily/$(date +%Y%m%d)" \
  --max-pages 10 \
  santa-teresa floresta centro

# Example 10: Weekly comprehensive scan
python batch_scrape.py \
  --headless true \
  --sequential \
  --output-dir "results/weekly/$(date +%Y_week%V)" \
  --max-pages 20 \
  --max-ads 200 \
  santa-teresa floresta centro savassi funcionarios \
  mangabeiras lourdes santo-agostinho serra cidade-jardim

# ============================================
# COMPARISON EXAMPLES
# ============================================

# Example 11: Compare same areas at different times
# Morning run
python batch_scrape.py \
  --output-dir "results/comparison/morning_$(date +%Y%m%d)" \
  --max-pages 5 \
  santa-teresa floresta centro

# Evening run (run later same day)
# python batch_scrape.py \
#   --output-dir "results/comparison/evening_$(date +%Y%m%d)" \
#   --max-pages 5 \
#   santa-teresa floresta centro

# ============================================
# ZONE-BASED EXAMPLES
# ============================================

# Example 12: Zona Leste (East Zone)
python batch_scrape.py \
  --sequential \
  --output-dir results/zona_leste \
  santa-teresa floresta horto sagrada-familia \
  sao-lucas carlos-prates

# Example 13: Zona Sul (South Zone)
python batch_scrape.py \
  --sequential \
  --output-dir results/zona_sul \
  savassi funcionarios lourdes santo-agostinho \
  mangabeiras belvedere

# Example 14: Centro e região
python batch_scrape.py \
  --sequential \
  --output-dir results/centro_regiao \
  centro barro-preto santa-efigenia floresta

# ============================================
# SPECIAL USE CASES
# ============================================

# Example 15: Monitor high-demand areas (run frequently)
python batch_scrape.py \
  --headless true \
  --max-pages 3 \
  --max-ads 30 \
  --output-dir "results/hotspots/$(date +%Y%m%d_%H%M)" \
  savassi lourdes belvedere

# Example 16: Complete city overview (long-running)
python batch_scrape.py \
  --headless true \
  --sequential \
  --max-pages 15 \
  --output-dir "results/complete_city/$(date +%Y%m%d)" \
  santa-teresa floresta centro savassi funcionarios \
  mangabeiras lourdes santo-agostinho serra cidade-jardim \
  belvedere horto sagrada-familia sao-lucas carlos-prates \
  barro-preto santa-efigenia

# Note: The complete city overview can take several hours to complete!
