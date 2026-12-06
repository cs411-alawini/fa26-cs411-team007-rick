"use strict";

(function () {
  const el = (id) => document.getElementById(id);
  const fmt = (value, suffix) => (value === null || value === undefined) ? "—" : `${Number(value).toFixed(1)}${suffix}`;
  const safe = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));

  function showError(message) {
    el("weather-error").textContent = message;
    el("weather-error").hidden = false;
  }

  function render(rows) {
    if (rows.length === 0) {
      el("weather-rows").innerHTML = '<tr><td colspan="7" class="empty-row">No insights yet. Click Refresh insights.</td></tr>';
      el("weather-caption").textContent = "No weather insights computed yet.";
      return;
    }
    el("weather-caption").textContent = `Last updated ${rows[0].ComputedAt} UTC · ${rows.length} airports`;
    el("weather-rows").innerHTML = rows.map((row) => {
      const flagged = Number(row.AboveAvgDelay) === 1;
      const badge = flagged ? ' <span class="status late">Above average</span>' : "";
      return `<tr>
        <td>${safe(row.AirportCode)}${row.City ? ` · ${safe(row.City)}` : ""}</td>
        <td>${Number(row.LateFlights).toLocaleString("en-US")}</td>
        <td>${fmt(row.DelayRate, "%")}${badge}</td>
        <td>${fmt(row.AvgTempC, "°C")}</td>
        <td>${fmt(row.AvgWindSpeed, " m/s")}</td>
        <td>${fmt(row.AvgVisibility, " km")}</td>
        <td>${fmt(row.AvgPrecip, " mm")}</td>
      </tr>`;
    }).join("");
  }

  async function load() {
    el("weather-error").hidden = true;
    try {
      const response = await fetch("/api/weather-impact");
      const data = await response.json();
      if (response.ok === false) throw new Error(data.error || "Could not load weather insights.");
      render(data);
    } catch (error) {
      showError(error.message);
    }
  }

  async function refresh() {
    const button = el("weather-refresh");
    button.disabled = true;
    button.textContent = "Refreshing…";
    el("weather-error").hidden = true;
    try {
      const response = await fetch("/api/weather-impact/refresh", { method: "POST" });
      const data = await response.json();
      if (response.ok === false) throw new Error(data.error || "Refresh failed. Nothing was changed.");
      await load();
    } catch (error) {
      showError(error.message);
    } finally {
      button.disabled = false;
      button.textContent = "Refresh insights";
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    el("weather-refresh").addEventListener("click", refresh);
    load();
  });
})();
