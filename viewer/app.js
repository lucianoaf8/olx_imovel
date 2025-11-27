// Dark Mode Toggle
const darkModeToggle = document.getElementById('darkModeToggle');
const html = document.documentElement;
const icon = darkModeToggle.querySelector('.icon');

// Initialize dark mode (default)
let isDarkMode = localStorage.getItem('darkMode') !== 'false';
updateTheme();

darkModeToggle.addEventListener('click', () => {
    isDarkMode = !isDarkMode;
    localStorage.setItem('darkMode', isDarkMode);
    updateTheme();
});

function updateTheme() {
    if (isDarkMode) {
        html.removeAttribute('data-theme');
        icon.textContent = '🌙';
    } else {
        html.setAttribute('data-theme', 'light');
        icon.textContent = '☀️';
    }
}

// File Loading
const fileInput = document.getElementById('fileInput');
const fileInfo = document.getElementById('fileInfo');
const adsContainer = document.getElementById('adsContainer');
const metadataSection = document.getElementById('metadata');
const emptyState = document.getElementById('emptyState');

fileInput.addEventListener('change', handleFileSelect);

// Auto-load latest file on page load
window.addEventListener('DOMContentLoaded', async () => {
    try {
        // Try to load files.json which lists all available files
        const response = await fetch('../output/files.json');
        if (response.ok) {
            const filesList = await response.json();
            if (filesList.files && filesList.files.length > 0) {
                // Load the most recent file
                const latestFile = filesList.files[0];
                await loadFile(`../output/${latestFile}`);
                fileInfo.innerHTML = `
                    <strong>✅ Auto-carregado:</strong> ${latestFile}
                    <span style="color: var(--text-tertiary);">(arquivo mais recente)</span>
                `;
            }
        }
    } catch (error) {
        // If files.json doesn't exist or error occurs, show empty state
        console.log('No auto-load available. Please select a file manually.');
    }
});

async function loadFile(filePath) {
    try {
        const response = await fetch(filePath);
        if (!response.ok) throw new Error('File not found');
        const data = await response.json();
        displayData(data);
        return true;
    } catch (error) {
        console.error('Error loading file:', error);
        return false;
    }
}

function handleFileSelect(event) {
    const file = event.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (e) => {
        try {
            const data = JSON.parse(e.target.result);
            displayData(data);
            fileInfo.innerHTML = `
                <strong>✅ Arquivo carregado:</strong> ${file.name}
                <span style="color: var(--text-tertiary);">(${(file.size / 1024).toFixed(2)} KB)</span>
            `;
        } catch (error) {
            fileInfo.innerHTML = `<strong style="color: var(--danger);">❌ Erro ao carregar arquivo:</strong> ${error.message}`;
            console.error('Error parsing JSON:', error);
        }
    };
    reader.readAsText(file);
}

function displayData(data) {
    // Hide empty state
    emptyState.classList.add('hidden');

    // Display metadata
    displayMetadata(data.metadata, data.filters);

    // Display ads
    displayAds(data.ads);
}

function displayMetadata(metadata, filters) {
    metadataSection.classList.remove('hidden');

    const breadcrumb = metadata.breadcrumb ? metadata.breadcrumb.join(' → ') : 'N/A';
    const scrapedDate = new Date(metadata.scraped_at).toLocaleString('pt-BR');

    metadataSection.innerHTML = `
        <h2>📊 Informações da Busca</h2>
        <div class="metadata-grid">
            <div class="metadata-item">
                <span class="metadata-label">Localização</span>
                <span class="metadata-value">${breadcrumb}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Total de Resultados</span>
                <span class="metadata-value">${metadata.total_results}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Anúncios Extraídos</span>
                <span class="metadata-value">${metadata.ads_scraped}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Data da Extração</span>
                <span class="metadata-value">${scrapedDate}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Tipo de Imóvel</span>
                <span class="metadata-value">${filters.tipo_imovel ? filters.tipo_imovel.join(', ') : 'N/A'}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Preço Máximo</span>
                <span class="metadata-value">R$ ${filters.preco_max ? filters.preco_max.toLocaleString('pt-BR') : 'N/A'}</span>
            </div>
        </div>
    `;
}

function displayAds(ads) {
    adsContainer.innerHTML = '';

    if (!ads || ads.length === 0) {
        adsContainer.innerHTML = '<p style="text-align: center; color: var(--text-tertiary);">Nenhum anúncio encontrado.</p>';
        return;
    }

    ads.forEach((ad, index) => {
        const card = createAdCard(ad, index);
        adsContainer.appendChild(card);
    });
}

function createAdCard(ad, index) {
    const card = document.createElement('div');
    card.className = 'ad-card';

    // Format prices
    const rentPrice = ad.price_formatted || `R$ ${ad.price?.toLocaleString('pt-BR') || 'N/A'}`;
    const iptu = ad.iptu ? `R$ ${ad.iptu}` : 'N/A';
    const condominio = ad.condominio ? `R$ ${ad.condominio}` : 'Isento';
    const total = ad.total_monthly ? `R$ ${ad.total_monthly.toLocaleString('pt-BR')}` : 'N/A';

    // Location
    const location = [ad.neighborhood, ad.city, ad.state].filter(Boolean).join(', ');

    // Separate property and condo features
    const propertyFeatures = ad.property_features || [];
    const condoFeatures = ad.condo_features || [];

    card.innerHTML = `
        ${createImageGallery(ad.image_urls || [], index)}

        <div class="card-content">
            <h3 class="card-title">${ad.title || 'Sem título'}</h3>
            <div class="location">📍 ${location || 'Localização não informada'}</div>

            <div class="price-section">
                <div class="main-price">${total}/mês</div>
                <div class="price-breakdown">
                    <div class="price-item">
                        <span class="price-label">Aluguel</span>
                        <span class="price-value">${rentPrice}</span>
                    </div>
                    <div class="price-item">
                        <span class="price-label">IPTU</span>
                        <span class="price-value">${iptu}</span>
                    </div>
                    <div class="price-item">
                        <span class="price-label">Condomínio</span>
                        <span class="price-value">${condominio}</span>
                    </div>
                </div>
            </div>

            <div class="property-info">
                <div class="info-item">
                    <span class="info-icon">🛏️</span>
                    <span class="info-value">${ad.bedrooms || 0}</span>
                    <span class="info-label">quartos</span>
                </div>
                <div class="info-item">
                    <span class="info-icon">🚿</span>
                    <span class="info-value">${ad.bathrooms || 0}</span>
                    <span class="info-label">banheiros</span>
                </div>
                <div class="info-item">
                    <span class="info-icon">🚗</span>
                    <span class="info-value">${ad.garages || 0}</span>
                    <span class="info-label">vagas</span>
                </div>
                <div class="info-item">
                    <span class="info-icon">📏</span>
                    <span class="info-value">${ad.area_m2 || 'N/A'}</span>
                    <span class="info-label">m²</span>
                </div>
            </div>

            ${propertyFeatures.length > 0 ? `
                <div class="features-section">
                    <div style="font-size: 0.75rem; color: var(--text-tertiary); margin-bottom: 0.5rem; text-transform: uppercase; letter-spacing: 0.05em;">🏠 Características do Imóvel</div>
                    <div class="features">
                        ${propertyFeatures.map(f => `<span class="feature-tag">${f}</span>`).join('')}
                    </div>
                </div>
            ` : ''}

            ${condoFeatures.length > 0 ? `
                <div class="features-section">
                    <div style="font-size: 0.75rem; color: var(--text-tertiary); margin-bottom: 0.5rem; text-transform: uppercase; letter-spacing: 0.05em;">🏢 Características do Condomínio</div>
                    <div class="features">
                        ${condoFeatures.map(f => `<span class="feature-tag">${f}</span>`).join('')}
                    </div>
                </div>
            ` : ''}
        </div>

        <div class="card-footer">
            <div class="advertiser">
                <span class="advertiser-name">${ad.advertiser_name || 'Anunciante'}</span>
                <span>${ad.date_display || ''}</span>
            </div>
            <a href="${ad.url}" target="_blank" class="view-link">Ver anúncio →</a>
        </div>
    `;

    return card;
}

function createImageGallery(images, cardIndex) {
    if (!images || images.length === 0) {
        return `
            <div class="image-gallery">
                <img src="https://via.placeholder.com/400x300/2a2a3e/666666?text=Sem+imagem" alt="Sem imagem">
            </div>
        `;
    }

    const galleryId = `gallery-${cardIndex}`;
    const imagesJson = JSON.stringify(images).replace(/"/g, '&quot;');

    return `
        <div class="image-gallery"
             id="${galleryId}"
             data-current="0"
             data-total="${images.length}"
             data-all-images="${imagesJson}">
            <img src="${images[0]}" alt="Imagem do imóvel" loading="lazy">
            ${images.length > 1 ? `
                <button class="nav-button prev" data-gallery="${galleryId}" aria-label="Imagem anterior">‹</button>
                <button class="nav-button next" data-gallery="${galleryId}" aria-label="Próxima imagem">›</button>
                <div class="image-nav">${1}/${images.length}</div>
                <div class="image-dots">
                    ${images.map((_, i) => `<span class="dot ${i === 0 ? 'active' : ''}" data-index="${i}"></span>`).join('')}
                </div>
            ` : ''}
        </div>
    `;
}

// Image Gallery Navigation
adsContainer.addEventListener('click', (e) => {
    const button = e.target.closest('.nav-button');
    if (!button) return;

    e.stopPropagation();
    const galleryId = button.dataset.gallery;
    const gallery = document.getElementById(galleryId);
    if (!gallery) return;

    const isPrev = button.classList.contains('prev');
    cycleImage(gallery, isPrev ? -1 : 1);
});

// Auto-cycle on hover (optional - can be disabled if you prefer manual only)
let autoPlayInterval = null;

adsContainer.addEventListener('mouseenter', (e) => {
    const gallery = e.target.closest('.image-gallery');
    if (!gallery) return;

    const total = parseInt(gallery.dataset.total || 1);
    if (total <= 1) return;

    // Clear any existing interval
    if (autoPlayInterval) {
        clearInterval(autoPlayInterval);
    }

    // Start auto-cycling
    autoPlayInterval = setInterval(() => {
        cycleImage(gallery, 1);
    }, 2000);
}, true);

adsContainer.addEventListener('mouseleave', (e) => {
    const gallery = e.target.closest('.image-gallery');
    if (!gallery) return;

    // Stop auto-cycling
    if (autoPlayInterval) {
        clearInterval(autoPlayInterval);
        autoPlayInterval = null;
    }
}, true);

function cycleImage(gallery, direction) {
    const current = parseInt(gallery.dataset.current || 0);
    const total = parseInt(gallery.dataset.total || 1);

    if (total <= 1) return;

    const next = (current + direction + total) % total;
    gallery.dataset.current = next;

    // Get images from data attribute
    const imagesJson = gallery.getAttribute('data-all-images');
    const images = JSON.parse(imagesJson);

    // Update image
    const img = gallery.querySelector('img');
    if (images[next]) {
        img.src = images[next];
    }

    // Update counter
    const counter = gallery.querySelector('.image-nav');
    if (counter) {
        counter.textContent = `${next + 1}/${total}`;
    }

    // Update dots
    const dots = gallery.querySelectorAll('.dot');
    dots.forEach((dot, i) => {
        dot.classList.toggle('active', i === next);
    });
}

// ============================================
// FILTERING FUNCTIONALITY
// ============================================

let allAds = []; // Store all ads for filtering
let currentFilters = {};

const filterPanel = document.getElementById('filterPanel');
const filterContent = document.getElementById('filterContent');
const toggleFiltersBtn = document.getElementById('toggleFilters');
const clearFiltersBtn = document.getElementById('clearFilters');
const resultsCount = document.getElementById('resultsCount');

// Toggle filter panel collapse
toggleFiltersBtn.addEventListener('click', () => {
    filterContent.classList.toggle('collapsed');
    toggleFiltersBtn.classList.toggle('collapsed');
});

// Also allow clicking the entire header to toggle
document.querySelector('.filter-header').addEventListener('click', (e) => {
    if (e.target !== toggleFiltersBtn && !toggleFiltersBtn.contains(e.target)) {
        filterContent.classList.toggle('collapsed');
        toggleFiltersBtn.classList.toggle('collapsed');
    }
});

// Clear all filters
clearFiltersBtn.addEventListener('click', () => {
    // Reset all inputs
    document.querySelectorAll('.filter-input').forEach(input => input.value = '');
    document.querySelectorAll('.filter-select').forEach(select => {
        for (let option of select.options) {
            option.selected = false;
        }
    });
    document.querySelectorAll('.checkbox-item input[type="checkbox"]').forEach(cb => {
        cb.checked = false;
        cb.closest('.checkbox-item').classList.remove('checked');
    });

    // Reset filters and display all ads
    currentFilters = {};
    applyFilters();
});

// Initialize filters from data
function initializeFilters(ads) {
    allAds = ads;

    // Show filter panel
    filterPanel.classList.remove('hidden');

    // Extract unique values for dropdowns
    const neighborhoods = [...new Set(ads.map(ad => ad.neighborhood).filter(Boolean))].sort();
    const propertyFeatures = [...new Set(ads.flatMap(ad => ad.property_features || []))].sort();
    const condoFeatures = [...new Set(ads.flatMap(ad => ad.condo_features || []))].sort();

    // Populate neighborhood filter
    const neighborhoodSelect = document.getElementById('neighborhoodFilter');
    neighborhoodSelect.innerHTML = neighborhoods.map(n =>
        `<option value="${n}">${n}</option>`
    ).join('');

    // Populate property features checkboxes
    const propertyFeaturesContainer = document.getElementById('propertyFeaturesFilter');
    propertyFeaturesContainer.innerHTML = propertyFeatures.map(feature => `
        <label class="checkbox-item">
            <input type="checkbox" value="${feature}" data-filter="propertyFeatures">
            <span class="checkbox-label">${feature}</span>
        </label>
    `).join('');

    // Populate condo features checkboxes
    const condoFeaturesContainer = document.getElementById('condoFeaturesFilter');
    condoFeaturesContainer.innerHTML = condoFeatures.map(feature => `
        <label class="checkbox-item">
            <input type="checkbox" value="${feature}" data-filter="condoFeatures">
            <span class="checkbox-label">${feature}</span>
        </label>
    `).join('');

    // Add event listeners to all filter inputs
    setupFilterListeners();

    // Initial display
    applyFilters();
}

// Setup event listeners for all filter inputs
function setupFilterListeners() {
    // Range inputs (number fields)
    const rangeInputs = ['priceMin', 'priceMax', 'bedroomsMin', 'bedroomsMax',
                        'bathroomsMin', 'bathroomsMax', 'garagesMin', 'garagesMax',
                        'areaMin', 'areaMax'];

    rangeInputs.forEach(id => {
        const input = document.getElementById(id);
        input.addEventListener('input', applyFilters);
    });

    // Multi-select
    document.getElementById('neighborhoodFilter').addEventListener('change', applyFilters);

    // Checkboxes
    document.querySelectorAll('.checkbox-item input[type="checkbox"]').forEach(cb => {
        cb.addEventListener('change', function() {
            this.closest('.checkbox-item').classList.toggle('checked', this.checked);
            applyFilters();
        });
    });
}

// Apply all active filters
function applyFilters() {
    const filters = {
        priceMin: parseFloat(document.getElementById('priceMin').value) || 0,
        priceMax: parseFloat(document.getElementById('priceMax').value) || Infinity,
        bedroomsMin: parseInt(document.getElementById('bedroomsMin').value) || 0,
        bedroomsMax: parseInt(document.getElementById('bedroomsMax').value) || Infinity,
        bathroomsMin: parseInt(document.getElementById('bathroomsMin').value) || 0,
        bathroomsMax: parseInt(document.getElementById('bathroomsMax').value) || Infinity,
        garagesMin: parseInt(document.getElementById('garagesMin').value) || 0,
        garagesMax: parseInt(document.getElementById('garagesMax').value) || Infinity,
        areaMin: parseFloat(document.getElementById('areaMin').value) || 0,
        areaMax: parseFloat(document.getElementById('areaMax').value) || Infinity,
        neighborhoods: Array.from(document.getElementById('neighborhoodFilter').selectedOptions).map(o => o.value),
        propertyFeatures: Array.from(document.querySelectorAll('[data-filter="propertyFeatures"]:checked')).map(cb => cb.value),
        condoFeatures: Array.from(document.querySelectorAll('[data-filter="condoFeatures"]:checked')).map(cb => cb.value)
    };

    // Filter ads
    const filteredAds = allAds.filter(ad => {
        // Price filter
        if (ad.total_monthly < filters.priceMin || ad.total_monthly > filters.priceMax) {
            return false;
        }

        // Bedrooms filter
        const bedrooms = ad.bedrooms || 0;
        if (bedrooms < filters.bedroomsMin || bedrooms > filters.bedroomsMax) {
            return false;
        }

        // Bathrooms filter
        const bathrooms = ad.bathrooms || 0;
        if (bathrooms < filters.bathroomsMin || bathrooms > filters.bathroomsMax) {
            return false;
        }

        // Garages filter
        const garages = ad.garages || 0;
        if (garages < filters.garagesMin || garages > filters.garagesMax) {
            return false;
        }

        // Area filter
        const area = ad.area_m2 || 0;
        if (area < filters.areaMin || area > filters.areaMax) {
            return false;
        }

        // Neighborhood filter
        if (filters.neighborhoods.length > 0 && !filters.neighborhoods.includes(ad.neighborhood)) {
            return false;
        }

        // Property features filter
        if (filters.propertyFeatures.length > 0) {
            const adFeatures = ad.property_features || [];
            if (!filters.propertyFeatures.every(f => adFeatures.includes(f))) {
                return false;
            }
        }

        // Condo features filter
        if (filters.condoFeatures.length > 0) {
            const adFeatures = ad.condo_features || [];
            if (!filters.condoFeatures.every(f => adFeatures.includes(f))) {
                return false;
            }
        }

        return true;
    });

    // Update display
    displayFilteredAds(filteredAds);
    updateResultsCount(filteredAds.length, allAds.length);
}

// Display filtered ads
function displayFilteredAds(ads) {
    adsContainer.innerHTML = '';

    if (ads.length === 0) {
        adsContainer.innerHTML = `
            <div style="grid-column: 1/-1; text-align: center; padding: 3rem; color: var(--text-tertiary);">
                <div style="font-size: 3rem; margin-bottom: 1rem;">🔍</div>
                <p style="font-size: 1.125rem;">Nenhum anúncio encontrado com os filtros selecionados</p>
                <p style="font-size: 0.875rem; margin-top: 0.5rem;">Tente ajustar os filtros</p>
            </div>
        `;
        return;
    }

    ads.forEach((ad, index) => {
        const card = createAdCard(ad, index);
        adsContainer.appendChild(card);
    });
}

// Update results count
function updateResultsCount(filtered, total) {
    resultsCount.textContent = `Mostrando ${filtered} de ${total} anúncios`;
}

// Override the original displayAds to use filtering
const originalDisplayAdsFunc = displayAds;
displayAds = function(ads) {
    // Initialize filters with the ads data
    initializeFilters(ads);
};
