"use strict";

(function () {
  const el = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const num = (v) => (v === null || v === undefined) ? "—" : parseFloat(v).toFixed(1);
  const msg = (text) => `<div class="rel-msg">${esc(text)}</div>`;

  async function compareRoute(event) {
    event.preventDefault();
    const o = el("rel-origin").value.trim().toUpperCase();
    const d = el("rel-dest").value.trim().toUpperCase();
    const out = el("rel-result");
    if (o === "" || d === "") { out.innerHTML = msg("Enter both airport codes."); return; }
    out.innerHTML = msg("Comparing…");
    try {
      const res = await fetch(`/api/route-reliability?origin=${encodeURIComponent(o)}&dest=${encodeURIComponent(d)}`);
      const data = await res.json();
      if (res.ok === false) { out.innerHTML = msg(data.error || "Request failed."); return; }
      const first = data.airlines[0];
      if (first === undefined || first.Label === "not enough data") {
        out.innerHTML = msg(`Not enough data for ${o} to ${d} (${first ? first.Flights : 0} flights; need 20+).`);
        return;
      }
      let html = '<div class="table-card"><div class="table-scroll"><table><thead><tr><th>Airline</th><th>Flights</th><th>On-time %</th><th>Avg delay (min)</th><th>Cancel %</th><th>Verdict</th></tr></thead><tbody>';
      for (const a of data.airlines) {
        html += `<tr><td>${esc(a.Airline)}</td><td>${esc(a.Flights)}</td><td>${num(a.OnTimePct)}</td><td>${num(a.AvgDelay)}</td><td>${num(a.CancelRate)}</td><td><span class="rel-label rel-${esc(a.Label)}">${esc(a.Label)}</span></td></tr>`;
      }
      html += "</tbody></table></div></div>";
      if (data.causes.length) {
        html += '<h3 class="rel-subhead">Top delay causes</h3><div class="table-card"><div class="table-scroll"><table><thead><tr><th>Cause</th><th>Occurrences</th><th>Avg minutes</th></tr></thead><tbody>';
        for (const c of data.causes) {
          html += `<tr><td>${esc(c.DelayType)}</td><td>${esc(c.Occurrences)}</td><td>${num(c.AvgMinutes)}</td></tr>`;
        }
        html += "</tbody></table></div></div>";
      }
      out.innerHTML = html;
    } catch (error) {
      out.innerHTML = msg("Could not reach the server.");
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    el("rel-form").addEventListener("submit", compareRoute);
  });
})();
