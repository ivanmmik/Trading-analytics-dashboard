/**
 * Trading Analytics Dashboard
 * Frontend logic for charts, table and filters
 */

const API_BASE_URL = 'http://localhost:8000/api';

// Chart instances
let equityChart = null;
let pnlChart = null;
let drawdownChart = null;

// Current filters
let currentFilters = {};

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    initDashboard();
});

async function initDashboard() {
    // Set default date range (last 30 days)
    const endDate = new Date();
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - 30);
    
    document.getElementById('filter-end-date').value = endDate.toISOString().split('T')[0];
    document.getElementById('filter-start-date').value = startDate.toISOString().split('T')[0];
    
    // Load filter options
    await loadFilterOptions();
    
    // Load initial data
    await loadAllData();
    
    // Update last update time
    document.getElementById('last-update').textContent = `Last update: ${new Date().toLocaleString()}`;
}

async function loadFilterOptions() {
    try {
        const response = await fetch(`${API_BASE_URL}/filters/options`);
        const data = await response.json();
        
        // Populate symbols
        const symbolSelect = document.getElementById('filter-symbol');
        data.symbols.forEach(symbol => {
            const option = document.createElement('option');
            option.value = symbol;
            option.textContent = symbol;
            symbolSelect.appendChild(option);
        });
        
        // Populate reasons (strategies)
        const reasonSelect = document.getElementById('filter-reason');
        data.reasons.forEach(reason => {
            const option = document.createElement('option');
            option.value = reason;
            option.textContent = formatReason(reason);
            reasonSelect.appendChild(option);
        });
    } catch (error) {
        console.error('Failed to load filter options:', error);
    }
}

async function loadAllData() {
    showLoading();
    
    try {
        // Build query params
        const params = new URLSearchParams();
        Object.entries(currentFilters).forEach(([key, value]) => {
            if (value) params.append(key, value);
        });
        
        const queryString = params.toString();
        const prefix = queryString ? '?' : '';
        
        // Load all data in parallel
        const [tradesData, equityData, pnlData, drawdownData] = await Promise.all([
            fetch(`${API_BASE_URL}/trades${prefix}${queryString}`).then(r => r.json()),
            fetch(`${API_BASE_URL}/equity-curve${prefix}${queryString}`).then(r => r.json()),
            fetch(`${API_BASE_URL}/pnl-chart${prefix}${queryString}`).then(r => r.json()),
            fetch(`${API_BASE_URL}/drawdown-chart${prefix}${queryString}`).then(r => r.json())
        ]);
        
        // Update UI
        updateStats(tradesData.summary);
        updateTradesTable(tradesData.trades, tradesData.total);
        renderEquityChart(equityData);
        renderPnLChart(pnlData);
        renderDrawdownChart(drawdownData);
        
    } catch (error) {
        console.error('Failed to load data:', error);
        showError('Failed to load data. Please check if the API server is running.');
    }
}

function updateStats(summary) {
    document.getElementById('stat-total-trades').textContent = summary.total_trades.toLocaleString();
    
    const winRateEl = document.getElementById('stat-win-rate');
    winRateEl.textContent = summary.win_rate + '%';
    winRateEl.className = 'stat-value ' + (summary.win_rate >= 50 ? 'positive' : '');
    
    const totalPnlEl = document.getElementById('stat-total-pnl');
    totalPnlEl.textContent = (summary.total_pnl_usdt >= 0 ? '+' : '') + summary.total_pnl_usdt.toFixed(4);
    totalPnlEl.className = 'stat-value ' + (summary.total_pnl_usdt >= 0 ? 'positive' : 'negative');
    
    const avgPnlEl = document.getElementById('stat-avg-pnl');
    avgPnlEl.textContent = (summary.avg_pnl_pct >= 0 ? '+' : '') + summary.avg_pnl_pct.toFixed(4) + '%';
    avgPnlEl.className = 'stat-value ' + (summary.avg_pnl_pct >= 0 ? 'positive' : 'negative');
    
    const maxDdEl = document.getElementById('stat-max-dd');
    maxDdEl.textContent = summary.max_drawdown_pct.toFixed(2) + '%';
    maxDdEl.className = 'stat-value negative';
    
    document.getElementById('stat-sharpe').textContent = summary.sharpe_ratio ?? '-';
}

function updateTradesTable(trades, total) {
    document.getElementById('trades-count').textContent = `Showing ${trades.length} of ${total} trades`;
    
    const tbody = document.getElementById('trades-tbody');
    
    if (trades.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="8" class="empty-state">
                    <div class="empty-state-icon">📊</div>
                    <p>No trades found matching your filters</p>
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = trades.map(trade => `
        <tr>
            <td>${formatDate(trade.ts)}</td>
            <td><strong>${trade.symbol}</strong></td>
            <td><span class="badge badge-${trade.side}">${trade.side.toUpperCase()}</span></td>
            <td>${trade.entry_price.toFixed(6)}</td>
            <td>${trade.exit_price.toFixed(6)}</td>
            <td><span class="badge ${trade.pnl_pct >= 0 ? 'badge-profit' : 'badge-loss'}">${trade.pnl_pct >= 0 ? '+' : ''}${trade.pnl_pct.toFixed(2)}%</span></td>
            <td><span class="${trade.pnl_usdt >= 0 ? 'positive' : 'negative'}">${trade.pnl_usdt >= 0 ? '+' : ''}${trade.pnl_usdt.toFixed(4)}</span></td>
            <td>${formatReason(trade.reason)}</td>
        </tr>
    `).join('');
}

function renderEquityChart(data) {
    const ctx = document.getElementById('equity-chart').getContext('2d');
    
    if (equityChart) {
        equityChart.destroy();
    }
    
    const labels = data.map(d => new Date(d.ts));
    const values = data.map(d => d.equity);
    
    equityChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Equity',
                data: values,
                borderColor: '#00d4aa',
                backgroundColor: 'rgba(0, 212, 170, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                pointHoverRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                intersect: false,
                mode: 'index'
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#1a1a25',
                    titleColor: '#fff',
                    bodyColor: '#a0a0b0',
                    borderColor: '#2a2a3a',
                    borderWidth: 1,
                    callbacks: {
                        label: (context) => `Equity: ${context.parsed.y.toFixed(4)} USDT`
                    }
                }
            },
            scales: {
                x: {
                    type: 'time',
                    time: { unit: 'day' },
                    grid: { color: '#2a2a3a', drawBorder: false },
                    ticks: { color: '#6b6b7b' }
                },
                y: {
                    grid: { color: '#2a2a3a', drawBorder: false },
                    ticks: { color: '#6b6b7b' }
                }
            }
        }
    });
}

function renderPnLChart(data) {
    const ctx = document.getElementById('pnl-chart').getContext('2d');
    
    if (pnlChart) {
        pnlChart.destroy();
    }
    
    const labels = data.map(d => new Date(d.ts));
    const cumulativeData = data.map(d => d.pnl_cumulative);
    const dailyData = data.map(d => d.pnl_daily);
    
    pnlChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Cumulative PnL',
                    data: cumulativeData,
                    borderColor: '#00d4aa',
                    backgroundColor: 'rgba(0, 212, 170, 0.1)',
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0,
                    pointHoverRadius: 4
                },
                {
                    label: 'Daily PnL',
                    data: dailyData,
                    type: 'bar',
                    backgroundColor: dailyData.map(v => v >= 0 ? 'rgba(0, 212, 170, 0.5)' : 'rgba(255, 71, 87, 0.5)'),
                    barThickness: 2
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                intersect: false,
                mode: 'index'
            },
            plugins: {
                legend: {
                    labels: { color: '#a0a0b0' }
                },
                tooltip: {
                    backgroundColor: '#1a1a25',
                    titleColor: '#fff',
                    bodyColor: '#a0a0b0',
                    borderColor: '#2a2a3a',
                    borderWidth: 1
                }
            },
            scales: {
                x: {
                    type: 'time',
                    time: { unit: 'day' },
                    grid: { color: '#2a2a3a', drawBorder: false },
                    ticks: { color: '#6b6b7b' }
                },
                y: {
                    grid: { color: '#2a2a3a', drawBorder: false },
                    ticks: { color: '#6b6b7b' }
                }
            }
        }
    });
}

function renderDrawdownChart(data) {
    const ctx = document.getElementById('drawdown-chart').getContext('2d');
    
    if (drawdownChart) {
        drawdownChart.destroy();
    }
    
    const labels = data.map(d => new Date(d.ts));
    const values = data.map(d => d.drawdown_pct);
    
    drawdownChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Drawdown %',
                data: values,
                borderColor: '#ff4757',
                backgroundColor: 'rgba(255, 71, 87, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                pointHoverRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                intersect: false,
                mode: 'index'
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#1a1a25',
                    titleColor: '#fff',
                    bodyColor: '#a0a0b0',
                    borderColor: '#2a2a3a',
                    borderWidth: 1,
                    callbacks: {
                        label: (context) => `Drawdown: ${context.parsed.y.toFixed(2)}%`
                    }
                }
            },
            scales: {
                x: {
                    type: 'time',
                    time: { unit: 'day' },
                    grid: { color: '#2a2a3a', drawBorder: false },
                    ticks: { color: '#6b6b7b' }
                },
                y: {
                    grid: { color: '#2a2a3a', drawBorder: false },
                    ticks: { color: '#6b6b7b' },
                    reverse: true
                }
            }
        }
    });
}

// Filter functions
function applyFilters() {
    currentFilters = {
        start_date: document.getElementById('filter-start-date').value || null,
        end_date: document.getElementById('filter-end-date').value || null,
        symbol: document.getElementById('filter-symbol').value || null,
        side: document.getElementById('filter-side').value || null,
        reason: document.getElementById('filter-reason').value || null
    };
    
    loadAllData();
}

function resetFilters() {
    document.getElementById('filter-start-date').value = '';
    document.getElementById('filter-end-date').value = '';
    document.getElementById('filter-symbol').value = '';
    document.getElementById('filter-side').value = '';
    document.getElementById('filter-reason').value = '';
    
    currentFilters = {};
    loadAllData();
}

// Helper functions
function formatDate(isoString) {
    const date = new Date(isoString);
    return date.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function formatReason(reason) {
    if (!reason) return '-';
    return reason
        .replace(/_/g, ' ')
        .replace(/\b\w/g, l => l.toUpperCase());
}

function showLoading() {
    const tbody = document.getElementById('trades-tbody');
    tbody.innerHTML = `
        <tr>
            <td colspan="8" class="loading">
                <div class="spinner"></div>
            </td>
        </tr>
    `;
}

function showError(message) {
    const tbody = document.getElementById('trades-tbody');
    tbody.innerHTML = `
        <tr>
            <td colspan="8" class="empty-state">
                <div class="empty-state-icon">⚠️</div>
                <p>${message}</p>
            </td>
        </tr>
    `;
}

// Auto-refresh every 60 seconds
setInterval(() => {
    loadAllData();
    document.getElementById('last-update').textContent = `Last update: ${new Date().toLocaleString()}`;
}, 60000);
