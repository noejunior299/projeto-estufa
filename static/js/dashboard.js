/**
 * dashboard.js - JavaScript do Dashboard Zalata
 *
 * Gerencia:
 * - Atualização automática dos dados via AJAX
 * - Gráficos Chart.js (temperatura, humidade, luminosidade)
 * - Navegação entre seções do dashboard
 * - Status do sensor e alertas
 * - Previsões
 */

// ══════════════════════════════════════════════
// CONFIGURAÇÃO
// ══════════════════════════════════════════════

const CONFIG = {
    refreshInterval: 10000,   // 10 segundos
    chartHours: 6,            // Horas padrão para gráficos
    maxChartPoints: 200,      // Máximo de pontos no gráfico
};

// ══════════════════════════════════════════════
// ESTADO GLOBAL
// ══════════════════════════════════════════════

let charts = {};
let refreshTimer = null;

// ══════════════════════════════════════════════
// INICIALIZAÇÃO
// ══════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
    initSidebar();
    initCharts();
    initTimeRangeButtons();
    refreshAll();
    startAutoRefresh();
});

// ══════════════════════════════════════════════
// SIDEBAR NAVIGATION
// ══════════════════════════════════════════════

function initSidebar() {
    // Menu links
    document.querySelectorAll('.sidebar-link').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const section = link.dataset.section;

            // Atualizar menu ativo
            document.querySelectorAll('.sidebar-link').forEach(l => l.classList.remove('active'));
            link.classList.add('active');

            // Mostrar seção correspondente
            document.querySelectorAll('.dashboard-section').forEach(s => s.classList.remove('active'));
            const target = document.getElementById(`section-${section}`);
            if (target) target.classList.add('active');

            // Fechar sidebar em mobile
            closeSidebar();
        });
    });

    // Toggle sidebar (mobile)
    const toggle = document.getElementById('sidebarToggle');
    if (toggle) {
        toggle.addEventListener('click', () => {
            const sidebar = document.getElementById('sidebar');
            sidebar.classList.toggle('show');

            // Overlay
            let overlay = document.querySelector('.sidebar-overlay');
            if (!overlay) {
                overlay = document.createElement('div');
                overlay.className = 'sidebar-overlay';
                overlay.addEventListener('click', closeSidebar);
                document.body.appendChild(overlay);
            }
            overlay.classList.toggle('show');
        });
    }
}

function closeSidebar() {
    document.getElementById('sidebar').classList.remove('show');
    const overlay = document.querySelector('.sidebar-overlay');
    if (overlay) overlay.classList.remove('show');
}

// ══════════════════════════════════════════════
// CHART.JS INITIALIZATION
// ══════════════════════════════════════════════

function initCharts() {
    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
            legend: { display: false },
            tooltip: {
                backgroundColor: 'rgba(0,0,0,0.8)',
                titleFont: { family: 'Inter' },
                bodyFont: { family: 'Inter' },
                cornerRadius: 8,
                padding: 12,
            },
        },
        scales: {
            x: {
                grid: { display: false },
                ticks: { font: { family: 'Inter', size: 11 }, maxTicksLimit: 12, maxRotation: 0 },
            },
            y: {
                grid: { color: 'rgba(0,0,0,0.05)' },
                ticks: { font: { family: 'Inter', size: 11 } },
            },
        },
        elements: {
            point: { radius: 2, hoverRadius: 5 },
            line: { tension: 0.4, borderWidth: 2 },
        },
    };

    // Overview Charts (small)
    charts.overviewTemp = new Chart(document.getElementById('overviewTempChart'), {
        type: 'line',
        data: { labels: [], datasets: [{ label: 'Temperatura (°C)', data: [], borderColor: '#dc3545', backgroundColor: 'rgba(220,53,69,0.1)', fill: true }] },
        options: { ...commonOptions, plugins: { ...commonOptions.plugins, legend: { display: false } } },
    });

    charts.overviewHum = new Chart(document.getElementById('overviewHumChart'), {
        type: 'line',
        data: { labels: [], datasets: [{ label: 'Humidade (%)', data: [], borderColor: '#0dcaf0', backgroundColor: 'rgba(13,202,240,0.1)', fill: true }] },
        options: { ...commonOptions, plugins: { ...commonOptions.plugins, legend: { display: false } } },
    });

    charts.overviewLum = new Chart(document.getElementById('overviewLumChart'), {
        type: 'line',
        data: { labels: [], datasets: [{ label: 'Luminosidade', data: [], borderColor: '#ffc107', backgroundColor: 'rgba(255,193,7,0.1)', fill: true }] },
        options: { ...commonOptions, plugins: { ...commonOptions.plugins, legend: { display: false } } },
    });

    // Full Charts (charts section)
    charts.temp = new Chart(document.getElementById('tempChart'), {
        type: 'line',
        data: { labels: [], datasets: [{ label: 'Temperatura (°C)', data: [], borderColor: '#dc3545', backgroundColor: 'rgba(220,53,69,0.08)', fill: true }] },
        options: commonOptions,
    });

    charts.hum = new Chart(document.getElementById('humChart'), {
        type: 'line',
        data: { labels: [], datasets: [{ label: 'Humidade (%)', data: [], borderColor: '#0dcaf0', backgroundColor: 'rgba(13,202,240,0.08)', fill: true }] },
        options: commonOptions,
    });

    charts.lum = new Chart(document.getElementById('lumChart'), {
        type: 'line',
        data: { labels: [], datasets: [{ label: 'Luminosidade', data: [], borderColor: '#ffc107', backgroundColor: 'rgba(255,193,7,0.08)', fill: true }] },
        options: commonOptions,
    });
}

function initTimeRangeButtons() {
    document.querySelectorAll('[data-hours]').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('[data-hours]').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            CONFIG.chartHours = parseInt(btn.dataset.hours);
            fetchHistory();
        });
    });
}

// ══════════════════════════════════════════════
// DATA FETCHING (AJAX)
// ══════════════════════════════════════════════

function refreshAll() {
    fetchLatest();
    fetchHistory();
    fetchDaily();
    fetchPredictions();
    fetchAlerts();
}

function startAutoRefresh() {
    if (refreshTimer) clearInterval(refreshTimer);
    refreshTimer = setInterval(() => {
        fetchLatest();
        fetchDaily();
    }, CONFIG.refreshInterval);

    // Atualizar gráficos e previsões a cada 30s
    setInterval(() => {
        fetchHistory();
        fetchPredictions();
        fetchAlerts();
    }, 30000);
}

// ─── Fetch Latest ───
async function fetchLatest() {
    try {
        const res = await fetch('/api/sensor/latest');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const json = await res.json();

        if (json.status === 'ok' && json.data) {
            updateCurrentValues(json.data);
            updateSensorStatus(json.sensor_status);
        } else {
            updateSensorStatus(json.sensor_status);
        }

        updateLastTime();
    } catch (err) {
        console.error('Erro ao buscar dados:', err);
        setSensorBadge('ERRO', 'danger');
    }
}

// ─── Fetch History ───
async function fetchHistory() {
    try {
        const res = await fetch(`/api/sensor/history?hours=${CONFIG.chartHours}`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const json = await res.json();

        if (json.status === 'ok' && json.data.length > 0) {
            updateCharts(json.data);
            updateRecentTable(json.data.slice(-10).reverse());
        }
    } catch (err) {
        console.error('Erro ao buscar histórico:', err);
    }
}

// ─── Fetch Daily Average ───
async function fetchDaily() {
    try {
        const res = await fetch('/api/sensor/daily');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const json = await res.json();

        if (json.status === 'ok') {
            document.getElementById('avgTemp').textContent = json.data.avg_temperature + '°C';
            document.getElementById('avgHum').textContent = json.data.avg_humidity + '%';
            document.getElementById('avgLum').textContent = json.data.avg_luminosity;
            // totalReadings removed — sensor card now shows HW status
        }
    } catch (err) {
        console.error('Erro ao buscar média:', err);
    }
}

// ─── Fetch Predictions ───
async function fetchPredictions() {
    try {
        const res = await fetch('/api/prediction');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const json = await res.json();

        updatePredictions(json);
    } catch (err) {
        console.error('Erro ao buscar previsões:', err);
    }
}

// ─── Fetch Alerts ───
async function fetchAlerts() {
    try {
        const res = await fetch('/api/alerts?limit=20');
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const json = await res.json();

        if (json.status === 'ok') {
            updateAlertsList(json.data);
        }
    } catch (err) {
        console.error('Erro ao buscar alertas:', err);
    }
}

// ══════════════════════════════════════════════
// UI UPDATE FUNCTIONS
// ══════════════════════════════════════════════

function updateCurrentValues(data) {
    // Temperature
    const temp = parseFloat(data.temperature);
    document.getElementById('currentTemp').textContent = temp.toFixed(1) + '°C';
    document.getElementById('tempProgress').style.width = Math.min(100, (temp / 45) * 100) + '%';

    // Humidity
    const hum = parseFloat(data.humidity);
    document.getElementById('currentHum').textContent = hum.toFixed(1) + '%';
    document.getElementById('humProgress').style.width = hum + '%';

    // Luminosity
    const lum = parseFloat(data.luminosity);
    document.getElementById('currentLum').textContent = Math.round(lum);
    document.getElementById('lumProgress').style.width = Math.min(100, (lum / 1023) * 100) + '%';
}

function updateSensorStatus(status) {
    if (!status) return;

    const badge = document.getElementById('sensorBadge');
    const statusBadge = document.getElementById('sensorStatusBadge');
    const hwLabel = document.getElementById('sensorHwLabel');
    const detail = document.getElementById('sensorDetail');
    const progress = document.getElementById('sensorProgress');
    const banner = document.getElementById('simulationBanner');

    const isSimulation = status.is_simulation === true;
    const sensorConnected = status.sensor_connected === true;

    // Show/hide simulation banner
    if (banner) {
        if (isSimulation) {
            banner.classList.remove('d-none');
        } else {
            banner.classList.add('d-none');
        }
    }

    // Referência ao ícone do sensor para mudar cor dinamicamente
    const sensorIconWrapper = document.querySelector('#section-overview .col-xl-3:nth-child(4) .stat-icon-wrapper');
    const sensorIcon = sensorIconWrapper ? sensorIconWrapper.querySelector('i') : null;

    if (status.status === 'SIMULACAO') {
        setSensorBadge('SIMULACAO', 'warning');
        if (statusBadge) {
            statusBadge.className = 'badge bg-warning text-dark';
            statusBadge.textContent = 'SIMULACAO';
        }
        if (hwLabel) hwLabel.textContent = 'DHT11 - Nao conectado';
        if (detail) detail.innerHTML = `<i class="bi bi-exclamation-triangle text-warning"></i> Dados simulados - Leituras: ${status.total_readings ?? 0}`;
        if (progress) { progress.style.width = '30%'; progress.className = 'progress-bar bg-warning'; }
        if (sensorIconWrapper) sensorIconWrapper.className = 'stat-icon-wrapper bg-warning';
        if (sensorIcon) sensorIcon.className = 'bi bi-exclamation-triangle text-white fs-4';

    } else if (status.status === 'ONLINE') {
        setSensorBadge('ONLINE', 'success');
        if (statusBadge) {
            statusBadge.className = 'badge bg-success text-white';
            statusBadge.textContent = 'ONLINE';
        }
        if (hwLabel) hwLabel.textContent = 'DHT11 - Conectado';
        if (detail) detail.innerHTML = `<i class="bi bi-check-circle text-success"></i> Sensor real ativo (GPIO4) - Leituras: ${status.total_readings ?? 0}`;
        if (progress) { progress.style.width = '100%'; progress.className = 'progress-bar bg-success'; }
        if (sensorIconWrapper) sensorIconWrapper.className = 'stat-icon-wrapper bg-success';
        if (sensorIcon) sensorIcon.className = 'bi bi-broadcast text-white fs-4';

    } else if (status.status === 'DESCONECTADO') {
        setSensorBadge('DESCONECTADO', 'danger');
        if (statusBadge) {
            statusBadge.className = 'badge bg-danger text-white';
            statusBadge.textContent = 'DESCONECTADO';
        }
        if (hwLabel) hwLabel.textContent = 'DHT11 - Desconectado';
        if (detail) detail.innerHTML = '<i class="bi bi-x-circle text-danger"></i> Verifique a ligacao no GPIO4';
        if (progress) { progress.style.width = '0%'; progress.className = 'progress-bar bg-danger'; }
        if (sensorIconWrapper) sensorIconWrapper.className = 'stat-icon-wrapper bg-danger';
        if (sensorIcon) sensorIcon.className = 'bi bi-x-circle text-white fs-4';

    } else if (status.status === 'ERRO') {
        setSensorBadge('ERRO', 'danger');
        if (statusBadge) {
            statusBadge.className = 'badge bg-danger text-white';
            statusBadge.textContent = 'ERRO';
        }
        if (hwLabel) hwLabel.textContent = 'DHT11 - Erro';
        if (detail) detail.innerHTML = `<i class="bi bi-x-circle text-danger"></i> ${status.last_error || 'Erro desconhecido'}`;
        if (progress) { progress.style.width = '10%'; progress.className = 'progress-bar bg-danger'; }
        if (sensorIconWrapper) sensorIconWrapper.className = 'stat-icon-wrapper bg-danger';
        if (sensorIcon) sensorIcon.className = 'bi bi-x-circle text-white fs-4';

    } else {
        setSensorBadge('OFFLINE', 'secondary');
        if (statusBadge) {
            statusBadge.className = 'badge bg-secondary text-white';
            statusBadge.textContent = 'OFFLINE';
        }
        if (hwLabel) hwLabel.textContent = 'DHT11 - Offline';
        if (detail) detail.innerHTML = '<i class="bi bi-dash-circle text-secondary"></i> Servico parado';
        if (progress) { progress.style.width = '0%'; progress.className = 'progress-bar bg-secondary'; }
        if (sensorIconWrapper) sensorIconWrapper.className = 'stat-icon-wrapper bg-secondary';
        if (sensorIcon) sensorIcon.className = 'bi bi-dash-circle text-white fs-4';
    }

    // Atualizar status do Arduino (LDR)
    updateArduinoStatus(status.arduino);
}

function setSensorBadge(text, color) {
    const badge = document.getElementById('sensorBadge');
    badge.className = `badge bg-${color} text-white`;
    badge.innerHTML = `<i class="bi bi-circle-fill small"></i> ${text}`;
}

// ══════════════════════════════════════════════
// ARDUINO STATUS (LDR)
// ══════════════════════════════════════════════

function updateArduinoStatus(arduino) {
    const label = document.getElementById('arduinoLabel');
    const detail = document.getElementById('arduinoDetail');
    const badge = document.getElementById('arduinoStatusBadge');
    const card = document.getElementById('arduinoStatusCard');

    if (!label || !detail || !badge || !arduino) return;

    if (arduino.status === 'ONLINE') {
        label.textContent = `Arduino (LDR) - ${arduino.port || 'USB'}`;
        detail.innerHTML = `<i class="bi bi-check-circle text-success"></i> Conectado - Ultimo valor: <strong>${arduino.last_value ?? '--'}</strong> - Leituras: ${arduino.total_readings}`;
        badge.className = 'badge bg-success text-white';
        badge.textContent = 'ONLINE';
        card.className = 'card border-0 shadow-sm border-start border-success border-3';

    } else if (arduino.status === 'SIMULACAO') {
        label.textContent = 'Arduino (LDR) - Simulacao';
        detail.innerHTML = '<i class="bi bi-exclamation-triangle text-warning"></i> Arduino nao conectado - luminosidade simulada';
        badge.className = 'badge bg-warning text-dark';
        badge.textContent = 'SIMULACAO';
        card.className = 'card border-0 shadow-sm border-start border-warning border-3';

    } else if (arduino.status === 'ERRO SERIAL') {
        label.textContent = 'Arduino (LDR) - Erro Serial';
        detail.innerHTML = `<i class="bi bi-x-circle text-danger"></i> ${arduino.last_error || 'Erro de comunicacao'}`;
        badge.className = 'badge bg-danger text-white';
        badge.textContent = 'ERRO';
        card.className = 'card border-0 shadow-sm border-start border-danger border-3';

    } else if (arduino.status === 'DESCONECTADO') {
        label.textContent = 'Arduino (LDR) - Desconectado';
        detail.innerHTML = '<i class="bi bi-usb-plug text-danger"></i> Arduino nao detectado nas portas USB';
        badge.className = 'badge bg-danger text-white';
        badge.textContent = 'OFFLINE';
        card.className = 'card border-0 shadow-sm border-start border-danger border-3';

    } else if (arduino.status === 'OFFLINE') {
        label.textContent = 'Arduino (LDR) - Offline';
        detail.innerHTML = '<i class="bi bi-dash-circle text-secondary"></i> Servico nao iniciado';
        badge.className = 'badge bg-secondary text-white';
        badge.textContent = 'OFFLINE';
        card.className = 'card border-0 shadow-sm';

    } else {
        // Estado desconhecido - tratar como offline
        label.textContent = 'Arduino (LDR) - Indisponivel';
        detail.innerHTML = '<i class="bi bi-question-circle text-secondary"></i> Estado desconhecido';
        badge.className = 'badge bg-secondary text-white';
        badge.textContent = '--';
        card.className = 'card border-0 shadow-sm';
    }
}

function updateLastTime() {
    const now = new Date();
    document.getElementById('lastUpdate').textContent =
        `Atualizado: ${now.toLocaleTimeString('pt-BR')}`;
}

// ── Charts Update ──
function updateCharts(data) {
    // Limitar pontos
    const sliced = data.length > CONFIG.maxChartPoints
        ? data.filter((_, i) => i % Math.ceil(data.length / CONFIG.maxChartPoints) === 0)
        : data;

    const labels = sliced.map(d => {
        const dt = new Date(d.created_at);
        return dt.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
    });

    const temps = sliced.map(d => d.temperature);
    const hums = sliced.map(d => d.humidity);
    const lums = sliced.map(d => d.luminosity);

    // Overview charts
    updateChartData(charts.overviewTemp, labels, temps);
    updateChartData(charts.overviewHum, labels, hums);
    updateChartData(charts.overviewLum, labels, lums);

    // Full charts
    updateChartData(charts.temp, labels, temps);
    updateChartData(charts.hum, labels, hums);
    updateChartData(charts.lum, labels, lums);
}

function updateChartData(chart, labels, data) {
    chart.data.labels = labels;
    chart.data.datasets[0].data = data;
    chart.update('none');
}

// ── Recent Readings Table ──
function updateRecentTable(readings) {
    const tbody = document.getElementById('recentReadingsTable');

    if (readings.length === 0) {
        tbody.innerHTML = `<tr><td colspan="4" class="text-center text-muted py-4">
            <i class="bi bi-inbox"></i> Nenhuma leitura disponível.</td></tr>`;
        return;
    }

    tbody.innerHTML = readings.map(r => {
        const dt = new Date(r.created_at);
        const time = dt.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        return `<tr>
            <td class="ps-3"><i class="bi bi-clock text-muted"></i> ${time}</td>
            <td><span class="badge bg-danger bg-opacity-10 text-danger">${parseFloat(r.temperature).toFixed(1)}°C</span></td>
            <td><span class="badge bg-info bg-opacity-10 text-info">${parseFloat(r.humidity).toFixed(1)}%</span></td>
            <td><span class="badge bg-warning bg-opacity-10 text-warning">${Math.round(r.luminosity)}</span></td>
        </tr>`;
    }).join('');
}

// ── Predictions ──
function updatePredictions(data) {
    if (data.status === 'insufficient_data') {
        document.getElementById('predTemp').textContent = '--°C';
        document.getElementById('predHum').textContent = '--%';
        document.getElementById('predLum').textContent = '--';
        document.getElementById('predictionDetails').innerHTML = `
            <div class="text-center text-muted py-4">
                <i class="bi bi-hourglass-split fs-3 d-block mb-2"></i>
                ${data.message || 'Dados insuficientes para previsão.'}
            </div>`;
        return;
    }

    // Temperature prediction
    const tempPred = data.temperature;
    if (tempPred.predictions.length > 0) {
        document.getElementById('predTemp').textContent = tempPred.predictions[0] + '°C';
        document.getElementById('predTempMA').textContent = tempPred.moving_avg || '--';
        setTrendBadge('predTempTrend', tempPred.trend);
        setTrendBadge('tempTrend', tempPred.trend);
    }

    // Humidity prediction
    const humPred = data.humidity;
    if (humPred.predictions.length > 0) {
        document.getElementById('predHum').textContent = humPred.predictions[0] + '%';
        document.getElementById('predHumMA').textContent = humPred.moving_avg || '--';
        setTrendBadge('predHumTrend', humPred.trend);
        setTrendBadge('humTrend', humPred.trend);
    }

    // Luminosity prediction
    const lumPred = data.luminosity;
    if (lumPred.predictions.length > 0) {
        document.getElementById('predLum').textContent = lumPred.predictions[0];
        document.getElementById('predLumMA').textContent = lumPred.moving_avg || '--';
        setTrendBadge('predLumTrend', lumPred.trend);
        setTrendBadge('lumTrend', lumPred.trend);
    }

    // Details
    document.getElementById('predictionDetails').innerHTML = `
        <div class="row g-3">
            <div class="col-md-4">
                <h6 class="fw-bold text-danger"><i class="bi bi-thermometer-half"></i> Temperatura</h6>
                <p class="mb-1">Atual: <strong>${tempPred.current || '--'}°C</strong></p>
                <p class="mb-1">Média móvel: <strong>${tempPred.moving_avg || '--'}°C</strong></p>
                <p class="mb-1">Próximas previsões: <strong>${tempPred.predictions.join(', ') || '--'}°C</strong></p>
                <p class="mb-0">Tendência: ${getTrendLabel(tempPred.trend)}</p>
            </div>
            <div class="col-md-4">
                <h6 class="fw-bold text-info"><i class="bi bi-droplet-half"></i> Humidade</h6>
                <p class="mb-1">Atual: <strong>${humPred.current || '--'}%</strong></p>
                <p class="mb-1">Média móvel: <strong>${humPred.moving_avg || '--'}%</strong></p>
                <p class="mb-1">Próximas previsões: <strong>${humPred.predictions.join(', ') || '--'}%</strong></p>
                <p class="mb-0">Tendência: ${getTrendLabel(humPred.trend)}</p>
            </div>
            <div class="col-md-4">
                <h6 class="fw-bold text-warning"><i class="bi bi-sun"></i> Luminosidade</h6>
                <p class="mb-1">Atual: <strong>${lumPred.current || '--'}</strong></p>
                <p class="mb-1">Média móvel: <strong>${lumPred.moving_avg || '--'}</strong></p>
                <p class="mb-1">Próximas previsões: <strong>${lumPred.predictions.join(', ') || '--'}</strong></p>
                <p class="mb-0">Tendência: ${getTrendLabel(lumPred.trend)}</p>
            </div>
        </div>
        <div class="mt-3 text-muted small">
            <i class="bi bi-info-circle"></i>
            Baseado em ${data.data_points || 0} pontos de dados.
            Algoritmos: média móvel simples e regressão linear.
        </div>`;
}

function setTrendBadge(elementId, trend) {
    const el = document.getElementById(elementId);
    if (!el) return;

    const map = {
        rising: { text: '↑ Subindo', class: 'bg-danger bg-opacity-10 text-danger' },
        falling: { text: '↓ Descendo', class: 'bg-info bg-opacity-10 text-info' },
        stable: { text: '→ Estável', class: 'badge-trend-stable' },
        unknown: { text: '? Indefinido', class: 'bg-secondary bg-opacity-10 text-secondary' },
    };

    const info = map[trend] || map.unknown;
    el.className = `badge ${info.class}`;
    el.textContent = info.text;
}

function getTrendLabel(trend) {
    const map = {
        rising: '<span class="text-danger">↑ Subindo</span>',
        falling: '<span class="text-info">↓ Descendo</span>',
        stable: '<span class="trend-stable-text">→ Estável</span>',
        unknown: '<span class="text-muted">? Indefinido</span>',
    };
    return map[trend] || map.unknown;
}

// ── Alerts ──
function updateAlertsList(alerts) {
    const list = document.getElementById('alertsList');

    if (alerts.length === 0) {
        list.innerHTML = `<div class="list-group-item text-center text-muted py-4">
            <i class="bi bi-check-circle fs-3 d-block mb-2 text-success"></i>
            Nenhum alerta recente. Tudo funcionando normalmente.
        </div>`;
        return;
    }

    const icons = {
        info: 'bi-info-circle text-info',
        warning: 'bi-exclamation-triangle text-warning',
        error: 'bi-x-circle text-danger',
        critical: 'bi-exclamation-octagon text-purple',
    };

    list.innerHTML = alerts.map(a => {
        const dt = new Date(a.created_at);
        const time = dt.toLocaleString('pt-BR', {
            day: '2-digit', month: '2-digit',
            hour: '2-digit', minute: '2-digit'
        });
        const icon = icons[a.level] || icons.info;

        return `<div class="list-group-item alert-item alert-${a.level}-item d-flex align-items-start gap-3 py-3">
            <i class="bi ${icon} fs-5 mt-1"></i>
            <div class="flex-grow-1">
                <div class="fw-medium">${a.message}</div>
                <small class="text-muted">${time}</small>
            </div>
            <span class="badge bg-${a.level === 'error' || a.level === 'critical' ? 'danger' : a.level === 'warning' ? 'warning' : 'info'} bg-opacity-10 text-${a.level === 'error' || a.level === 'critical' ? 'danger' : a.level === 'warning' ? 'warning' : 'info'}">${a.level}</span>
        </div>`;
    }).join('');
}
