"use strict";

const $ = (id) => document.getElementById(id);
const formatNumber = (value) => Number(value ?? 0).toLocaleString("en-US");
const text = (value) => value === null || value === undefined || value === "" ? "—" : String(value);

function escapeHtml(value) {
  return text(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[character]));
}

async function requestJSON(path) {
  const response = await fetch(path, { headers: { Accept: "application/json" } });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}

function showError(message) {
  const element = $("error-message");
  element.textContent = message;
  element.hidden = false;
}
function hideError() { $("error-message").hidden = true; }

async function loadOverview() {
  const counts = await requestJSON("/api/overview");
  $("count-flights").textContent = formatNumber(counts.Flights);
  $("count-delays").textContent = formatNumber(counts.FlightDelays);
  $("count-weather").textContent = formatNumber(counts.WeatherObservations);
}

async function loadAirlinesAndAirports() {
  const [airlines, airports] = await Promise.all([
    requestJSON("/api/airlines"), requestJSON("/api/airports")
  ]);
  for (const airline of airlines) {
    const option = document.createElement("option");
    option.value = airline.AirlineID;
    option.textContent = `${airline.AirlineName} (${airline.AirlineCode})`;
    $("airline").appendChild(option);
  }
  for (const airport of airports) {
    const option = document.createElement("option");
    option.value = airport.AirportCode;
    option.label = `${airport.AirportName || airport.AirportCode}${airport.City ? ` · ${airport.City}` : ""}`;
    $("airport-options").appendChild(option);
  }
}

function renderSummary(summary) {
  $("result-total").textContent = formatNumber(summary.TotalFlights);
  $("result-delay").textContent = summary.AvgArrivalDelayMinutes === null
    ? "—" : `${Number(summary.AvgArrivalDelayMinutes).toFixed(1)} min`;
  $("result-ontime").textContent = summary.OnTimeRate === null
    ? "—" : `${Number(summary.OnTimeRate).toFixed(1)}%`;
  $("result-cancel").textContent = summary.CancellationRate === null
    ? "—" : `${Number(summary.CancellationRate).toFixed(1)}%`;
}

function renderFlights(flights, total) {
  $("results-caption").textContent = `Showing ${Math.min(flights.length, 25)} of ${formatNumber(total)} matching flights`;
  if (!flights.length) {
    $("flight-rows").innerHTML = '<tr><td colspan="7" class="empty-row">No flights match your search. Try another airport or airline.</td></tr>';
    return;
  }
  $("flight-rows").innerHTML = flights.map((flight) => {
    const cancelled = Number(flight.Cancelled) === 1;
    const delay = flight.ArrivalDelayMinutes;
    const late = !cancelled && delay !== null && Number(delay) >= 15;
    const status = cancelled ? "Cancelled" : late ? "Delayed" : "Completed";
    const statusClass = cancelled ? "cancel" : late ? "late" : "";
    return `<tr>
      <td>${escapeHtml(`${flight.AirlineCode || ""} ${flight.FlightNumber || ""}`.trim())}</td>
      <td>${escapeHtml(flight.AirlineName)}</td>
      <td><span class="route">${escapeHtml(flight.Origin)} → ${escapeHtml(flight.Destination)}</span></td>
      <td>${escapeHtml(flight.FlightDate)}</td>
      <td>${escapeHtml(flight.ScheduledDepartureUTC)}</td>
      <td>${delay === null ? "—" : escapeHtml(`${delay} min`)}</td>
      <td><span class="status ${statusClass}">${status}</span></td>
    </tr>`;
  }).join("");
}

async function searchFlights() {
  hideError();
  $("submit-search").disabled = true;
  $("submit-search").textContent = "Searching…";
  const params = new URLSearchParams();
  for (const field of ["origin", "destination", "airline"]) {
    const value = $(field).value.trim();
    if (value) params.set(field, field === "airline" ? value : value.toUpperCase());
  }
  try {
    const data = await requestJSON(`/api/flights?${params.toString()}`);
    renderSummary(data.summary);
    renderFlights(data.flights, data.summary.TotalFlights);
  } catch (error) {
    showError(error.message);
    $("results-caption").textContent = "Flight retrieval failed";
    $("flight-rows").innerHTML = '<tr><td colspan="7" class="empty-row">Could not load flight records.</td></tr>';
  } finally {
    $("submit-search").disabled = false;
    $("submit-search").innerHTML = 'Search flights <span aria-hidden="true">→</span>';
  }
}

async function initialize() {
  $("search-form").addEventListener("submit", (event) => {
    event.preventDefault();
    searchFlights();
  });
  $("reset-search").addEventListener("click", () => {
    $("search-form").reset();
    searchFlights();
  });
  const connection = $("connection-status");
  try {
    await requestJSON("/api/health");
    connection.lastElementChild.textContent = "Connected to Cloud SQL";
  } catch (error) {
    connection.classList.add("offline");
    connection.lastElementChild.textContent = "Database disconnected";
    showError(error.message);
  }
  const results = await Promise.allSettled([loadOverview(), loadAirlinesAndAirports(), searchFlights()]);
  if (results.some((result) => result.status === "rejected")) {
    showError("Some database information could not be loaded. Verify the proxy and database settings.");
  }
}

document.addEventListener("DOMContentLoaded", initialize);
