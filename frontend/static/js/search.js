"use strict";

(function () {
  const el = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const msg = (text) => `<div class="kw-msg">${esc(text)}</div>`;

  async function runSearch(event) {
    event.preventDefault();
    const q = el("kw-q").value.trim();
    const out = el("kw-result");
    if (q === "") { out.innerHTML = msg("Type something to search."); return; }
    try {
      const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
      const rows = await res.json();
      if (res.ok === false) { out.innerHTML = msg(rows.error || "Search failed."); return; }
      if (rows.length === 0) { out.innerHTML = msg("No matches."); return; }
      let html = '<div class="table-card"><div class="table-scroll"><table><thead><tr><th>Type</th><th>Code</th><th>Name</th><th>City</th><th>Flights</th></tr></thead><tbody>';
      for (const r of rows) {
        html += `<tr><td>${esc(r.Type)}</td><td>${esc(r.Code)}</td><td>${esc(r.Name)}</td><td>${esc(r.City)}</td><td>${Number(r.Flights).toLocaleString("en-US")}</td></tr>`;
      }
      out.innerHTML = html + "</tbody></table></div></div>";
    } catch (error) {
      out.innerHTML = msg("Could not reach the server.");
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    el("kw-form").addEventListener("submit", runSearch);
  });
})();
