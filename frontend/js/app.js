const AppState = {
    view: 'dashboard',
    period: 'weekly',
    reportPeriod: 'daily',
    districtId: '',
    localBodyId: '',
    locations: { districts: [], local_bodies: [], wards: [], waste_categories: [] },
    bins: [],
    vehicles: [],
    predictions: null,
    routeData: null,
    user: ApiClient.getStoredUser(),
};

const VIEW_TITLES = {
    dashboard: 'Operations Dashboard',
    bins: 'Smart Bin Management',
    predictions: 'AI Prediction Center',
    routes: 'Route Optimization',
    collections: 'Collection & Fleet Management',
    locations: 'Ward & District Management',
    complaints: 'Citizen Grievance Portal',
    admin: 'Admin Dashboard & Reports',
};

document.addEventListener('DOMContentLoaded', async () => {
    initTheme();
    LocaleManager.apply();
    bindNavigation();
    bindGlobalControls();
    bindModals();
    await verifyAuth();
    await loadLocationsDropdowns();

    const hash = window.location.hash.replace('#', '');
    await switchView(VIEW_TITLES[hash] ? hash : 'dashboard');
});

function esc(v) {
    return String(v ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}

function showToast(msg, type = 'info') {
    const c = document.getElementById('toastContainer');
    const t = document.createElement('div');
    t.className = `toast ${type}`;
    const icon = type === 'success' ? 'fa-circle-check' : type === 'error' ? 'fa-circle-exclamation' : 'fa-circle-info';
    t.innerHTML = `<i class="fa-solid ${icon}"></i><span>${esc(msg)}</span>`;
    c.appendChild(t);
    setTimeout(() => t.remove(), 3600);
}

function formatWeight(kg) {
    const val = Number(kg || 0);
    if (val >= 1000) return `${(val / 1000).toFixed(2)} t (${val.toLocaleString('en-IN')} kg)`;
    return `${val.toLocaleString('en-IN')} kg`;
}

function binBadge(fill) {
    if (fill >= 80) return { cls: 'badge-red', label: 'Full', bar: '#EF4444' };
    if (fill >= 60) return { cls: 'badge-saffron', label: 'Warning', bar: '#FF9933' };
    if (fill <= 18) return { cls: 'badge-green', label: 'Empty', bar: '#138808' };
    return { cls: 'badge-navy', label: 'Normal', bar: '#138808' };
}

/* ==================== THEME & LANGUAGE ==================== */

function initTheme() {
    let saved = localStorage.getItem('tn_swm_theme') || 'dark';
    if (saved === 'emerald-dark') saved = 'dark';
    if (saved === 'emerald-light') saved = 'light';
    applyTheme(saved);
    document.getElementById('themeToggleBtn').addEventListener('click', () => {
        const cur = document.documentElement.getAttribute('data-theme');
        applyTheme(cur === 'light' ? 'dark' : 'light');
        loadView(AppState.view);
    });
}

function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('tn_swm_theme', theme);
    const isLight = theme === 'light';
    document.getElementById('themeIcon').className = isLight ? 'fa-solid fa-moon' : 'fa-solid fa-sun';
    const lbl = document.getElementById('themeLabel');
    if (lbl) lbl.textContent = isLight ? 'Light Mode' : 'Dark Mode';
}

/* ==================== NAVIGATION & AUTH ==================== */

function bindNavigation() {
    document.querySelectorAll('.nav-item').forEach(btn => {
        btn.addEventListener('click', () => {
            switchView(btn.dataset.view);
            closeMobileSidebar();
        });
    });
    document.querySelectorAll('[data-jump]').forEach(btn => {
        btn.addEventListener('click', () => switchView(btn.dataset.jump));
    });
    document.getElementById('openSidebarBtn').addEventListener('click', () => {
        document.getElementById('sidebar').classList.add('open');
        document.getElementById('sidebarBackdrop').classList.add('open');
    });
    document.getElementById('closeSidebarBtn').addEventListener('click', closeMobileSidebar);
    document.getElementById('sidebarBackdrop').addEventListener('click', closeMobileSidebar);
}

function closeMobileSidebar() {
    document.getElementById('sidebar').classList.remove('open');
    document.getElementById('sidebarBackdrop').classList.remove('open');
}

async function switchView(view) {
    if (!VIEW_TITLES[view]) view = 'dashboard';
    AppState.view = view;
    window.location.hash = view;
    document.querySelectorAll('.nav-item').forEach(b => b.classList.toggle('active', b.dataset.view === view));
    document.querySelectorAll('.view').forEach(v => v.classList.toggle('active', v.id === `view-${view}`));
    document.getElementById('pageTitle').textContent = VIEW_TITLES[view];
    await loadView(view);
}

async function loadView(view) {
    try {
        if (view === 'dashboard') await loadDashboard();
        else if (view === 'bins') await loadBinsView();
        else if (view === 'predictions') await loadPredictionsView();
        else if (view === 'routes') await loadRoutesView();
        else if (view === 'collections') await loadCollectionsView();
        else if (view === 'locations') await loadLocationsView();
        else if (view === 'complaints') await loadComplaintsView();
        else if (view === 'admin') await loadAdminView();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

async function verifyAuth() {
    if (ApiClient.getToken()) {
        try {
            const res = await ApiClient.me();
            AppState.user = res.user;
            ApiClient.setSession(null, res.user);
        } catch {
            ApiClient.clearSession();
            AppState.user = null;
        }
    }
    renderUserUI();
}

function renderUserUI() {
    const u = AppState.user;
    const avatar = document.getElementById('userAvatar');
    const nameEl = document.getElementById('userName');
    const roleEl = document.getElementById('userRole');
    const topTxt = document.getElementById('topLoginText');
    const sideBtn = document.getElementById('authActionBtn');

    if (u) {
        avatar.textContent = (u.name || 'U')[0].toUpperCase();
        nameEl.textContent = u.name;
        roleEl.textContent = u.role;
        topTxt.textContent = `${u.name.split(' ')[0]} (${u.role})`;
        sideBtn.innerHTML = '<i class="fa-solid fa-right-from-bracket"></i>';
    } else {
        avatar.textContent = 'G';
        nameEl.textContent = 'Public Viewer';
        roleEl.textContent = 'Citizen / Guest';
        topTxt.textContent = 'Sign In';
        sideBtn.innerHTML = '<i class="fa-solid fa-right-to-bracket"></i>';
    }
}

/* ==================== GLOBAL CONTROLS & TN JURISDICTION ==================== */

async function loadLocationsDropdowns() {
    const locs = await ApiClient.getLocations();
    AppState.locations = locs;

    const dSel = document.getElementById('globalDistrictFilter');
    dSel.innerHTML = '<option value="">All TN Districts</option>' +
        locs.districts.map(d => `<option value="${d.id}">${esc(d.name)} (${esc(d.tamil_name || '')})</option>`).join('');

    populateLocalBodiesDropdown();
    populateWardSelectors();
}

function populateLocalBodiesDropdown() {
    const lbSel = document.getElementById('globalLocalBodyFilter');
    const dId = AppState.districtId ? Number(AppState.districtId) : null;
    const filtered = dId
        ? AppState.locations.local_bodies.filter(lb => lb.district_id === dId)
        : AppState.locations.local_bodies;
    lbSel.innerHTML = '<option value="">All Local Bodies</option>' +
        filtered.map(lb => `<option value="${lb.id}">${esc(lb.name)} (${esc(lb.body_type)})</option>`).join('');
}

function populateWardSelectors() {
    const wardOpts = AppState.locations.wards.map(w =>
        `<option value="${w.id}">${esc(w.district_name)} • ${esc(w.local_body_name)} • W-${esc(w.ward_number)} ${esc(w.ward_name)}</option>`
    ).join('');
    ['binWardSelect', 'cmpWardSelect', 'd2dWardSelect'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.innerHTML = wardOpts;
    });
}

function bindGlobalControls() {
    document.getElementById('langToggleBtn').addEventListener('click', () => {
        LocaleManager.toggle();
    });

    document.getElementById('globalDistrictFilter').addEventListener('change', async (e) => {
        AppState.districtId = e.target.value;
        AppState.localBodyId = '';
        populateLocalBodiesDropdown();
        await loadView(AppState.view);
    });

    document.getElementById('globalLocalBodyFilter').addEventListener('change', async (e) => {
        AppState.localBodyId = e.target.value;
        await loadView(AppState.view);
    });

    document.getElementById('refreshAllBtn').addEventListener('click', () => loadView(AppState.view));

    document.getElementById('simulateBtn').addEventListener('click', async () => {
        try {
            const res = await ApiClient.simulateIoT();
            showToast(res.message, 'info');
            await loadView(AppState.view);
        } catch (err) {
            showToast(err.message, 'error');
        }
    });

    const handleAuthBtn = () => {
        if (AppState.user) {
            ApiClient.clearSession();
            AppState.user = null;
            renderUserUI();
            showToast('Signed out', 'info');
            if (AppState.view === 'admin') loadAdminView();
        } else {
            openModal('authModal');
        }
    };
    document.getElementById('topLoginBtn').addEventListener('click', handleAuthBtn);
    document.getElementById('authActionBtn').addEventListener('click', handleAuthBtn);

    // Dashboard period tabs
    document.querySelectorAll('#dashPeriodTabs .seg-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            document.querySelectorAll('#dashPeriodTabs .seg-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            AppState.period = btn.dataset.period;
            await loadDashboard();
        });
    });

    // Bin filters
    ['binSearchInput', 'binStatusFilter', 'binCategoryFilter', 'binSourceFilter'].forEach(id => {
        document.getElementById(id).addEventListener('input', renderBinsGrid);
        document.getElementById(id).addEventListener('change', renderBinsGrid);
    });

    // AI tabs & retrain
    document.querySelectorAll('#aiReportTabs .seg-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('#aiReportTabs .seg-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            AppState.reportPeriod = btn.dataset.report;
            renderAiReport();
        });
    });
    document.getElementById('retrainModelBtn').addEventListener('click', async () => {
        try {
            const res = await ApiClient.retrainModel();
            showToast(`Models retrained (Accuracy ${(res.metrics.accuracy * 100).toFixed(1)}%)`, 'success');
            await loadPredictionsView();
        } catch (err) { showToast(err.message, 'error'); }
    });

    // Route optimizer controls
    const thr = document.getElementById('routeThreshold');
    thr.addEventListener('input', () => { document.getElementById('thresholdVal').textContent = `${thr.value}%`; });
    document.getElementById('generateRouteBtn').addEventListener('click', runRouteOptimization);
    document.getElementById('dispatchRouteBtn').addEventListener('click', dispatchRoute);

    // Collection subtabs
    document.querySelectorAll('#collectionSubTabs .seg-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('#collectionSubTabs .seg-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            ['tasks', 'd2d', 'fleet'].forEach(t => {
                document.getElementById(`ctab-${t}`).classList.toggle('hidden', btn.dataset.ctab !== t);
            });
        });
    });

    // Complaints filter & submit
    document.getElementById('complaintStatusFilter').addEventListener('change', loadComplaintsView);
    document.getElementById('complaintForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            const res = await ApiClient.createComplaint({
                citizen_name: document.getElementById('cmpName').value,
                citizen_phone: document.getElementById('cmpPhone').value,
                ward_id: Number(document.getElementById('cmpWardSelect').value),
                category: document.getElementById('cmpCategory').value,
                location_detail: document.getElementById('cmpLocation').value,
                description: document.getElementById('cmpDesc').value,
            });
            showToast(res.message, 'success');
            e.target.reset();
            await loadComplaintsView();
        } catch (err) { showToast(err.message, 'error'); }
    });

    document.getElementById('printReportBtn').addEventListener('click', () => window.print());
    document.getElementById('adminLoginPromptBtn').addEventListener('click', () => openModal('authModal'));
}

/* ==================== 1. OPERATIONS DASHBOARD ==================== */

async function loadDashboard() {
    const d = await ApiClient.getDashboard({
        district_id: AppState.districtId,
        local_body_id: AppState.localBodyId,
        period: AppState.period,
    });
    AppState.bins = d.bins || [];
    const k = d.kpis;

    document.getElementById('kpiTotalBins').textContent = k.total_bins;
    document.getElementById('kpiBinsBreakdown').textContent = `${k.normal_bins} normal • ${k.warning_bins} warning`;
    document.getElementById('kpiFullBins').textContent = k.full_bins;
    document.getElementById('kpiWarningBins').textContent = `${k.warning_bins} nearing threshold`;
    document.getElementById('kpiEmptyBins').textContent = k.empty_bins;
    document.getElementById('kpiNormalBins').textContent = `${k.normal_bins} normal capacity`;
    document.getElementById('kpiWasteToday').textContent = formatWeight(k.waste_collected_today_kg);
    document.getElementById('kpiTotalTonnes').textContent = `Cumulative: ${k.total_waste_tonnes} tonnes`;
    document.getElementById('kpiPending').textContent = k.pending_collections;
    document.getElementById('kpiMissedFoot').textContent = `${k.missed_collections} missed • ${k.completed_collections} done`;
    document.getElementById('kpiActiveVehicles').textContent = `${k.active_vehicles} / ${k.total_vehicles}`;
    document.getElementById('kpiSegFoot').textContent = `Avg Segregation: ${k.avg_segregation_pct}%`;
    document.getElementById('kpiAiAlerts').textContent = k.predicted_alerts;
    document.getElementById('kpiAnomaliesFoot').textContent = `${k.anomalies_count} Z-score anomalies`;
    document.getElementById('kpiOpenComplaints').textContent = k.open_complaints;

    document.getElementById('navFullBadge').textContent = k.full_bins;
    document.getElementById('navPendingBadge').textContent = k.pending_collections;
    document.getElementById('navComplaintsBadge').textContent = k.open_complaints;

    ChartManager.renderDashboardAnalytics(d.analytics_series || []);
    ChartManager.renderSegregation(d.segregation_stats || []);

    document.getElementById('dashWardTable').innerHTML = (d.ward_stats || []).map(w => `
        <tr>
            <td><strong>${esc(w.ward_label)}</strong></td>
            <td>${esc(w.district_name)}</td>
            <td>${w.households.toLocaleString('en-IN')}</td>
            <td><span class="badge ${w.segregation_pct >= 85 ? 'badge-green' : 'badge-amber'}">${w.segregation_pct}%</span></td>
            <td><strong>${w.avg_fill}%</strong></td>
            <td style="font-size:0.75rem;color:var(--text-muted)">${esc(w.schedule_shift)}</td>
        </tr>
    `).join('');

    const acc = d.ai_overview?.model_info?.metrics?.accuracy || 0.98;
    document.getElementById('dashModelMeta').textContent = `Random Forest accuracy: ${(acc * 100).toFixed(1)}%`;

    document.getElementById('dashAiRiskList').innerHTML = (d.ai_overview?.high_risk_bins || []).map(b => `
        <div class="stack-item">
            <div>
                <h4>${esc(b.bin_code)} • ${esc(b.location)}</h4>
                <p>${esc(b.district_name)} • ${b.fill_level}% &rarr; 24h Pred: <strong>${b.predicted_fill_24h}%</strong>
                ${b.is_anomaly ? ` • <span style="color:${b.fill_level >= 80 ? 'var(--danger)' : 'var(--saffron)'};font-weight:700">Anomaly</span>` : ''}</p>
            </div>
            <span class="badge ${b.predicted_overflow ? 'badge-purple' : 'badge-green'}">${Math.round((b.overflow_probability || 0) * 100)}% risk</span>
        </div>
    `).join('');
}

/* ==================== 2. SMART BIN MANAGEMENT ==================== */

async function loadBinsView() {
    AppState.bins = await ApiClient.getBins({ district_id: AppState.districtId, local_body_id: AppState.localBodyId });
    renderBinsGrid();
}

function renderBinsGrid() {
    const q = document.getElementById('binSearchInput').value.trim().toLowerCase();
    const st = document.getElementById('binStatusFilter').value;
    const cat = document.getElementById('binCategoryFilter').value;
    const src = document.getElementById('binSourceFilter').value;

    const list = AppState.bins.filter(b => {
        const mq = !q || b.location.toLowerCase().includes(q) || (b.bin_code || '').toLowerCase().includes(q) || (b.ward_name || '').toLowerCase().includes(q);
        const mst = st === 'all' || b.status === st;
        const mcat = cat === 'all' || b.waste_type === cat;
        const msrc = src === 'all' || (b.data_source || 'sensor') === src;
        return mq && mst && mcat && msrc;
    });

    const grid = document.getElementById('binsGrid');
    if (!list.length) {
        grid.innerHTML = `<div class="card" style="grid-column:1/-1;text-align:center;color:var(--text-muted)">No smart bins match current filters.</div>`;
        return;
    }

    grid.innerHTML = list.map(b => {
        const badge = binBadge(b.fill_level);
        const srcBadge = b.data_source === 'simulated'
            ? '<span class="badge badge-amber">Simulated IoT</span>'
            : b.data_source === 'manual'
            ? '<span class="badge badge-slate">Manual Entry</span>'
            : '<span class="badge badge-green">Sensor Reading</span>';
        return `
            <div class="bin-card">
                <div class="bin-card-top">
                    <div>
                        <div class="bin-code">${esc(b.bin_code)} &bull; ${esc(b.waste_type)}</div>
                        <div class="bin-title">${esc(b.location)}</div>
                    </div>
                    <span class="badge ${badge.cls}">${badge.label}</span>
                </div>
                <div class="bin-meta">
                    <span><i class="fa-solid fa-city"></i> ${esc(b.district_name)}</span>
                    <span><i class="fa-solid fa-map-pin"></i> ${esc(b.ward_name || b.zone)}</span>
                    <span><i class="fa-solid fa-weight-hanging"></i> ${b.capacity_kg} kg (${b.capacity_liters}L)</span>
                    <span><i class="fa-solid fa-temperature-half"></i> ${b.temperature}°C</span>
                </div>
                <div>
                    <div style="display:flex;justify-content:space-between;font-size:0.82rem">
                        <span>Fill Level</span>
                        <strong style="color:${badge.bar}">${b.fill_level}%</strong>
                    </div>
                    <div class="progress-track"><div class="progress-fill" style="width:${b.fill_level}%;background:${badge.bar}"></div></div>
                </div>
                <div class="bin-meta" style="justify-content:space-between;align-items:center">
                    ${srcBadge}
                    <span class="badge ${b.predicted_overflow ? 'badge-purple' : 'badge-slate'}">AI: ${esc(b.recommended_action)}</span>
                </div>
                <div class="bin-actions">
                    <button class="btn btn-secondary btn-sm" onclick="openEditBinModal(${b.id})"><i class="fa-solid fa-pen"></i> Edit</button>
                    <button class="btn btn-primary btn-sm" onclick="handleEmptyBin(${b.id})"><i class="fa-solid fa-broom"></i> Empty</button>
                </div>
            </div>
        `;
    }).join('');
}

window.handleEmptyBin = async (id) => {
    try {
        await ApiClient.emptyBin(id);
        showToast('Bin marked emptied', 'success');
        await loadBinsView();
    } catch (err) { showToast(err.message, 'error'); }
};

/* ==================== 3. AI PREDICTION CENTER ==================== */

async function loadPredictionsView() {
    const data = await ApiClient.getPredictions({ district_id: AppState.districtId });
    AppState.predictions = data;

    const m = data.model?.metrics || {};
    document.getElementById('aiAccuracy').textContent = `${((m.accuracy || 0) * 100).toFixed(1)}%`;
    document.getElementById('aiModelSub').textContent = `F1 ${((m.f1_score || 0) * 100).toFixed(1)}% • ${m.total_records || 0} TN records`;
    document.getElementById('aiImmediate').textContent = data.summary.immediate_dispatch;
    document.getElementById('aiAnomaliesCount').textContent = data.summary.anomalies_count;
    document.getElementById('aiAvg24h').textContent = `${data.summary.avg_24h_fill}%`;

    ChartManager.renderAiGeneration(data.generation_forecast_7d || []);
    ChartManager.renderAiDemand(data.generation_forecast_7d || []);
    ChartManager.renderFeatureImportance(data.model?.feature_importance || {});
    renderAiReport();

    const rows = [...(data.bin_forecasts || [])].sort((a, b) => b.overflow_probability - a.overflow_probability);
    document.getElementById('aiPredictionsTable').innerHTML = rows.map(f => `
        <tr>
            <td><strong>${esc(f.bin_code)}</strong><br><small style="color:var(--text-muted)">${esc(f.location)}</small></td>
            <td>${esc(f.district_name)}</td>
            <td>${esc(f.waste_type)}</td>
            <td>${f.current_fill}%</td>
            <td><strong>${f.predicted_fill_24h}%</strong></td>
            <td>${f.predicted_fill_48h}%</td>
            <td>${f.hours_to_full} h</td>
            <td><span class="badge ${f.predicted_overflow ? 'badge-purple' : 'badge-slate'}">${Math.round(f.overflow_probability * 100)}%</span></td>
            <td>${f.is_anomaly ? `<span class="badge badge-amber">z=${f.anomaly_score}</span>` : `<span style="color:var(--text-muted)">${f.anomaly_score}</span>`}</td>
            <td><span class="badge ${f.recommended_action === 'Immediate Dispatch' ? 'badge-red' : f.recommended_action === 'Schedule Today' ? 'badge-amber' : 'badge-green'}">${esc(f.recommended_action)}</span></td>
        </tr>
    `).join('');
}

function renderAiReport() {
    if (!AppState.predictions) return;
    const rep = AppState.reportPeriod === 'weekly' ? AppState.predictions.weekly_report : AppState.predictions.daily_report;
    if (!rep) return;
    document.getElementById('aiReportPanel').innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center">
            <strong>${esc(rep.headline)}</strong>
            <span class="badge badge-slate">Generated: ${esc(rep.generated_at)}</span>
        </div>
        <div class="report-stats-grid">
            <div class="report-stat-box"><span>Overflow-Risk Bins</span><strong>${rep.metrics.predicted_overflow_bins}</strong></div>
            <div class="report-stat-box"><span>Z-Score Anomalies</span><strong>${rep.metrics.anomalies_detected}</strong></div>
            <div class="report-stat-box"><span>Collected Volume</span><strong>${rep.metrics.total_waste_tonnes} t</strong></div>
            <div class="report-stat-box"><span>Active Fleet</span><strong>${rep.metrics.active_fleet_count} vehicles</strong></div>
        </div>
        <div>
            <strong>AI Recommendations:</strong>
            <ul style="margin-top:6px;padding-left:18px;color:var(--text-secondary)">
                ${rep.recommendations.map(r => `<li style="margin-bottom:4px">${esc(r)}</li>`).join('')}
            </ul>
        </div>
    `;
}

/* ==================== 4. ROUTE OPTIMIZATION ==================== */

async function loadRoutesView() {
    const vehicles = await ApiClient.getVehicles({ local_body_id: AppState.localBodyId });
    AppState.vehicles = vehicles;
    document.getElementById('routeVehicleSelect').innerHTML = vehicles.map(v =>
        `<option value="${v.id}">${esc(v.vehicle_code)} • ${esc(v.driver_name)} (${v.capacity_kg} kg)</option>`
    ).join('');
    await runRouteOptimization();
}

async function runRouteOptimization() {
    const data = await ApiClient.optimizeRoute({
        district_id: AppState.districtId,
        local_body_id: AppState.localBodyId,
        vehicle_id: document.getElementById('routeVehicleSelect').value,
        threshold: document.getElementById('routeThreshold').value,
        include_predicted: document.getElementById('includePredictedChk').checked,
    });
    AppState.routeData = data;

    document.getElementById('routeDistVal').textContent = `${data.total_distance} km`;
    document.getElementById('routeTimeVal').textContent = `${data.estimated_time_min} min`;
    document.getElementById('routeTrafficSub').textContent = data.traffic_condition || '-';
    document.getElementById('routeFuelVal').textContent = `${data.estimated_fuel_liters} L (₹${data.estimated_fuel_cost_inr})`;
    document.getElementById('routeSavedSub').textContent = `Saved: ${data.fuel_saved_liters} L (₹${data.cost_saved_inr})`;
    document.getElementById('routeLoadVal').textContent = `${data.load_collected_kg} / ${data.vehicle_capacity_kg} kg`;
    document.getElementById('routeCapSub').textContent = `${data.capacity_utilization_pct}% capacity used`;
    document.getElementById('routeEngineVal').textContent = data.routing_engine;
    document.getElementById('routeStopsSub').textContent = `${data.bins_covered} bin stops`;

    const skipped = data.skipped_capacity_bins || [];
    document.getElementById('routeSkippedNote').textContent = skipped.length
        ? `${skipped.length} extra bin(s) deferred due to vehicle payload capacity`
        : 'All priority stops fit within selected vehicle capacity';

    document.getElementById('dispatchRouteBtn').disabled = !(data.stops && data.stops.length > 2);
    RouteMap.render(data);

    const list = document.getElementById('routeStopsList');
    if (!data.stops || !data.stops.length) {
        list.innerHTML = `<p style="color:var(--text-muted);text-align:center;padding:1.5rem">No bins exceed the selected threshold in this jurisdiction.</p>`;
        return;
    }

    list.innerHTML = data.stops.map((s, idx) => `
        <div class="route-stop-card">
            <div class="stop-num ${s.is_depot ? 'depot' : ''}">${s.is_depot ? '<i class="fa-solid fa-warehouse"></i>' : idx}</div>
            <div>
                <strong style="font-size:0.86rem">${esc(s.location)}</strong>
                ${!s.is_depot ? `<span class="badge badge-red">${s.fill_level}%</span>` : ''}
                <div style="font-size:0.75rem;color:var(--text-muted);margin-top:2px">
                    ${s.is_depot ? (idx === 0 ? 'Depot Departure' : 'Return to SWM Depot') : `${esc(s.bin_code)} • ${esc(s.waste_type)} (~${s.est_weight_kg} kg)`}
                    <br>Leg: ${s.leg_distance_km} km • Cumulative: ${s.cumulative_distance_km} km • ETA: +${s.eta_minutes} min
                </div>
            </div>
        </div>
    `).join('');
}

async function dispatchRoute() {
    if (!AppState.routeData?.stops?.length) return;
    const binIds = AppState.routeData.stops.filter(s => !s.is_depot).map(s => s.id);
    const vehicleId = document.getElementById('routeVehicleSelect').value;
    try {
        const res = await ApiClient.dispatchRoute(binIds, vehicleId);
        showToast(res.message, 'success');
    } catch (err) { showToast(err.message, 'error'); }
}

/* ==================== 5. COLLECTIONS, D2D & FLEET ==================== */

async function loadCollectionsView() {
    const [cols, d2d, vehicles, bins] = await Promise.all([
        ApiClient.getCollections(),
        ApiClient.getDoorToDoor(),
        ApiClient.getVehicles(),
        ApiClient.getBins(),
    ]);
    AppState.vehicles = vehicles;
    AppState.bins = bins;

    document.getElementById('collectionsTableBody').innerHTML = cols.map(c => {
        const cls = c.status === 'completed' ? 'badge-green' : c.status === 'missed' ? 'badge-amber' : c.status === 'in_progress' ? 'badge-sky' : 'badge-amber';
        return `
            <tr>
                <td>#${c.id}</td>
                <td><strong>${esc(c.bin_code)}</strong> • ${esc(c.bin_location)}<br><small style="color:var(--text-muted)">${esc(c.district_name)} • ${esc(c.ward_name)}</small></td>
                <td>${esc(c.waste_type || '-')}</td>
                <td>${c.waste_weight_kg} kg</td>
                <td>${esc(c.vehicle_code || 'Unassigned')}<br><small style="color:var(--text-muted)">${esc(c.driver_name || '')}</small></td>
                <td><span class="badge ${cls}">${esc(c.status)}</span>${c.missed_reason ? `<br><small style="color:var(--secondary)">${esc(c.missed_reason)}</small>` : ''}</td>
                <td style="display:flex;gap:4px">
                    ${c.status !== 'completed' ? `
                        <button class="btn btn-primary btn-sm" onclick="handleCollectionUpdate(${c.id}, 'completed')">Complete</button>
                        <button class="btn btn-warning-ghost btn-sm" onclick="handleCollectionMissed(${c.id})">Missed</button>
                    ` : '<span style="color:var(--text-muted);font-size:0.75rem">Done</span>'}
                </td>
            </tr>
        `;
    }).join('');

    document.getElementById('d2dTableBody').innerHTML = d2d.map(l => {
        const other = (Number(l.hazardous_kg) + Number(l.sanitary_kg) + Number(l.ewaste_kg) + Number(l.cd_waste_kg)).toFixed(1);
        return `
            <tr>
                <td>${esc(l.log_date)}</td>
                <td><strong>W-${esc(l.ward_number)} ${esc(l.ward_name)}</strong><br><small style="color:var(--text-muted)">${esc(l.local_body_name)}</small></td>
                <td>${l.households_covered.toLocaleString('en-IN')} / ${l.households_total.toLocaleString('en-IN')}</td>
                <td>${l.wet_waste_kg}</td>
                <td>${l.dry_waste_kg}</td>
                <td>${other}</td>
                <td><span class="badge ${l.segregation_compliance_pct >= 85 ? 'badge-green' : 'badge-amber'}">${l.segregation_compliance_pct}%</span></td>
                <td>${esc(l.vehicle_code)}</td>
            </tr>
        `;
    }).join('');

    document.getElementById('ctab-fleet').innerHTML = vehicles.map(v => {
        const pct = Math.min(100, Math.round((v.current_load_kg / Math.max(1, v.capacity_kg)) * 100));
        return `
            <div class="bin-card">
                <div class="bin-card-top">
                    <div>
                        <div class="bin-code">${esc(v.vehicle_code)} • ${esc(v.vehicle_type)}</div>
                        <div class="bin-title">${esc(v.driver_name)}</div>
                    </div>
                    <span class="badge ${v.status === 'available' ? 'badge-green' : v.status === 'on_route' ? 'badge-blue' : 'badge-amber'}">${esc(v.status.replace('_', ' '))}</span>
                </div>
                <div class="bin-meta">
                    <span><i class="fa-solid fa-building-columns"></i> ${esc(v.local_body_name)}</span>
                    <span><i class="fa-solid fa-phone"></i> ${esc(v.driver_phone || '-')}</span>
                    <span><i class="fa-solid fa-gas-pump"></i> Fuel ${v.fuel_level}% (${v.fuel_efficiency_kmpl || 'EV'} km/L)</span>
                </div>
                <div>
                    <div style="display:flex;justify-content:space-between;font-size:0.8rem">
                        <span>Payload</span><strong>${v.current_load_kg} / ${v.capacity_kg} kg (${pct}%)</strong>
                    </div>
                    <div class="progress-track"><div class="progress-fill" style="width:${pct}%;background:var(--primary)"></div></div>
                </div>
            </div>
        `;
    }).join('');
}

window.handleCollectionUpdate = async (id, status) => {
    try {
        await ApiClient.updateCollection(id, status);
        showToast(`Collection #${id} marked ${status}`, 'success');
        await loadCollectionsView();
    } catch (err) { showToast(err.message, 'error'); }
};

window.handleCollectionMissed = async (id) => {
    const reason = prompt('Reason for missed pickup (e.g., Narrow lane blocked / Vehicle breakdown):', 'Traffic / Access blocked');
    if (reason === null) return;
    try {
        await ApiClient.updateCollection(id, 'missed', reason);
        showToast(`Collection #${id} flagged as missed`, 'info');
        await loadCollectionsView();
    } catch (err) { showToast(err.message, 'error'); }
};

/* ==================== 6. WARD & DISTRICT MANAGEMENT ==================== */

async function loadLocationsView() {
    await loadLocationsDropdowns();
    const { local_bodies, wards } = AppState.locations;
    document.getElementById('localBodiesTable').innerHTML = local_bodies.map(lb => `
        <tr>
            <td><strong>${esc(lb.name)}</strong><br><small style="color:var(--text-muted)">${esc(lb.tamil_name || '')}</small></td>
            <td><span class="badge badge-blue">${esc(lb.body_type)}</span></td>
            <td>${esc(lb.district_name)}</td>
            <td style="font-size:0.78rem">${lb.depot_lat.toFixed(4)}, ${lb.depot_lng.toFixed(4)}<br><small style="color:var(--text-muted)">${esc(lb.depot_name)}</small></td>
        </tr>
    `).join('');

    document.getElementById('wardsTable').innerHTML = wards.map(w => `
        <tr>
            <td><strong>W-${esc(w.ward_number)} ${esc(w.ward_name)}</strong><br><small style="color:var(--text-muted)">${esc(w.zone_name)}</small></td>
            <td>${esc(w.local_body_name)}</td>
            <td>${w.households.toLocaleString('en-IN')}</td>
            <td>${esc(w.sanitary_inspector || '-')}</td>
            <td style="font-size:0.76rem">${esc(w.schedule_shift)}</td>
            <td><span class="badge ${w.segregation_pct >= 85 ? 'badge-green' : 'badge-amber'}">${w.segregation_pct}%</span></td>
        </tr>
    `).join('');
}

/* ==================== 7. CITIZEN COMPLAINTS ==================== */

async function loadComplaintsView() {
    const status = document.getElementById('complaintStatusFilter').value;
    const rows = await ApiClient.getComplaints({ status, district_id: AppState.districtId });
    const canManage = AppState.user && ['admin', 'staff'].includes(AppState.user.role);

    document.getElementById('complaintsTableBody').innerHTML = rows.map(c => {
        const cls = c.status === 'resolved' ? 'badge-green' : c.status === 'open' ? 'badge-amber' : 'badge-sky';
        return `
            <tr>
                <td><strong>${esc(c.ticket_no)}</strong><br><small style="color:var(--text-muted)">${esc(c.district_name || '')}</small></td>
                <td><strong>${esc(c.citizen_name)}</strong><br><small style="color:var(--text-muted)">W-${esc(c.ward_number || '-')} ${esc(c.ward_name || '')}</small></td>
                <td><span class="badge badge-slate">${esc(c.category)}</span><br><small>${esc(c.description)}</small></td>
                <td><span class="badge ${cls}">${esc(c.status)}</span></td>
                <td>
                    ${canManage && c.status !== 'resolved' ? `<button class="btn btn-primary btn-sm" onclick="handleResolveComplaint(${c.id})">Resolve</button>` : `<small style="color:var(--text-muted)">${esc(c.assigned_to || '-')}</small>`}
                </td>
            </tr>
        `;
    }).join('');
}

window.handleResolveComplaint = async (id) => {
    const notes = prompt('Resolution action taken:', 'Ward sanitary team cleared the spot and emptied bin.');
    if (notes === null) return;
    try {
        await ApiClient.updateComplaint(id, { status: 'resolved', resolution_notes: notes, assigned_to: AppState.user?.name });
        showToast('Complaint resolved', 'success');
        await loadComplaintsView();
    } catch (err) { showToast(err.message, 'error'); }
};

/* ==================== 8. ADMIN & REPORTS ==================== */

async function loadAdminView() {
    const report = await ApiClient.getReportsSummary();
    document.getElementById('reportSummaryStats').innerHTML = `
        <div class="report-stat-box"><span>Total Collected</span><strong>${report.total_waste_tonnes} t (${report.total_waste_kg} kg)</strong></div>
        <div class="report-stat-box"><span>Completed / Missed</span><strong>${report.completed_collections} / ${report.missed_collections}</strong></div>
        <div class="report-stat-box"><span>Complaints (Open/Resolved)</span><strong>${report.open_complaints} / ${report.resolved_complaints}</strong></div>
        <div class="report-stat-box"><span>Active Bins / Fleet</span><strong>${report.total_bins} / ${report.total_vehicles}</strong></div>
    `;
    ChartManager.renderAdminWasteTypes(report.waste_type_breakdown || []);

    const banner = document.getElementById('adminAuthBanner');
    const wrap = document.getElementById('usersTableWrap');
    if (!AppState.user || AppState.user.role !== 'admin') {
        banner.classList.remove('hidden');
        wrap.classList.add('hidden');
        return;
    }
    banner.classList.add('hidden');
    wrap.classList.remove('hidden');

    const users = await ApiClient.getUsers();
    document.getElementById('usersTableBody').innerHTML = users.map(u => `
        <tr>
            <td><strong>${esc(u.name)}</strong></td>
            <td>${esc(u.email)}</td>
            <td>
                <select onchange="handleUserRole(${u.id}, this.value)">
                    ${['admin', 'staff', 'driver', 'citizen'].map(r => `<option value="${r}" ${u.role === r ? 'selected' : ''}>${r}</option>`).join('')}
                </select>
            </td>
            <td><span class="badge ${u.status === 'active' ? 'badge-green' : 'badge-slate'}">${esc(u.status)}</span></td>
            <td style="display:flex;gap:4px">
                <button class="btn btn-secondary btn-sm" onclick="handleUserStatus(${u.id}, '${u.status === 'active' ? 'inactive' : 'active'}')">${u.status === 'active' ? 'Disable' : 'Enable'}</button>
                <button class="btn btn-danger-ghost btn-sm" onclick="handleDeleteUser(${u.id})">Delete</button>
            </td>
        </tr>
    `).join('');
}

window.handleUserRole = async (id, role) => {
    try { await ApiClient.updateUser(id, { role }); showToast('Role updated', 'success'); }
    catch (err) { showToast(err.message, 'error'); }
};
window.handleUserStatus = async (id, status) => {
    try { await ApiClient.updateUser(id, { status }); showToast(`User ${status}`, 'success'); await loadAdminView(); }
    catch (err) { showToast(err.message, 'error'); }
};
window.handleDeleteUser = async (id) => {
    try { await ApiClient.deleteUser(id); showToast('User deleted', 'success'); await loadAdminView(); }
    catch (err) { showToast(err.message, 'error'); }
};

/* ==================== MODALS ==================== */

function openModal(id) { document.getElementById(id).classList.remove('hidden'); }
function closeModal(id) { document.getElementById(id).classList.add('hidden'); }

function bindModals() {
    document.querySelectorAll('.modal-close').forEach(btn => {
        btn.addEventListener('click', () => closeModal(btn.dataset.close));
    });

    document.querySelectorAll('[data-auth-tab]').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('[data-auth-tab]').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            const isLogin = tab.dataset.authTab === 'login';
            document.getElementById('loginForm').classList.toggle('hidden', !isLogin);
            document.getElementById('registerForm').classList.toggle('hidden', isLogin);
        });
    });

    document.querySelectorAll('[data-demo]').forEach(chip => {
        chip.addEventListener('click', () => {
            const [e, p] = chip.dataset.demo.split('|');
            document.getElementById('loginEmail').value = e;
            document.getElementById('loginPassword').value = p;
        });
    });

    document.getElementById('loginForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            const res = await ApiClient.login(document.getElementById('loginEmail').value, document.getElementById('loginPassword').value);
            ApiClient.setSession(res.token, res.user);
            AppState.user = res.user;
            renderUserUI();
            closeModal('authModal');
            showToast(`Signed in as ${res.user.name} (${res.user.role})`, 'success');
            await loadView(AppState.view);
        } catch (err) { showToast(err.message, 'error'); }
    });

    document.getElementById('registerForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            const res = await ApiClient.register({
                name: document.getElementById('regName').value,
                email: document.getElementById('regEmail').value,
                phone: document.getElementById('regPhone').value,
                role: document.getElementById('regRole').value,
                password: document.getElementById('regPassword').value,
            });
            ApiClient.setSession(res.token, res.user);
            AppState.user = res.user;
            renderUserUI();
            closeModal('authModal');
            showToast(`Registered ${res.user.name}`, 'success');
        } catch (err) { showToast(err.message, 'error'); }
    });

    // Bin Modal
    document.getElementById('openAddBinBtn').addEventListener('click', () => {
        document.getElementById('binModalTitle').textContent = 'Add Tamil Nadu Smart Bin';
        document.getElementById('binEditId').value = '';
        document.getElementById('binForm').reset();
        openModal('binModal');
    });

    document.getElementById('binForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const id = document.getElementById('binEditId').value;
        const payload = {
            location: document.getElementById('binLocationInput').value,
            ward_id: Number(document.getElementById('binWardSelect').value),
            waste_type: document.getElementById('binTypeInput').value,
            fill_level: Number(document.getElementById('binFillInput').value),
            capacity_liters: Number(document.getElementById('binCapInput').value),
            data_source: document.getElementById('binSourceInput').value,
            latitude: Number(document.getElementById('binLatInput').value),
            longitude: Number(document.getElementById('binLngInput').value),
        };
        try {
            if (id) await ApiClient.updateBin(id, payload);
            else await ApiClient.addBin(payload);
            closeModal('binModal');
            showToast(id ? 'Smart bin updated' : 'Smart bin added', 'success');
            await loadView(AppState.view);
        } catch (err) { showToast(err.message, 'error'); }
    });

    // Collection & D2D & Vehicle modals
    document.getElementById('openScheduleColBtn').addEventListener('click', () => {
        document.getElementById('colBinSelect').innerHTML = AppState.bins.map(b =>
            `<option value="${b.id}">${esc(b.bin_code)} — ${esc(b.location)} (${b.fill_level}%)</option>`
        ).join('');
        document.getElementById('colVehicleSelect').innerHTML = AppState.vehicles.map(v =>
            `<option value="${v.id}">${esc(v.vehicle_code)} — ${esc(v.driver_name)}</option>`
        ).join('');
        openModal('collectionModal');
    });

    document.getElementById('collectionForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await ApiClient.createCollection({
                bin_id: Number(document.getElementById('colBinSelect').value),
                vehicle_id: Number(document.getElementById('colVehicleSelect').value),
                notes: document.getElementById('colNotesInput').value,
            });
            closeModal('collectionModal');
            showToast('Pickup scheduled', 'success');
            await loadCollectionsView();
        } catch (err) { showToast(err.message, 'error'); }
    });

    document.getElementById('openD2DModalBtn').addEventListener('click', () => openModal('d2dModal'));
    document.getElementById('d2dForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await ApiClient.addDoorToDoor({
                ward_id: Number(document.getElementById('d2dWardSelect').value),
                households_covered: Number(document.getElementById('d2dHouseholds').value),
                segregation_compliance_pct: Number(document.getElementById('d2dSegPct').value),
                wet_waste_kg: Number(document.getElementById('d2dWet').value),
                dry_waste_kg: Number(document.getElementById('d2dDry').value),
                hazardous_kg: Number(document.getElementById('d2dHaz').value),
                cd_waste_kg: Number(document.getElementById('d2dOther').value),
                vehicle_code: document.getElementById('d2dVehicle').value,
            });
            closeModal('d2dModal');
            showToast('Door-to-door log saved', 'success');
            await loadCollectionsView();
        } catch (err) { showToast(err.message, 'error'); }
    });

    document.getElementById('openAddVehicleBtn').addEventListener('click', () => {
        document.getElementById('vehLocalBodySelect').innerHTML = AppState.locations.local_bodies.map(lb =>
            `<option value="${lb.id}">${esc(lb.name)}</option>`
        ).join('');
        openModal('vehicleModal');
    });
    document.getElementById('vehicleForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await ApiClient.addVehicle({
                vehicle_code: document.getElementById('vehCodeInput').value,
                local_body_id: Number(document.getElementById('vehLocalBodySelect').value),
                driver_name: document.getElementById('vehDriverInput').value,
                driver_phone: document.getElementById('vehPhoneInput').value,
                capacity_kg: Number(document.getElementById('vehCapInput').value),
                fuel_efficiency_kmpl: Number(document.getElementById('vehKmplInput').value),
            });
            closeModal('vehicleModal');
            showToast('Vehicle registered', 'success');
            await loadCollectionsView();
        } catch (err) { showToast(err.message, 'error'); }
    });

    // Location add modals
    document.getElementById('openAddDistrictBtn').addEventListener('click', () => openLocationModal('district'));
    document.getElementById('openAddLocalBodyBtn').addEventListener('click', () => openLocationModal('local_body'));
    document.getElementById('openAddWardBtn').addEventListener('click', () => openLocationModal('ward'));

    document.getElementById('locationForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const kind = document.getElementById('locKind').value;
        try {
            if (kind === 'district') {
                await ApiClient.addDistrict({
                    name: document.getElementById('locDistName').value,
                    tamil_name: document.getElementById('locDistTa').value,
                    code: document.getElementById('locDistCode').value,
                });
            } else if (kind === 'local_body') {
                await ApiClient.addLocalBody({
                    district_id: Number(document.getElementById('locLbDist').value),
                    name: document.getElementById('locLbName').value,
                    body_type: document.getElementById('locLbType').value,
                    depot_lat: Number(document.getElementById('locLbLat').value),
                    depot_lng: Number(document.getElementById('locLbLng').value),
                });
            } else {
                await ApiClient.addWard({
                    local_body_id: Number(document.getElementById('locWardLb').value),
                    zone_name: document.getElementById('locWardZone').value,
                    ward_number: document.getElementById('locWardNum').value,
                    ward_name: document.getElementById('locWardName').value,
                    households: Number(document.getElementById('locWardHH').value),
                    sanitary_inspector: document.getElementById('locWardInsp').value,
                });
            }
            closeModal('locationModal');
            showToast('Location saved', 'success');
            await loadLocationsView();
        } catch (err) { showToast(err.message, 'error'); }
    });

    // User modal
    document.getElementById('openAddUserBtn').addEventListener('click', () => openModal('userModal'));
    document.getElementById('userForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await ApiClient.createUser({
                name: document.getElementById('usrNameInput').value,
                email: document.getElementById('usrEmailInput').value,
                role: document.getElementById('usrRoleInput').value,
                password: document.getElementById('usrPasswordInput').value,
            });
            closeModal('userModal');
            showToast('User created', 'success');
            await loadAdminView();
        } catch (err) { showToast(err.message, 'error'); }
    });
}

function openLocationModal(kind) {
    document.getElementById('locKind').value = kind;
    const fields = document.getElementById('locFields');
    if (kind === 'district') {
        document.getElementById('locationModalTitle').textContent = 'Add Tamil Nadu District';
        fields.innerHTML = `
            <label>District Name <input id="locDistName" required placeholder="e.g., Thanjavur"></label>
            <label>Tamil Name <input id="locDistTa" placeholder="தஞ்சாவூர்"></label>
            <label>RTO Code <input id="locDistCode" placeholder="TN-49"></label>
        `;
    } else if (kind === 'local_body') {
        document.getElementById('locationModalTitle').textContent = 'Add Corporation / Municipality / Town Panchayat';
        fields.innerHTML = `
            <label>District <select id="locLbDist">${AppState.locations.districts.map(d => `<option value="${d.id}">${esc(d.name)}</option>`).join('')}</select></label>
            <label>Local Body Name <input id="locLbName" required placeholder="e.g., Thanjavur City Municipal Corporation"></label>
            <label>Type <select id="locLbType"><option>Corporation</option><option>Municipality</option><option>Town Panchayat</option></select></label>
            <div class="form-row">
                <label>Depot Lat <input id="locLbLat" type="number" step="0.0001" value="10.7870"></label>
                <label>Depot Lng <input id="locLbLng" type="number" step="0.0001" value="79.1378"></label>
            </div>
        `;
    } else {
        document.getElementById('locationModalTitle').textContent = 'Add Ward';
        fields.innerHTML = `
            <label>Local Body <select id="locWardLb">${AppState.locations.local_bodies.map(lb => `<option value="${lb.id}">${esc(lb.name)}</option>`).join('')}</select></label>
            <label>Zone Name <input id="locWardZone" required value="Central Zone"></label>
            <div class="form-row">
                <label>Ward No <input id="locWardNum" required placeholder="42"></label>
                <label>Ward Name <input id="locWardName" required placeholder="East Gate"></label>
            </div>
            <div class="form-row">
                <label>Households <input id="locWardHH" type="number" value="2800"></label>
                <label>Sanitary Inspector <input id="locWardInsp" placeholder="Inspector Name"></label>
            </div>
        `;
    }
    openModal('locationModal');
}

window.openEditBinModal = (id) => {
    const b = AppState.bins.find(x => x.id === id);
    if (!b) return;
    document.getElementById('binModalTitle').textContent = `Edit ${b.bin_code}`;
    document.getElementById('binEditId').value = b.id;
    document.getElementById('binLocationInput').value = b.location;
    if (b.ward_id) document.getElementById('binWardSelect').value = b.ward_id;
    document.getElementById('binTypeInput').value = b.waste_type;
    document.getElementById('binFillInput').value = b.fill_level;
    document.getElementById('binCapInput').value = b.capacity_liters;
    document.getElementById('binSourceInput').value = b.data_source || 'manual';
    document.getElementById('binLatInput').value = b.latitude;
    document.getElementById('binLngInput').value = b.longitude;
    openModal('binModal');
};
