<script setup>
import { ref, watch, onMounted, onBeforeUnmount } from "vue";
import L from "leaflet";

const props = defineProps({
  result: { type: Object, default: null },
});

const mapEl = ref(null);
let map = null;
let overlayGroup = null;

function drawRoute(data) {
  if (!map || !overlayGroup || !data) return;
  overlayGroup.clearLayers();

  const { crash, routing } = data;
  const rec = routing.recommended;
  const skipped = routing.nearest_skipped;
  const boundsPoints = [[crash.lat, crash.lon], [rec.lat, rec.lon]];

  // Crash Pin
  L.circleMarker([crash.lat, crash.lon], {
    radius: 9,
    fillColor: "#ef4444",
    color: "#ffffff",
    weight: 2.5,
    fillOpacity: 1,
  })
    .bindPopup(`<b>Crash SOS Location</b><br/>GPS: ${crash.lat.toFixed(4)}, ${crash.lon.toFixed(4)}`)
    .addTo(overlayGroup);

  // Skipped Under-Equipped Clinic (Red Dashed Line + X Marker)
  if (skipped) {
    boundsPoints.push([skipped.lat, skipped.lon]);
    L.polyline(skipped.polyline, {
      color: "#f43f5e",
      weight: 3,
      dashArray: "6, 8",
      opacity: 0.75,
    }).addTo(overlayGroup);

    L.circleMarker([skipped.lat, skipped.lon], {
      radius: 8,
      fillColor: "#be123c",
      color: "#fecdd3",
      weight: 2,
      fillOpacity: 0.9,
    })
      .bindPopup(
        `<b>SKIPPED: ${skipped.name}</b><br/>` +
        `Drive: ${skipped.drive_time_min} min (+${skipped.capability_penalty_min}m transfer penalty)<br/>` +
        `<span style="color:#fda4af;">Missing: ${skipped.missing_capabilities.join(", ")}</span>`
      )
      .addTo(overlayGroup);
  }

  // Selected Definitive Care Route (Emerald Solid Line)
  L.polyline(rec.polyline, {
    color: "#10b981",
    weight: 5,
    opacity: 0.92,
  }).addTo(overlayGroup);

  L.circleMarker([rec.lat, rec.lon], {
    radius: 10,
    fillColor: "#10b981",
    color: "#ecfdf5",
    weight: 2.5,
    fillOpacity: 1,
  })
    .bindPopup(
      `<b>RANK #1: ${rec.name}</b><br/>` +
      `Drive ETA: ${rec.drive_time_min} min (${rec.distance_km} km)<br/>` +
      `Effective Time: ${rec.effective_time_min} min (${rec.type})`
    )
    .addTo(overlayGroup)
    .openPopup();

  map.fitBounds(L.latLngBounds(boundsPoints), { padding: [35, 35] });
}

onMounted(() => {
  map = L.map(mapEl.value, { zoomControl: false }).setView([20.25, 85.76], 11);
  L.control.zoom({ position: "bottomright" }).addTo(map);
  L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
    attribution: "&copy; OpenStreetMap &copy; CARTO",
    maxZoom: 19,
  }).addTo(map);
  overlayGroup = L.layerGroup().addTo(map);
  if (props.result) drawRoute(props.result);
});

watch(() => props.result, (val) => drawRoute(val));

onBeforeUnmount(() => {
  if (map) map.remove();
});
</script>

<template>
  <div class="relative w-full h-64 rounded-xl overflow-hidden border border-slate-700 bg-slate-950">
    <div ref="mapEl" class="w-full h-full z-10"></div>
    <div v-if="result" class="absolute bottom-2 left-2 z-20 bg-slate-950/90 border border-slate-700 rounded-lg px-2.5 py-1 text-[10px] text-slate-300 flex items-center gap-3">
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full bg-emerald-400"></span>Definitive Trauma Route</span>
      <span v-if="result.routing.nearest_skipped" class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full bg-rose-500"></span>Skipped Clinic (No CT/ICU)</span>
    </div>
  </div>
</template>