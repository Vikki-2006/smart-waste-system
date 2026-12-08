const I18N = {
    en: {
        brand_sub: 'Tamil Nadu SWM Command',
        state_label: 'State of Tamil Nadu • Swachh Bharat Mission (Urban)',
        nav_core: 'Command Center',
        nav_ops: 'Municipal Operations',
        nav_gov: 'Governance',
        nav_dashboard: 'Operations Dashboard',
        nav_bins: 'Smart Bin Management',
        nav_ai: 'AI Prediction Center',
        nav_routes: 'Route Optimization',
        nav_collections: 'Collection & Fleet',
        nav_locations: 'Ward & District Mgmt',
        nav_complaints: 'Citizen Complaints',
        nav_admin: 'Admin & Reports',
        btn_simulate: 'Simulate IoT',
        btn_refresh: 'Refresh',
        kpi_total_bins: 'Total Waste Bins',
        kpi_full_bins: 'Full & Overflowing',
        kpi_empty_bins: 'Empty Bins',
        kpi_waste_today: 'Waste Collected Today',
        kpi_pending: 'Pending Collections',
        kpi_vehicles: 'Active Vehicles',
        kpi_ai_alerts: 'AI Overflow Alerts',
        kpi_complaints: 'Open Complaints',
        chart_collection_perf: 'Collection Performance Analytics',
        chart_segregation: 'Waste Segregation (SWM Rules)',
        ward_stats_title: 'Ward-Wise Waste Statistics',
        ai_overview_title: 'AI Overflow & Anomaly Alerts',
        view_portal: 'Open Grievance Portal →',
    },
    ta: {
        brand_sub: 'தமிழ்நாடு திடக்கழிவு மேலாண்மை',
        state_label: 'தமிழ்நாடு அரசு • தூய்மை பாரத இயக்கம் (நகர்ப்புறம்)',
        nav_core: 'கட்டுப்பாட்டு மையம்',
        nav_ops: 'நகராட்சி செயல்பாடுகள்',
        nav_gov: 'நிர்வாகம்',
        nav_dashboard: 'செயல்பாட்டு முகப்பு',
        nav_bins: 'ஸ்மார்ட் குப்பைத் தொட்டிகள்',
        nav_ai: 'AI கணிப்பு மையம்',
        nav_routes: 'வழித்தட மேம்பாடு',
        nav_collections: 'சேகரிப்பு & வாகனங்கள்',
        nav_locations: 'வார்டு & மாவட்ட நிர்வாகம்',
        nav_complaints: 'குடிமக்கள் புகார்கள்',
        nav_admin: 'நிர்வாகம் & அறிக்கைகள்',
        btn_simulate: 'IoT சோதனை',
        btn_refresh: 'புதுப்பி',
        kpi_total_bins: 'மொத்த குப்பைத் தொட்டிகள்',
        kpi_full_bins: 'நிரம்பிய தொட்டிகள்',
        kpi_empty_bins: 'காலியான தொட்டிகள்',
        kpi_waste_today: 'இன்று சேகரித்த கழிவு',
        kpi_pending: 'நிலுவை சேகரிப்புகள்',
        kpi_vehicles: 'செயலில் உள்ள வாகனங்கள்',
        kpi_ai_alerts: 'AI நிரம்பல் எச்சரிக்கை',
        kpi_complaints: 'நிலுவை புகார்கள்',
        chart_collection_perf: 'கழிவு சேகரிப்பு செயல்திறன்',
        chart_segregation: 'கழிவு தரம் பிரிப்பு (6 வகைகள்)',
        ward_stats_title: 'வார்டு வாரியான கழிவு புள்ளிவிவரம்',
        ai_overview_title: 'AI எச்சரிக்கைகள் & அசாதாரண மாற்றங்கள்',
        view_portal: 'புகார் பிரிவைத் திற →',
    },
};

const LocaleManager = {
    lang: localStorage.getItem('tn_swm_lang') || 'en',
    t(key) {
        return (I18N[this.lang] && I18N[this.lang][key]) || I18N.en[key] || key;
    },
    apply() {
        document.documentElement.lang = this.lang === 'ta' ? 'ta' : 'en';
        document.querySelectorAll('[data-i18n]').forEach(el => {
            const k = el.getAttribute('data-i18n');
            el.textContent = this.t(k);
        });
        const btnTxt = document.getElementById('langToggleText');
        if (btnTxt) btnTxt.textContent = this.lang === 'en' ? 'தமிழ்' : 'English';
    },
    toggle() {
        this.lang = this.lang === 'en' ? 'ta' : 'en';
        localStorage.setItem('tn_swm_lang', this.lang);
        this.apply();
    },
};
