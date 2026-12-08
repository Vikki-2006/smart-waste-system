const API_BASE = window.location.protocol === 'file:' ? 'http://127.0.0.1:5000' : '';

const ApiClient = {
    getToken() { return localStorage.getItem('tn_swm_token') || ''; },
    setSession(token, user) {
        if (token) localStorage.setItem('tn_swm_token', token);
        if (user) localStorage.setItem('tn_swm_user', JSON.stringify(user));
    },
    clearSession() {
        localStorage.removeItem('tn_swm_token');
        localStorage.removeItem('tn_swm_user');
    },
    getStoredUser() {
        try {
            const raw = localStorage.getItem('tn_swm_user');
            return raw ? JSON.parse(raw) : null;
        } catch { return null; }
    },
    async request(path, options = {}) {
        const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
        const token = this.getToken();
        if (token) headers['Authorization'] = `Bearer ${token}`;
        const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
        const ct = res.headers.get('content-type') || '';
        const payload = ct.includes('application/json') ? await res.json() : await res.text();
        if (!res.ok) {
            throw new Error((typeof payload === 'object' && payload.error) ? payload.error : `Error ${res.status}`);
        }
        return payload;
    },
    _qs(params) {
        const clean = {};
        Object.entries(params || {}).forEach(([k, v]) => {
            if (v !== undefined && v !== null && v !== '') clean[k] = v;
        });
        const q = new URLSearchParams(clean).toString();
        return q ? `?${q}` : '';
    },
    getLocations(params = {}) { return this.request(`/api/locations${this._qs(params)}`); },
    addDistrict(data) { return this.request('/api/locations/districts', { method: 'POST', body: JSON.stringify(data) }); },
    addLocalBody(data) { return this.request('/api/locations/local-bodies', { method: 'POST', body: JSON.stringify(data) }); },
    addWard(data) { return this.request('/api/locations/wards', { method: 'POST', body: JSON.stringify(data) }); },

    getDashboard(params = {}) { return this.request(`/api/dashboard${this._qs(params)}`); },
    getBins(params = {}) { return this.request(`/api/bins${this._qs(params)}`); },
    addBin(data) { return this.request('/api/bins', { method: 'POST', body: JSON.stringify(data) }); },
    updateBin(id, data) { return this.request(`/api/bins/${id}`, { method: 'PUT', body: JSON.stringify(data) }); },
    emptyBin(id) { return this.request(`/api/bins/${id}/empty`, { method: 'POST' }); },
    deleteBin(id) { return this.request(`/api/bins/${id}`, { method: 'DELETE' }); },
    simulateIoT() { return this.request('/api/simulate', { method: 'POST' }); },

    getPredictions(params = {}) { return this.request(`/api/predictions${this._qs(params)}`); },
    retrainModel() { return this.request('/api/predictions/retrain', { method: 'POST' }); },

    optimizeRoute(params = {}) { return this.request(`/api/routes/optimize${this._qs(params)}`); },
    dispatchRoute(binIds, vehicleId) {
        return this.request('/api/routes/dispatch', { method: 'POST', body: JSON.stringify({ bin_ids: binIds, vehicle_id: vehicleId || null }) });
    },

    getVehicles(params = {}) { return this.request(`/api/vehicles${this._qs(params)}`); },
    addVehicle(data) { return this.request('/api/vehicles', { method: 'POST', body: JSON.stringify(data) }); },

    getCollections() { return this.request('/api/collections'); },
    createCollection(data) { return this.request('/api/collections', { method: 'POST', body: JSON.stringify(data) }); },
    updateCollection(id, status, missedReason = null) {
        return this.request(`/api/collections/${id}`, { method: 'PATCH', body: JSON.stringify({ status, missed_reason: missedReason }) });
    },

    getDoorToDoor() { return this.request('/api/door-to-door'); },
    addDoorToDoor(data) { return this.request('/api/door-to-door', { method: 'POST', body: JSON.stringify(data) }); },

    getComplaints(params = {}) { return this.request(`/api/complaints${this._qs(params)}`); },
    createComplaint(data) { return this.request('/api/complaints', { method: 'POST', body: JSON.stringify(data) }); },
    updateComplaint(id, data) { return this.request(`/api/complaints/${id}`, { method: 'PATCH', body: JSON.stringify(data) }); },

    login(email, password) { return this.request('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }); },
    register(data) { return this.request('/api/auth/register', { method: 'POST', body: JSON.stringify(data) }); },
    me() { return this.request('/api/auth/me'); },

    getUsers() { return this.request('/api/users'); },
    createUser(data) { return this.request('/api/users', { method: 'POST', body: JSON.stringify(data) }); },
    updateUser(id, data) { return this.request(`/api/users/${id}`, { method: 'PATCH', body: JSON.stringify(data) }); },
    deleteUser(id) { return this.request(`/api/users/${id}`, { method: 'DELETE' }); },

    getReportsSummary() { return this.request('/api/reports/summary'); },
};
