const ChartManager = {
    instances: {},

    destroy(key) {
        if (this.instances[key]) {
            this.instances[key].destroy();
            delete this.instances[key];
        }
    },

    palette() {
        const dark = document.documentElement.getAttribute('data-theme') !== 'light';
        return {
            saffron: '#FF9933',
            saffronSoft: 'rgba(255, 153, 51, 0.2)',
            green: '#138808',
            greenBright: dark ? '#22C55E' : '#138808',
            greenSoft: 'rgba(19, 136, 8, 0.22)',
            navy: dark ? '#3B82F6' : '#000080',
            white: '#FFFFFF',
            danger: '#EF4444',
            tick: dark ? '#CBD5E1' : '#334155',
            grid: dark ? 'rgba(255, 255, 255, 0.08)' : 'rgba(16, 24, 32, 0.08)',
            tooltipBg: dark ? '#1C2833' : '#FFFFFF',
            tooltipText: dark ? '#FFFFFF' : '#101820',
            tooltipBorder: dark ? '#2B3B4B' : '#DCE3EC',
        };
    },

    baseOptions() {
        const p = this.palette();
        return {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: p.tick, font: { family: 'Inter', size: 11 } } },
                tooltip: {
                    backgroundColor: p.tooltipBg,
                    titleColor: p.tooltipText,
                    bodyColor: p.tooltipText,
                    borderColor: p.tooltipBorder,
                    borderWidth: 1,
                },
            },
            scales: {
                x: { ticks: { color: p.tick, font: { size: 11 } }, grid: { display: false } },
                y: { ticks: { color: p.tick, font: { size: 11 } }, grid: { color: p.grid }, beginAtZero: true },
            },
        };
    },

    renderDashboardAnalytics(series) {
        const ctx = document.getElementById('dashAnalyticsChart')?.getContext('2d');
        if (!ctx || typeof Chart === 'undefined') return;
        this.destroy('dashAnalytics');
        const p = this.palette();

        this.instances.dashAnalytics = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: series.map(s => s.label),
                datasets: [{
                    label: 'Collected Waste (kg)',
                    data: series.map(s => s.weight_kg),
                    backgroundColor: p.green,
                    hoverBackgroundColor: p.saffron,
                    borderRadius: 6,
                }],
            },
            options: this.baseOptions(),
        });
    },

    renderSegregation(stats) {
        const ctx = document.getElementById('dashSegregationChart')?.getContext('2d');
        if (!ctx || typeof Chart === 'undefined') return;
        this.destroy('dashSeg');

        const p = this.palette();
        const colors = [p.green, p.saffron, p.danger, p.navy, '#E2E8F0', '#64748B'];
        this.instances.dashSeg = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: stats.map(s => `${s.category} (${s.pct}%)`),
                datasets: [{ data: stats.map(s => s.weight_kg), backgroundColor: colors, borderWidth: 1, borderColor: p.tooltipBg }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '64%',
                plugins: { legend: { position: 'bottom', labels: { color: p.tick, font: { size: 11 } } } },
            },
        });
    },

    renderAiGeneration(forecast) {
        const ctx = document.getElementById('aiGenerationChart')?.getContext('2d');
        if (!ctx || typeof Chart === 'undefined') return;
        this.destroy('aiGen');
        const p = this.palette();

        this.instances.aiGen = new Chart(ctx, {
            type: 'line',
            data: {
                labels: forecast.map(d => d.label),
                datasets: [{
                    label: 'Predicted Waste (kg)',
                    data: forecast.map(d => d.predicted_waste_kg),
                    borderColor: p.saffron,
                    backgroundColor: p.saffronSoft,
                    pointBackgroundColor: p.saffron,
                    pointBorderColor: p.white,
                    pointRadius: 4,
                    fill: true,
                    tension: 0.32,
                }],
            },
            options: this.baseOptions(),
        });
    },

    renderAiDemand(forecast) {
        const ctx = document.getElementById('aiDemandChart')?.getContext('2d');
        if (!ctx || typeof Chart === 'undefined') return;
        this.destroy('aiDem');
        const p = this.palette();

        this.instances.aiDem = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: forecast.map(d => d.label),
                datasets: [
                    { label: 'Predicted Full Bins', data: forecast.map(d => d.predicted_full_bins), backgroundColor: p.saffron, borderRadius: 5 },
                    { label: 'Trucks Needed', data: forecast.map(d => d.trucks_needed), backgroundColor: p.green, borderRadius: 5 },
                ],
            },
            options: this.baseOptions(),
        });
    },

    renderFeatureImportance(featureMap) {
        const ctx = document.getElementById('aiFeatureChart')?.getContext('2d');
        if (!ctx || typeof Chart === 'undefined') return;
        this.destroy('aiFeat');

        const p = this.palette();
        const labels = Object.keys(featureMap || {});
        const vals = Object.values(featureMap || {}).map(v => Math.round(v * 100));
        this.instances.aiFeat = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels,
                datasets: [{ data: vals, backgroundColor: [p.saffron, p.green, p.navy, p.white, '#94A3B8', p.danger], borderWidth: 1, borderColor: p.tooltipBg }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '62%',
                plugins: { legend: { position: 'bottom', labels: { color: p.tick, font: { size: 11 } } } },
            },
        });
    },

    renderAdminWasteTypes(breakdown) {
        const ctx = document.getElementById('adminWasteTypeChart')?.getContext('2d');
        if (!ctx || typeof Chart === 'undefined') return;
        this.destroy('adminWt');

        const p = this.palette();
        this.instances.adminWt = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: breakdown.map(b => b.waste_type),
                datasets: [{
                    label: 'Avg Fill %',
                    data: breakdown.map(b => b.avg_fill),
                    backgroundColor: breakdown.map(b => b.avg_fill >= 80 ? p.danger : b.avg_fill >= 60 ? p.saffron : p.green),
                    borderRadius: 6,
                }],
            },
            options: {
                ...this.baseOptions(),
                plugins: { ...this.baseOptions().plugins, legend: { display: false } },
                scales: {
                    x: { ticks: { color: p.tick, font: { size: 10 } }, grid: { display: false } },
                    y: { ticks: { color: p.tick }, grid: { color: p.grid }, max: 100, beginAtZero: true },
                },
            },
        });
    },
};
