document.addEventListener('DOMContentLoaded', () => {
    const sidebar = document.getElementById('drSidebar');
    const toggleBtn = document.getElementById('sidebarToggle');

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', () => sidebar.classList.toggle('show'));
    }

    const updateThemeUI = (theme) => {
        document.documentElement.setAttribute('data-bs-theme', theme);
        document.querySelectorAll('.dr-theme-toggle').forEach((btn) => {
            const icon = btn.querySelector('i');
            const label = btn.querySelector('.dr-theme-label');
            if (theme === 'light') {
                if (icon) icon.className = 'bi bi-moon-stars';
                if (label) label.textContent = 'Dark';
            } else {
                if (icon) icon.className = 'bi bi-sun';
                if (label) label.textContent = 'Light';
            }
        });
    };

    const currentTheme = localStorage.getItem('dr-theme') || 'dark';
    updateThemeUI(currentTheme);

    document.querySelectorAll('.dr-theme-toggle').forEach((btn) => {
        btn.addEventListener('click', () => {
            const nextTheme = document.documentElement.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
            localStorage.setItem('dr-theme', nextTheme);
            updateThemeUI(nextTheme);
        });
    });

    document.querySelectorAll('form[data-loading]').forEach((form) => {
        form.addEventListener('submit', () => {
            showLoading(form.getAttribute('data-loading') || 'Processing...');
        });
    });

    const selectAllBtn = document.getElementById('selectAllMedia');
    if (selectAllBtn) {
        selectAllBtn.addEventListener('change', (e) => {
            document.querySelectorAll('.media-select-checkbox').forEach((cb) => {
                cb.checked = e.target.checked;
            });
        });
    }
});

function showLoading(message = 'Processing...') {
    const overlay = document.getElementById('drLoadingOverlay');
    const text = document.getElementById('drLoadingText');
    if (overlay) {
        if (text) text.textContent = message;
        overlay.classList.add('active');
    }
}
