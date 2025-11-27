# OLX Imóveis Viewer

Modern web viewer for OLX real estate scraping results with dark mode support.

## Features

- **🌙 Dark Mode** (default) with light mode toggle
- **📱 Responsive Design** - Works on all screen sizes
- **🖼️ Image Gallery** - Navigate through property photos with:
  - Previous/Next buttons (appear on hover)
  - Auto-cycle on hover (every 2 seconds)
  - Image counter and progress dots
- **📊 Compact Information Display**:
  - Total monthly cost
  - Rent, IPTU, and Condomínio breakdown
  - Bedrooms, bathrooms, garages, and area (m²)
  - Property features (separated from condo features)
  - Location and advertiser info
- **🔍 Real-Time Filtering** - Collapsible filter panel with:
  - Price range (total monthly cost)
  - Bedrooms, bathrooms, garages (min/max)
  - Area in m² (min/max)
  - Neighborhood (multi-select)
  - Property features (checkboxes)
  - Condo features (checkboxes)
  - **Auto-apply** - Results update as you type/click
  - Live results counter
- **🚀 Auto-Load** - Automatically loads the most recent file on startup
- **🌐 Auto-Open Browser** - Browser opens automatically when starting the viewer
- **💾 File Selection** - Load any JSON file from the output folder

## Quick Start

### Option 1: Using a Local Server (Recommended for Auto-Load)

For the auto-load feature to work, you need to run a local web server:

```bash
# Navigate to the project root
cd C:\_Lucx\Projects\olx_scraper\imovel

# Start a simple HTTP server (Python 3)
python -m http.server 8000

# Then open in browser:
# http://localhost:8000/viewer/
```

### Option 2: Direct File Open

Simply open `viewer/index.html` in your browser. You'll need to manually load files using the file picker.

## Usage

### Auto-Loading Latest Results

1. **Generate file list** (run this after each scraping):
   ```bash
   python output/generate_file_list.py
   ```

2. **Start local server**:
   ```bash
   python -m http.server 8000
   ```

3. **Open viewer**: Navigate to `http://localhost:8000/viewer/`

The viewer will automatically load the most recent JSON file!

### Manual File Loading

1. Click "📁 Carregar arquivo JSON"
2. Navigate to the `output/` folder
3. Select any `.json` file
4. Browse the property ads

### Using Filters

1. **Expand/Collapse** - Click the filter header or arrow to show/hide filters
2. **Apply Filters** - Simply type or select values, filters apply instantly:
   - **Price**: Set min/max total monthly cost
   - **Rooms**: Filter by number of bedrooms, bathrooms, garages
   - **Area**: Set min/max property size in m²
   - **Location**: Select one or more neighborhoods (Ctrl+Click for multiple)
   - **Features**: Check property or condo features (all selected must match)
3. **Clear All** - Click "🗑️ Limpar Filtros" to reset everything
4. **Results Counter** - See "Mostrando X de Y anúncios" at the bottom

### Image Navigation

- **Hover** over any card to start auto-cycling through images
- **Click** the `‹` or `›` buttons to navigate manually
- Images cycle automatically every 2 seconds while hovering

## Project Structure

```
viewer/
├── index.html          # Main HTML page
├── styles.css          # Styling (dark/light themes)
├── app.js              # Interactive functionality
└── README.md           # This file

output/
├── generate_file_list.py   # Helper script for auto-load
├── files.json              # Auto-generated file list
└── *.json                  # Scraped data files
```

## Dark Mode

The viewer defaults to dark mode with a softer color scheme:
- Background: `#1e1e2e` (dark blue-grey)
- Cards: `#2a2a3e` (slightly lighter)
- Accents: Blue (`#3b82f6`)

Toggle to light mode using the 🌙/☀️ button in the header. Your preference is saved in browser storage.

## Tips

### About File Dialog Location

**Note**: Due to browser security restrictions, we cannot automatically open the file dialog in the `output/` folder. However:
- The auto-load feature (when using a local server) eliminates this need
- Windows File Explorer remembers your last location, so after opening from `output/` once, it should default there

### Updating After New Scrapes

After running the scraper:
1. Run `python output/generate_file_list.py`
2. Refresh the viewer page (F5)
3. The latest results will load automatically

### Performance

- Images use lazy loading for better performance
- Cards animate smoothly with CSS transitions
- Responsive grid adjusts to screen size

## Browser Compatibility

Tested and working on:
- Chrome/Edge (latest)
- Firefox (latest)
- Safari (latest)

## Customization

### Changing Auto-Cycle Speed

Edit `app.js` line 312:
```javascript
autoPlayInterval = setInterval(() => {
    cycleImage(gallery, 1);
}, 2000);  // Change 2000 to desired milliseconds
```

### Modifying Colors

Edit `styles.css` `:root` variables:
```css
:root {
    --bg-primary: #1e1e2e;    /* Main background */
    --accent: #3b82f6;         /* Buttons and links */
    --success: #10b981;        /* Price display */
}
```

## Troubleshooting

**Auto-load not working?**
- Make sure you're using a local server (not file://)
- Verify `files.json` exists in the output folder
- Check browser console (F12) for errors

**Images not loading?**
- Check your internet connection (images are hosted on OLX servers)
- Some images may be removed or unavailable

**File picker not opening in output folder?**
- This is a browser security limitation
- Use the auto-load feature instead
- Or manually navigate to the output folder the first time

## License

Part of the OLX scraper project.
