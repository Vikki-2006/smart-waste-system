const RouteMap = {
    map: null,
    tileLayer: null,
    layerGroup: null,
    lastTheme: null,

    ensureMap() {
        const container = document.getElementById('routeMap');
        if (!container || typeof L === 'undefined') return false;
        const theme = document.documentElement.getAttribute('data-theme') || 'dark';
        const isDark = theme !== 'light';

        if (!this.map) {
            this.map = L.map(container, { zoomControl: true }).setView([11.1271, 78.6569], 7);
            this.layerGroup = L.layerGroup().addTo(this.map);
        }

        if (this.lastTheme !== theme) {
            if (this.tileLayer) this.map.removeLayer(this.tileLayer);
            const tileUrl = isDark
                ? 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png'
                : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
            this.tileLayer = L.tileLayer(tileUrl, {
                attribution: '&copy; OpenStreetMap contributors',
                maxZoom: 19,
            }).addTo(this.map);
            this.lastTheme = theme;
        }

        setTimeout(() => this.map && this.map.invalidateSize(), 120);
        return true;
    },

    render(routeData) {
        const container = document.getElementById('routeMap');
        const allBins = routeData.all_bins || [];
        const stops = routeData.stops || [];
        const pathCoords = routeData.path_coordinates || [];
        const depot = routeData.depot || { latitude: 13.0604, longitude: 80.2496, location: 'SWM Depot' };

        if (!this.ensureMap()) {
            this.renderSvgFallback(container, allBins, stops, depot);
            return;
        }

        this.layerGroup.clearLayers();

        // Depot marker (Navy Blue #000080 with crisp white border)
        const depotIcon = L.divIcon({
            className: 'tn-pin',
            html: `<div style="width:18px;height:18px;border-radius:50%;background:#000080;border:3px solid #FFFFFF;box-shadow:0 2px 8px rgba(0,0,0,0.5);"></div>`,
            iconSize: [18, 18],
            iconAnchor: [9, 9],
        });
        L.marker([depot.latitude, depot.longitude], { icon: depotIcon })
            .bindPopup(`<strong>${depot.location}</strong><br>Municipal SWM Depot`)
            .addTo(this.layerGroup);

        const stopNumById = {};
        stops.forEach((s, idx) => {
            if (!s.is_depot && !stopNumById[s.id]) stopNumById[s.id] = idx;
        });

        const bounds = [[depot.latitude, depot.longitude]];
        allBins.forEach(b => {
            const lat = Number(b.latitude);
            const lng = Number(b.longitude);
            if (isNaN(lat) || isNaN(lng)) return;
            bounds.push([lat, lng]);

            // Red #EF4444 for critical overflow (>=80%), Saffron #FF9933 for warning, Indian Green #138808 for normal/empty
            const color = b.fill_level >= 80 ? '#EF4444' : b.fill_level >= 60 ? '#FF9933' : '#138808';
            const textColor = b.fill_level >= 60 && b.fill_level < 80 ? '#101820' : '#FFFFFF';
            const order = stopNumById[b.id];
            const html = order
                ? `<div style="width:24px;height:24px;border-radius:50%;background:${color};color:${textColor};font-weight:700;font-size:11px;display:grid;place-items:center;border:2px solid #FFFFFF;box-shadow:0 2px 8px rgba(0,0,0,0.45);">${order}</div>`
                : `<div style="width:12px;height:12px;border-radius:50%;background:${color};border:2px solid #FFFFFF;"></div>`;

            const icon = L.divIcon({
                className: 'tn-bin-pin',
                html,
                iconSize: order ? [24, 24] : [12, 12],
                iconAnchor: order ? [12, 12] : [6, 6],
            });
            L.marker([lat, lng], { icon })
                .bindPopup(
                    `<strong>${b.bin_code} — ${b.location}</strong><br>` +
                    `${b.district_name || ''} &bull; ${b.ward_name || ''}<br>` +
                    `Category: ${b.waste_type}<br>Fill: <b>${b.fill_level}%</b>` +
                    (order ? `<br>Route Stop: <b>#${order}</b>` : '')
                )
                .addTo(this.layerGroup);
        });

        if (pathCoords.length >= 2) {
            L.polyline(pathCoords, { color: '#FF9933', weight: 4, opacity: 0.94 }).addTo(this.layerGroup);
        }

        if (bounds.length > 1) {
            this.map.fitBounds(bounds, { padding: [30, 30] });
        }
    },

    renderSvgFallback(container, allBins, stops, depot) {
        if (!container) return;
        const pts = allBins.map(b => ({ lat: Number(b.latitude), lng: Number(b.longitude), ...b }));
        if (depot) pts.push({ lat: depot.latitude, lng: depot.longitude, location: depot.location, is_depot: true, fill_level: 0 });
        if (!pts.length) return;
        const minLat = Math.min(...pts.map(p => p.lat)) - 0.01;
        const maxLat = Math.max(...pts.map(p => p.lat)) + 0.01;
        const minLng = Math.min(...pts.map(p => p.lng)) - 0.01;
        const maxLng = Math.max(...pts.map(p => p.lng)) + 0.01;
        const proj = (lat, lng) => [
            (((lng - minLng) / Math.max(0.001, maxLng - minLng)) * 740 + 30).toFixed(1),
            ((1 - (lat - minLat) / Math.max(0.001, maxLat - minLat)) * 380 + 30).toFixed(1),
        ];
        const poly = stops.map(s => proj(s.latitude, s.longitude).join(',')).join(' ');
        const dots = pts.map(p => {
            const [cx, cy] = proj(p.lat, p.lng);
            const c = p.is_depot ? '#000080' : p.fill_level >= 80 ? '#EF4444' : p.fill_level >= 60 ? '#FF9933' : '#138808';
            return `<circle cx="${cx}" cy="${cy}" r="${p.is_depot ? 8 : 5}" fill="${c}" stroke="#FFFFFF" stroke-width="2"><title>${p.location}</title></circle>`;
        }).join('');
        container.innerHTML = `<svg viewBox="0 0 800 440" style="width:100%;height:100%"><polyline points="${poly}" fill="none" stroke="#FF9933" stroke-width="3"/>${dots}</svg>`;
    },
};
