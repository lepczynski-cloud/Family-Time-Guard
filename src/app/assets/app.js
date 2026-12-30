'use strict';
for (const form of document.querySelectorAll('form[data-confirm]')) {
  form.addEventListener('submit', (event) => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
}
const remaining = document.getElementById('remaining');
if (remaining) {
  const update = async () => {
    try {
      const response = await fetch('/api/admin/status', {
        credentials: 'same-origin', cache: 'no-store'
      });
      if (!response.ok) return;
      const data = await response.json();
      const values = [
        ['remaining', data.remaining_fmt],
        ['usage', data.usage_fmt],
        ['online', data.online_fmt],
        ['session-label', data.session_label],
        ['policy-label', data.locked_by_policy ? 'ZABLOKOWANY' : 'CZAS DOSTĘPNY']
      ];
      for (const [id, value] of values) {
        const node = document.getElementById(id);
        if (node) node.textContent = value;
      }
      const badge = document.getElementById('policy-label');
      if (badge) badge.className = 'state ' + (data.locked_by_policy ? 'danger' : 'ok');
      const checked = document.getElementById('last-check');
      if (checked) checked.textContent = new Date().toLocaleTimeString('pl-PL');
    } catch (_) {
      // Keep the last visible values while the service restarts.
    }
  };
  window.setInterval(update, 5000);
}
