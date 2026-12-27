// Admin dashboard — real session-based auth against /api/login,
// /api/appointments, /api/appointments/:id/status.
//
// Session + CSRF tokens are kept in sessionStorage (cleared when the tab
// closes) rather than localStorage, which is somewhat more resistant to
// long-lived token theft. Either is still readable by injected JS if an
// XSS hole exists elsewhere — the real defense against that is escapeHtml()
// below, used on every piece of user-submitted data before it touches the
// DOM.
document.addEventListener('DOMContentLoaded', () => {
  const loginForm = document.getElementById('adminLogin');
  const loginError = document.getElementById('loginError');
  const tableBody = document.getElementById('appointmentsTable');
  const summary = document.getElementById('adminSummary');
  const filterChips = document.querySelectorAll('.filter-chip');
  const refreshBtn = document.getElementById('refreshAppointments');
  const logoutBtn = document.getElementById('logoutBtn');
  const loginSection = document.getElementById('adminLoginSection');
  const dashboardSection = document.getElementById('adminDashboardSection');

  let appointments = [];
  let activeFilter = 'all';

  // --- Escaping: every dynamic value rendered into innerHTML below goes
  // through this first. This is the fix for the stored-XSS pattern found
  // in the original admin table renderer (unescaped template-literal
  // interpolation of patient-submitted data straight into innerHTML).
  function escapeHtml(value) {
    const div = document.createElement('div');
    div.textContent = String(value == null ? '' : value);
    return div.innerHTML;
  }

  function getSession() {
    return {
      token: sessionStorage.getItem('vk_session_token'),
      csrf: sessionStorage.getItem('vk_csrf_token'),
    };
  }

  function setSession(token, csrf) {
    sessionStorage.setItem('vk_session_token', token);
    sessionStorage.setItem('vk_csrf_token', csrf);
  }

  function clearSession() {
    sessionStorage.removeItem('vk_session_token');
    sessionStorage.removeItem('vk_csrf_token');
  }

  function showLoggedOutState(message) {
    clearSession();
    if (loginSection) loginSection.style.display = '';
    if (dashboardSection) dashboardSection.style.display = 'none';
    if (message) {
      loginError.textContent = message;
      loginError.style.display = 'block';
    }
  }

  function showLoggedInState() {
    if (loginSection) loginSection.style.display = 'none';
    if (dashboardSection) dashboardSection.style.display = '';
  }

  const tagClass = (status) => ({
    new: 'tag--new', confirmed: 'tag--confirmed', completed: 'tag--success', cancelled: 'tag--danger',
  }[status] || '');

  function renderSummary() {
    const counts = appointments.reduce((acc, a) => { acc[a.status] = (acc[a.status] || 0) + 1; return acc; }, {});
    summary.textContent =
      `${appointments.length} total · ${counts.new || 0} new · ${counts.confirmed || 0} confirmed · ` +
      `${counts.completed || 0} completed · ${counts.cancelled || 0} cancelled`;
  }

  function renderTable() {
    const filtered = activeFilter === 'all' ? appointments : appointments.filter(a => a.status === activeFilter);

    if (!filtered.length) {
      tableBody.innerHTML = '<tr><td colspan="8">No appointments match this filter.</td></tr>';
      return;
    }

    tableBody.innerHTML = filtered.map(a => `
      <tr>
        <td>A-${escapeHtml(a.id)}</td>
        <td>${escapeHtml(a.name)}</td>
        <td>${escapeHtml(a.phone)}</td>
        <td>${escapeHtml(a.date)} &middot; ${escapeHtml(a.time || '—')}</td>
        <td>${escapeHtml(a.service)}</td>
        <td><span class="tag ${tagClass(a.status)}">${escapeHtml(a.status)}</span></td>
        <td>
          <div class="admin-actions">
            <select class="status-select" data-id="${escapeHtml(a.id)}">
              <option value="new" ${a.status === 'new' ? 'selected' : ''}>New</option>
              <option value="confirmed" ${a.status === 'confirmed' ? 'selected' : ''}>Confirmed</option>
              <option value="completed" ${a.status === 'completed' ? 'selected' : ''}>Completed</option>
              <option value="cancelled" ${a.status === 'cancelled' ? 'selected' : ''}>Cancelled</option>
            </select>
            <a class="btn btn--sm btn--secondary" href="https://wa.me/91${String(a.phone).replace(/\D/g, '').slice(-10)}" target="_blank" rel="noreferrer">WA</a>
          </div>
        </td>
        <td>${escapeHtml(a.created_at)}</td>
      </tr>
    `).join('');

    tableBody.querySelectorAll('.status-select').forEach(sel => {
      sel.addEventListener('change', async (e) => {
        const id = e.target.dataset.id;
        await updateStatus(id, e.target.value);
      });
    });
  }

  async function apiFetch(path, options = {}) {
    const { token } = getSession();
    const headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
    if (token) headers['X-Session-Token'] = token;
    const response = await fetch(path, Object.assign({}, options, { headers }));
    if (response.status === 401) {
      showLoggedOutState('Your session expired. Please log in again.');
      throw new Error('Unauthorized');
    }
    return response;
  }

  async function loadAppointments() {
    try {
      const response = await apiFetch('/api/appointments');
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Failed to load appointments.');
      appointments = data.appointments || [];
      renderSummary();
      renderTable();
    } catch (err) {
      if (err.message !== 'Unauthorized') {
        tableBody.innerHTML = `<tr><td colspan="8">${escapeHtml(err.message)}</td></tr>`;
      }
    }
  }

  async function updateStatus(id, status) {
    const { csrf } = getSession();
    try {
      const response = await apiFetch(`/api/appointments/${id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status, csrf_token: csrf }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Could not update status.');
      await loadAppointments();
    } catch (err) {
      if (err.message !== 'Unauthorized') alert(err.message);
    }
  }

  loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    loginError.style.display = 'none';
    const username = document.getElementById('adminUsername').value.trim();
    const password = document.getElementById('adminPassword').value;

    try {
      const response = await fetch('/api/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      const data = await response.json();
      if (!response.ok) {
        loginError.textContent = data.error || 'Login failed.';
        loginError.style.display = 'block';
        return;
      }
      setSession(data.session_token, data.csrf_token);
      loginForm.reset();
      showLoggedInState();
      await loadAppointments();
    } catch (err) {
      loginError.textContent = 'Could not reach the server. Please try again.';
      loginError.style.display = 'block';
    }
  });

  refreshBtn.addEventListener('click', loadAppointments);

  filterChips.forEach(chip => {
    chip.addEventListener('click', () => {
      filterChips.forEach(c => { c.classList.remove('active'); c.setAttribute('aria-pressed', 'false'); });
      chip.classList.add('active');
      chip.setAttribute('aria-pressed', 'true');
      activeFilter = chip.dataset.filter;
      renderTable();
    });
  });

  logoutBtn.addEventListener('click', async () => {
    try { await apiFetch('/api/logout', { method: 'POST' }); } catch (e) { /* ignore */ }
    showLoggedOutState();
  });

  // On load: if a session token is already present (e.g. same-tab reload),
  // try it — the server will reject it with 401 if it's expired.
  const existing = getSession();
  if (existing.token) {
    showLoggedInState();
    loadAppointments();
  } else {
    showLoggedOutState();
  }
});
