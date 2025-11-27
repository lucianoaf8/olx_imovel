# OLX Brazil Property Scraper - First Run Setup Script
# =====================================================
# This script verifies dependencies, installs them if needed, and runs the scraper.

param(
    [string]$Area = "",
    [switch]$HeadlessOff,
    [int]$MaxPages = 0
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "  OLX Brazil Property Scraper - First Run" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host ""

# -----------------------------------------------------
# Step 1: Check Python installation
# -----------------------------------------------------
Write-Host "[1/5] Checking Python installation..." -ForegroundColor Yellow

$pythonCmd = $null
$pythonVersion = $null

# Try different Python commands
foreach ($cmd in @("python", "python3", "py")) {
    try {
        $versionOutput = & $cmd --version 2>&1
        if ($versionOutput -match "Python (\d+)\.(\d+)") {
            $major = [int]$Matches[1]
            $minor = [int]$Matches[2]
            if ($major -ge 3 -and $minor -ge 10) {
                $pythonCmd = $cmd
                $pythonVersion = $versionOutput
                break
            }
        }
    } catch {
        continue
    }
}

if (-not $pythonCmd) {
    Write-Host "  ERROR: Python 3.10+ is required but not found." -ForegroundColor Red
    Write-Host "  Please install Python from https://www.python.org/downloads/" -ForegroundColor Red
    exit 1
}

Write-Host "  Found: $pythonVersion" -ForegroundColor Green
Write-Host "  Using command: $pythonCmd" -ForegroundColor Gray

# -----------------------------------------------------
# Step 2: Check/Create virtual environment
# -----------------------------------------------------
Write-Host ""
Write-Host "[2/5] Checking virtual environment..." -ForegroundColor Yellow

$venvPath = Join-Path $ScriptDir ".venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"
$venvPip = Join-Path $venvPath "Scripts\pip.exe"

if (-not (Test-Path $venvPath)) {
    Write-Host "  Creating virtual environment..." -ForegroundColor Gray
    & $pythonCmd -m venv $venvPath
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ERROR: Failed to create virtual environment" -ForegroundColor Red
        exit 1
    }
    Write-Host "  Virtual environment created at: $venvPath" -ForegroundColor Green
} else {
    Write-Host "  Virtual environment exists: $venvPath" -ForegroundColor Green
}

# Verify venv Python exists
if (-not (Test-Path $venvPython)) {
    Write-Host "  ERROR: Virtual environment Python not found at $venvPython" -ForegroundColor Red
    exit 1
}

# -----------------------------------------------------
# Step 3: Install Python dependencies
# -----------------------------------------------------
Write-Host ""
Write-Host "[3/5] Installing Python dependencies..." -ForegroundColor Yellow

$requirementsPath = Join-Path $ScriptDir "requirements.txt"
if (-not (Test-Path $requirementsPath)) {
    Write-Host "  ERROR: requirements.txt not found" -ForegroundColor Red
    exit 1
}

Write-Host "  Upgrading pip..." -ForegroundColor Gray
& $venvPython -m pip install --upgrade pip --quiet 2>&1 | Out-Null

Write-Host "  Installing packages from requirements.txt..." -ForegroundColor Gray
& $venvPip install -r $requirementsPath --quiet
if ($LASTEXITCODE -ne 0) {
    Write-Host "  ERROR: Failed to install dependencies" -ForegroundColor Red
    exit 1
}
Write-Host "  Dependencies installed successfully" -ForegroundColor Green

# -----------------------------------------------------
# Step 4: Install Playwright browsers
# -----------------------------------------------------
Write-Host ""
Write-Host "[4/5] Installing Playwright browsers..." -ForegroundColor Yellow

# Check if Playwright browsers are already installed
$playwrightPath = Join-Path $env:USERPROFILE "AppData\Local\ms-playwright"
$chromiumInstalled = $false

if (Test-Path $playwrightPath) {
    $chromiumDirs = Get-ChildItem -Path $playwrightPath -Directory -Filter "chromium-*" -ErrorAction SilentlyContinue
    if ($chromiumDirs) {
        $chromiumInstalled = $true
        Write-Host "  Playwright Chromium already installed" -ForegroundColor Green
    }
}

if (-not $chromiumInstalled) {
    Write-Host "  Installing Chromium browser (this may take a few minutes)..." -ForegroundColor Gray
    & $venvPython -m playwright install chromium
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ERROR: Failed to install Playwright browsers" -ForegroundColor Red
        exit 1
    }
    Write-Host "  Playwright Chromium installed successfully" -ForegroundColor Green
}

# -----------------------------------------------------
# Step 5: Run the scraper
# -----------------------------------------------------
Write-Host ""
Write-Host "[5/5] Running the scraper..." -ForegroundColor Yellow
Write-Host ""

# Build command arguments
$scraperArgs = @()

if ($Area -ne "") {
    $scraperArgs += "--area"
    $scraperArgs += $Area
    Write-Host "  Target Area: $Area" -ForegroundColor Cyan
}

if ($HeadlessOff) {
    $scraperArgs += "--headless"
    $scraperArgs += "false"
    Write-Host "  Browser: Visible (headless off)" -ForegroundColor Cyan
} else {
    Write-Host "  Browser: Headless mode" -ForegroundColor Cyan
}

if ($MaxPages -gt 0) {
    $scraperArgs += "--max-pages"
    $scraperArgs += $MaxPages
    Write-Host "  Max Pages: $MaxPages" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "---------------------------------------------" -ForegroundColor Gray

# Run the scraper
$mainPath = Join-Path $ScriptDir "main.py"
& $venvPython $mainPath @scraperArgs

$exitCode = $LASTEXITCODE

Write-Host ""
Write-Host "---------------------------------------------" -ForegroundColor Gray

if ($exitCode -eq 0) {
    Write-Host ""
    Write-Host "Scraping completed successfully!" -ForegroundColor Green
    Write-Host "Check the 'output' folder for results." -ForegroundColor Gray
} else {
    Write-Host ""
    Write-Host "Scraping finished with exit code: $exitCode" -ForegroundColor Yellow
}

Write-Host ""
exit $exitCode
