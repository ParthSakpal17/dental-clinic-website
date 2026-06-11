// Admin dashboard for appointment status management and patient follow-up.
const API_BASE_URL =
  window.location.port === "5500" || window.location.protocol === "file:"
    ? "http://localhost:8000"
    : "";
const CLINIC_WHATSAPP_NUMBER_FALLBACK = "917039848332";
const adminLogin = document.querySelector("#adminLogin");
const adminKeyInput = document.querySelector("#adminKey");
const appointmentsTable = document.querySelector("#appointmentsTable");
const adminSummary = document.querySelector("#adminSummary");
const refreshAppointments = document.querySelector("#refreshAppointments");
const filterButtons = document.querySelectorAll(".filter-chip");

let currentAdminKey = "";
let currentFilter = "all";
let currentAppointments = [];

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatDateTime(value) {
  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short"
  });
}

function getAppointmentMessage(appointment) {
  const timeText = appointment.time ? ` at ${appointment.time}` : "";
  return `Hello ${appointment.name}, your ${appointment.service} appointment for ${appointment.date}${timeText} is currently ${appointment.status}. Vikrant Kavitake Dental Clinic, Ratnagiri.`;
}

function getWhatsAppUrl(appointment) {
  const phone = String(appointment.phone || CLINIC_WHATSAPP_NUMBER_FALLBACK).replace(/\D/g, "");
  const indianPhone = phone.length === 10 ? `91${phone}` : phone;
  return `https://wa.me/${indianPhone}?text=${encodeURIComponent(getAppointmentMessage(appointment))}`;
}

function getMailUrl(appointment) {
  const subject = `Appointment ${appointment.status} - Vikrant Kavitake Dental Clinic`;
  return `mailto:${appointment.email}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(getAppointmentMessage(appointment))}`;
}

function getFilteredAppointments() {
  if (currentFilter === "all") {
    return currentAppointments;
  }

  return currentAppointments.filter((appointment) => appointment.status === currentFilter);
}

function renderAppointments() {
  const appointments = getFilteredAppointments();

  if (!appointments.length) {
    appointmentsTable.innerHTML = '<tr><td colspan="8">No appointments found for this filter.</td></tr>';
    adminSummary.textContent = `${currentAppointments.length} total appointment request(s).`;
    return;
  }

  appointmentsTable.innerHTML = appointments
    .map((appointment) => {
      const note = appointment.notes ? `<small>${escapeHtml(appointment.notes)}</small>` : "";
      const time = appointment.time ? `, ${escapeHtml(appointment.time)}` : "";
      return `
        <tr>
          <td>${appointment.id}</td>
          <td>
            <strong>${escapeHtml(appointment.name)}</strong>
            <small>Notify: ${escapeHtml(appointment.notify_channel || "whatsapp")}</small>
          </td>
          <td>
            <a href="tel:+91${escapeHtml(appointment.phone)}">${escapeHtml(appointment.phone)}</a>
            <small>${escapeHtml(appointment.email)}</small>
          </td>
          <td>${escapeHtml(appointment.date)}${time}</td>
          <td>${escapeHtml(appointment.service)}${note}</td>
          <td>
            <select class="status-select" data-id="${appointment.id}" aria-label="Update appointment status">
              ${["new", "confirmed", "completed", "cancelled"]
                .map((status) => `<option value="${status}" ${appointment.status === status ? "selected" : ""}>${status}</option>`)
                .join("")}
            </select>
            <span class="status-pill status-${escapeHtml(appointment.status)}">${escapeHtml(appointment.status)}</span>
          </td>
          <td>
            <div class="table-actions">
              <a class="mini-btn" href="${getWhatsAppUrl(appointment)}" target="_blank" rel="noreferrer">WhatsApp</a>
              <a class="mini-btn" href="${getMailUrl(appointment)}">Email</a>
            </div>
          </td>
          <td>${formatDateTime(appointment.created_at)}</td>
        </tr>
      `;
    })
    .join("");

  adminSummary.textContent = `${appointments.length} shown. ${currentAppointments.length} total appointment request(s).`;
}

function updateAppointmentStatus(appointmentId, status) {
  adminSummary.textContent = "Updating appointment status...";

  fetch(`${API_BASE_URL}/api/appointments/${appointmentId}/status`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      "X-Admin-Key": currentAdminKey
    },
    body: JSON.stringify({ status })
  })
    .then((response) => {
      if (!response.ok) {
        throw new Error("Unable to update status.");
      }
      return response.json();
    })
    .then((data) => {
      currentAppointments = currentAppointments.map((appointment) =>
        appointment.id === data.appointment.id ? data.appointment : appointment
      );
      renderAppointments();
      adminSummary.textContent = `Appointment #${data.appointment.id} marked as ${data.appointment.status}.`;
    })
    .catch(() => {
      adminSummary.textContent = "Status update failed. Check backend server and admin password.";
      renderAppointments();
    });
}

function loadAppointments() {
  if (!currentAdminKey) {
    adminSummary.textContent = "Enter the admin password first.";
    return;
  }

  adminSummary.textContent = "Loading appointments...";

  fetch(`${API_BASE_URL}/api/appointments`, {
    headers: {
      "X-Admin-Key": currentAdminKey
    }
  })
    .then((response) => {
      if (!response.ok) {
        throw new Error("Unable to load appointments.");
      }
      return response.json();
    })
    .then((data) => {
      currentAppointments = data.appointments;
      renderAppointments();
    })
    .catch(() => {
      appointmentsTable.innerHTML = '<tr><td colspan="8">Could not load appointments. Check password and backend server.</td></tr>';
      adminSummary.textContent = "Request failed.";
    });
}

adminLogin.addEventListener("submit", (event) => {
  event.preventDefault();
  currentAdminKey = adminKeyInput.value.trim();
  loadAppointments();
});

refreshAppointments.addEventListener("click", loadAppointments);

appointmentsTable.addEventListener("change", (event) => {
  if (!event.target.classList.contains("status-select")) {
    return;
  }

  updateAppointmentStatus(Number(event.target.dataset.id), event.target.value);
});

filterButtons.forEach((button) => {
  button.addEventListener("click", () => {
    filterButtons.forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    currentFilter = button.dataset.filter;
    renderAppointments();
  });
});
