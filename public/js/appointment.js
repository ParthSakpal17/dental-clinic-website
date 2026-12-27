// Appointment booking form — talks to the real backend at /api/appointments.
// Client-side checks below are for fast, friendly UX only. The actual
// security boundary is server-side validation in backend/server.py
// (validate_appointment) — never trust this file alone.
document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('appointmentForm');
  const fields = document.getElementById('formFields');
  const success = document.getElementById('formSuccess');
  const successMessage = document.getElementById('successMessage');
  const waBtn = document.getElementById('whatsappConfirmBtn');
  const submitBtn = document.getElementById('submitFormBtn');
  const formError = document.getElementById('formError');

  // Client-side date guard: block past dates and Sundays in the date
  // picker itself, purely for UX. The server enforces this independently.
  const dateInput = document.getElementById('date');
  if (dateInput) {
    const today = new Date();
    dateInput.min = today.toISOString().split('T')[0];
    dateInput.addEventListener('input', () => {
      if (!dateInput.value) return;
      const chosen = new Date(dateInput.value + 'T00:00:00');
      if (chosen.getDay() === 0) {
        document.getElementById('errorDate').textContent = 'The clinic is closed on Sundays.';
      } else {
        document.getElementById('errorDate').textContent = '';
      }
    });
  }

  const rules = {
    name: v => /^[A-Za-z][A-Za-z\s.'-]{1,79}$/.test(v.trim()) || 'Enter a valid name (letters only, 2-80 characters).',
    phone: v => /^[6-9]\d{9}$/.test(v.replace(/\D/g, '')) || 'Enter a valid 10-digit mobile number.',
    email: v => /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,24}$/.test(v.trim()) || 'Enter a valid email address.',
    date: v => v.trim().length > 0 || 'Please choose a preferred date.',
    service: v => v.trim().length > 0 || 'Please select a service.'
  };

  function setFieldError(key, message) {
    const input = document.getElementById(key);
    const errorEl = document.getElementById('error' + key.charAt(0).toUpperCase() + key.slice(1));
    if (errorEl) errorEl.textContent = message || '';
    if (input) input.style.borderColor = message ? 'var(--danger)' : '';
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (formError) formError.textContent = '';

    let valid = true;
    Object.keys(rules).forEach(key => {
      const input = document.getElementById(key);
      const result = rules[key](input.value);
      setFieldError(key, result === true ? '' : result);
      if (result !== true) valid = false;
    });
    if (!valid) return;

    const payload = {
      name: document.getElementById('name').value.trim(),
      phone: document.getElementById('phone').value.trim(),
      email: document.getElementById('email').value.trim(),
      date: document.getElementById('date').value,
      time: document.getElementById('time').value,
      service: document.getElementById('service').value,
      notes: document.getElementById('notes').value.trim(),
      notify_channel: document.getElementById('notifyChannel').value,
      // Honeypot field — must stay empty. Real visitors never see or fill
      // this (it's visually hidden); bots that auto-fill every input trip it.
      website: document.getElementById('website') ? document.getElementById('website').value : ''
    };

    submitBtn.disabled = true;
    submitBtn.textContent = 'Submitting...';

    try {
      const response = await fetch('/api/appointments', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await response.json();

      if (!response.ok) {
        if (formError) {
          formError.textContent = data.error || 'Something went wrong. Please try again.';
          formError.style.display = 'block';
        }
        submitBtn.disabled = false;
        submitBtn.textContent = 'Submit Request';
        return;
      }

      const message = encodeURIComponent(
        `Hi, I'm ${payload.name}. I'd like to confirm my ${payload.service} appointment on ${payload.date} at Vikrant Kavitake Dental Clinic. (Ref: A-${data.appointment_id})`
      );
      waBtn.href = `https://wa.me/917039848332?text=${message}`;
      if (successMessage) {
        successMessage.textContent = `Your request (Ref: A-${data.appointment_id}) has been received. Our team will confirm shortly.`;
      }
      fields.style.display = 'none';
      success.classList.add('show');
    } catch (err) {
      if (formError) {
        formError.textContent = 'Could not reach the server. Please check your connection and try again.';
        formError.style.display = 'block';
      }
      submitBtn.disabled = false;
      submitBtn.textContent = 'Submit Request';
    }
  });
});
