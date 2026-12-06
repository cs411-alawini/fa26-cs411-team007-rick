"use strict";

document.addEventListener("DOMContentLoaded", async () => {
  const chart = document.getElementById("map-chart");
  if (!chart) return;

  const status = document.getElementById("map-status");
  const details = document.getElementById("map-details");
  const formatNumber = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
  const format = (value, suffix = "") => value === null ? "Unavailable" : formatNumber.format(value) + suffix;

  function showAirport(airport) {
    const heading = document.createElement("h3");
    heading.textContent = `${airport.code} · ${airport.name}`;
    const stats = document.createElement("dl");
    for (const [label, value] of [
      ["Reliability score", format(airport.score, " / 100")],
      ["Departures", format(airport.flights)],
      ["On-time arrivals", format(airport.on_time, "%")],
      ["Cancellations", format(airport.cancel_rate, "%")],
      ["Average arrival delay", format(airport.avg_delay, " min")],
      ["Bad-weather disruption rate", format(airport.bad_weather_rate, "%")],
      ["Bad-weather departures", format(airport.bad_weather_flights)],
    ]) {
      const term = document.createElement("dt");
      const definition = document.createElement("dd");
      term.textContent = label;
      definition.textContent = value;
      stats.append(term, definition);
    }
    details.replaceChildren(heading, stats);
    if (!airport.weather_in_score) {
      const note = document.createElement("p");
      note.textContent = "Weather is omitted from scores with fewer than 20 qualifying departures or no measured rate.";
      details.append(note);
    }
  }

  function selectAirport(airport) {
    const origin = document.getElementById("origin");
    if (!origin) return;
    origin.value = airport.code;
    origin.focus();
  }

  try {
    const response = await fetch("/api/map/airports");
    const airports = await response.json();
    if (!response.ok) throw new Error(airports.error || "Airport stats are unavailable.");
    if (!window.d3 || !window.topojson) throw new Error("Map libraries could not be loaded.");

    const topology = await d3.json("https://cdn.jsdelivr.net/npm/us-atlas@3.0.1/states-10m.json");
    const states = topojson.feature(topology, topology.objects.states);
    const projection = d3.geoAlbersUsa().fitExtent([[22, 22], [938, 538]], states);
    const plotted = airports.map((airport) => ({
      ...airport, point: projection([airport.lon, airport.lat]),
    })).filter((airport) => airport.point);
    const svg = d3.select(chart);
    svg.append("g").attr("aria-hidden", "true").selectAll("path")
      .data(states.features).join("path")
      .attr("class", "map-state").attr("d", d3.geoPath(projection));

    const radius = d3.scaleSqrt()
      .domain([0, d3.max(plotted, (airport) => airport.flights) || 1])
      .range([6, 17]);
    const scoreClass = (score) => {
      if (score === null) return "map-unrated";
      if (score >= 85) return "map-high";
      return score >= 70 ? "map-mid" : "map-low";
    };
    svg.append("g").selectAll("circle")
      .data(plotted.sort((first, second) => second.flights - first.flights))
      .join("circle")
      .attr("class", (airport) => `map-airport ${scoreClass(airport.score)}`)
      .attr("cx", (airport) => airport.point[0])
      .attr("cy", (airport) => airport.point[1])
      .attr("r", (airport) => radius(airport.flights))
      .attr("tabindex", 0)
      .attr("role", "button")
      .attr("aria-label", (airport) => `${airport.code}, ${airport.name}. Use as search origin.`)
      .on("pointerenter focus", (event, airport) => showAirport(airport))
      .on("click", (event, airport) => selectAirport(airport))
      .on("keydown", (event, airport) => {
        if (event.key !== "Enter" && event.key !== " ") return;
        event.preventDefault();
        selectAirport(airport);
      });

    const sample = response.headers.get("X-Map-Sample-Data") === "1";
    status.textContent = plotted.length
      ? `${sample ? "Sample data · " : ""}${plotted.length} airports`
      : "No airports with plottable coordinates.";
  } catch (error) {
    status.textContent = error.message || "Unable to load the airport map.";
    chart.setAttribute("hidden", "");
    details.hidden = true;
  }
});
