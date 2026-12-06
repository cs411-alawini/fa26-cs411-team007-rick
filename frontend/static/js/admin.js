

(() => {
    "use strict";
  
    const byId = id => document.getElementById(id);
    const form = byId("admin-form");
  
    if (!form) return;
  
    let selected = null;
    let busy = false;
  
    const msg = (message, error = false) => {
      byId("admin-message").textContent = message;
      byId("admin-message").classList.toggle("admin-error", error);
    };
  
    async function api(path, method = "GET", data) {
      const headers = {Accept: "application/json"};
      const token = byId("admin-token").value;
  
      if (token && method !== "GET") {
        headers["X-Admin-Token"] = token;
      }
  
      if (data !== undefined) {
        headers["Content-Type"] = "application/json";
      }
  
      const response = await fetch(path, {
        method,
        headers,
        ...(data === undefined ? {} : {
          body: JSON.stringify(data)
        })
      });
  
      const result = await response.json();
  
      if (!response.ok) {
        throw new Error(result.error || "Request failed.");
      }
  
      return result;
    }
  
    function controls() {
      byId("admin-save").disabled = busy;
      byId("admin-delete").disabled = busy || selected === null;
  
      for (const id of ["admin-new", "admin-recent"]) {
        byId(id).disabled = busy;
      }
  
      byId("admin-lookup")
        .querySelector("button[type=submit]").disabled = busy;
  
      for (const field of form.elements) {
        if (field.tagName !== "BUTTON") {
          field.disabled = busy;
        }
      }
    }
  
    function clearForm() {
      selected = null;
      form.reset();
  
      byId("admin-id").value = "";
      byId("admin-form-title").textContent = "Add a flight";
      byId("admin-save").textContent = "Add flight";
  
      controls();
    }
  
    function fill(row) {
      selected = String(row.FlightID);
      byId("admin-id").value = selected;
  
      for (const field of form.elements) {
        if (!field.name) continue;
  
        const value = row[field.name];
  
        if (field.type === "checkbox") {
          field.checked = Number(value) === 1;
        } else {
          field.value = value ?? "";
        }
      }
  
      byId("admin-form-title").textContent =
        `Edit flight #${selected}`;
  
      byId("admin-save").textContent = "Save changes";
  
      controls();
    }
  
    function payload() {
      const data = {};
  
      for (const field of form.elements) {
        if (!field.name) continue;
  
        data[field.name] = field.type === "checkbox"
          ? field.checked
          : field.value.trim() || null;
      }
  
      return data;
    }
  
    async function stats(origin, destination) {
      byId("admin-stat-origin").value = origin;
      byId("admin-stat-destination").value = destination;
  
      byId("admin-stats-label").textContent =
        "Loading route statistics…";
  
      for (const id of [
        "admin-total",
        "admin-delayed",
        "admin-cancelled"
      ]) {
        byId(id).textContent = "—";
      }
  
      try {
        const row = await api(
          `/api/route-stats?${new URLSearchParams({
            origin,
            destination
          })}`
        );
  
        byId("admin-stats-label").textContent =
          `${row.Origin} → ${row.Destination}`;
  
        for (const [id, key] of [
          ["admin-total", "TotalFlights"],
          ["admin-delayed", "DelayedFlights"],
          ["admin-cancelled", "CancelledFlights"]
        ]) {
          byId(id).textContent =
            Number(row[key]).toLocaleString();
        }
  
      } catch (error) {
        byId("admin-stats-label").textContent = error.message;
      }
    }
  
    async function run(action) {
      if (busy) return;
  
      busy = true;
      controls();
      msg("");
  
      try {
        await action();
  
      } catch (error) {
        msg(error.message, true);
  
      } finally {
        busy = false;
        controls();
      }
    }
  
    async function loadFlight(id) {
      if (!/^\d+$/.test(id)) {
        throw new Error("Enter a numeric flight ID.");
      }
  
      const row = await api(`/api/admin/flights/${id}`);
  
      fill(row);
      msg(`Loaded flight #${selected}.`);
  
      await stats(row.Origin, row.Destination);
    }
  
    async function refreshOtherViews() {
      // Existing public overview and flight search are refreshed
      // when available.
  
      const jobs = [];
  
      if (typeof loadOverview === "function") {
        jobs.push(loadOverview());
      }
  
      if (typeof searchFlights === "function") {
        jobs.push(searchFlights());
      }
  
      await Promise.allSettled(jobs);
    }
  
    form.addEventListener("submit", event => {
      event.preventDefault();
  
      const data = payload();
  
      run(async () => {
        const editing = selected !== null;
  
        const row = await api(
          editing
            ? `/api/admin/flights/${selected}`
            : "/api/admin/flights",
          editing ? "PUT" : "POST",
          data
        );
  
        fill(row);
  
        msg(
          `Flight #${selected} ${editing ? "updated" : "created"}.`
        );
  
        await Promise.all([
          stats(row.Origin, row.Destination),
          refreshOtherViews()
        ]);
      });
    });
  
    byId("admin-lookup").addEventListener("submit", event => {
      event.preventDefault();
  
      run(() => loadFlight(byId("admin-id").value.trim()));
    });
  
    byId("admin-new").addEventListener("click", () => {
      clearForm();
      msg("");
    });
  
    byId("admin-delete").addEventListener("click", () => {
      if (
        selected === null ||
        !window.confirm(
          `Delete flight #${selected} and its associated delay records?`
        )
      ) {
        return;
      }
  
      run(async () => {
        const row = await api(
          `/api/admin/flights/${selected}`,
          "DELETE"
        );
  
        clearForm();
  
        msg(`Flight #${row.FlightID} deleted.`);
  
        await Promise.all([
          stats(row.Origin, row.Destination),
          refreshOtherViews()
        ]);
      });
    });
  
    byId("admin-recent").addEventListener("click", () =>
      run(async () => {
        const rows = await api("/api/admin/flights");
        const body = byId("admin-list");
  
        body.replaceChildren();
  
        for (const row of rows) {
          const tr = document.createElement("tr");
  
          for (const value of [
            row.FlightID,
            `${row.AirlineCode} ${row.FlightNumber || ""}`,
            `${row.Origin} → ${row.Destination}`,
            row.FlightDate
          ]) {
            const td = document.createElement("td");
  
            td.textContent = value;
            tr.appendChild(td);
          }
  
          const td = document.createElement("td");
          const button = document.createElement("button");
  
          button.type = "button";
          button.className = "reset-button";
          button.textContent = "Select";
  
          button.addEventListener("click", () =>
            run(() => loadFlight(String(row.FlightID)))
          );
  
          td.appendChild(button);
          tr.appendChild(td);
          body.appendChild(tr);
        }
  
        byId("admin-list-wrap").hidden = false;
  
        msg(
          rows.length
            ? "Select a flight to edit or delete."
            : "No flights found."
        );
      })
    );
  
    byId("admin-stats-form").addEventListener("submit", event => {
      event.preventDefault();
  
      run(() => stats(
        byId("admin-stat-origin").value.trim(),
        byId("admin-stat-destination").value.trim()
      ));
    });
  
    run(async () => {
      const [airlines, airports] = await Promise.all([
        api("/api/airlines"),
        api("/api/airports")
      ]);
  
      for (const airline of airlines) {
        const option = document.createElement("option");
  
        option.value = airline.AirlineID;
  
        option.textContent =
          `${airline.AirlineName} (${airline.AirlineCode})`;
  
        byId("admin-AirlineID").appendChild(option);
      }
  
      for (const airport of airports) {
        const option = document.createElement("option");
  
        option.value = airport.AirportCode;
        option.label = airport.AirportName;
  
        byId("admin-airports").appendChild(option);
      }
    });
  
  })();