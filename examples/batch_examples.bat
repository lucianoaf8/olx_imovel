@echo off
REM Batch Scraper Examples for Windows
REM Common usage patterns for the OLX batch scraper

REM ============================================
REM BASIC EXAMPLES
REM ============================================

REM Example 1: Quick survey of 3 neighborhoods
REM python batch_scrape.py --max-pages 2 --max-ads 10 santa-teresa floresta centro

REM Example 2: Deep dive into 2 neighborhoods
REM python batch_scrape.py --max-pages 10 --max-ads 100 santa-teresa floresta

REM Example 3: All neighborhoods in Zona Leste (sequential)
REM python batch_scrape.py --sequential --max-pages 5 santa-teresa floresta horto sagrada-familia sao-lucas

REM ============================================
REM PRODUCTION EXAMPLES
REM ============================================

REM Example 4: Headless mode for automated runs
set OUTPUT_DIR=results\%DATE:~-4%%DATE:~-7,2%%DATE:~-10,2%
REM python batch_scrape.py --headless true --sequential --max-pages 10 --output-dir %OUTPUT_DIR% santa-teresa floresta centro savassi

REM Example 5: Comprehensive neighborhood analysis
set TIMESTAMP=%DATE:~-4%%DATE:~-7,2%%DATE:~-10,2%_%TIME:~0,2%%TIME:~3,2%%TIME:~6,2%
set TIMESTAMP=%TIMESTAMP: =0%
REM python batch_scrape.py --config config.yaml --output-dir results\comprehensive_%TIMESTAMP% --max-pages 15 --max-ads 150 --sequential santa-teresa floresta centro savassi funcionarios mangabeiras

REM ============================================
REM SPECIALIZED EXAMPLES
REM ============================================

REM Example 6: Testing/debugging (visible browser, few results)
REM python batch_scrape.py --headless false --max-pages 1 --max-ads 3 santa-teresa floresta

REM Example 7: Specific neighborhoods with custom config
REM python batch_scrape.py --config config_luxury.yaml --output-dir results\luxury_areas --max-pages 8 belvedere mangabeiras cidade-jardim

REM Example 8: Budget-friendly areas
REM python batch_scrape.py --config config_budget.yaml --output-dir results\budget_areas --sequential horto floresta sao-lucas

REM ============================================
REM DAILY SCHEDULED RUN (for Task Scheduler)
REM ============================================

REM Example 9: Save this as run_daily_scrape.bat and schedule in Task Scheduler
@echo off
cd /d C:\_Lucx\Projects\olx_scraper\imovel
set OUTPUT_DIR=results\daily\%DATE:~-4%%DATE:~-7,2%%DATE:~-10,2%
python batch_scrape.py --headless true --sequential --output-dir %OUTPUT_DIR% --max-pages 10 santa-teresa floresta centro
echo Scraping complete! Results saved to %OUTPUT_DIR%
pause

REM ============================================
REM ZONE-BASED EXAMPLES
REM ============================================

REM Example 10: Zona Leste (East Zone)
REM python batch_scrape.py --sequential --output-dir results\zona_leste santa-teresa floresta horto sagrada-familia sao-lucas carlos-prates

REM Example 11: Zona Sul (South Zone)
REM python batch_scrape.py --sequential --output-dir results\zona_sul savassi funcionarios lourdes santo-agostinho mangabeiras belvedere

REM Example 12: Centro e região
REM python batch_scrape.py --sequential --output-dir results\centro_regiao centro barro-preto santa-efigenia floresta

REM ============================================
REM QUICK START - UNCOMMENT TO RUN
REM ============================================

REM Quick test run (uncomment to execute)
echo Starting quick test run...
python batch_scrape.py --max-pages 1 --max-ads 3 santa-teresa floresta

echo.
echo Done! Check the output directory for results.
pause
