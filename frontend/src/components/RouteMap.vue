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

  // Crash Pin with outer radar ring
  L.circleMarker([crash.lat, crash.lon], {
    radius: 16,
    fillColor: "#f43f5e",
    color: "#f43f5e",
    weight: 1,
    fillOpacity: 0.18,
  }).addTo(overlayGroup);

  L.circleMarker([crash.lat, crash.lon], {
    radius: 7,
    fillColor: "#f43f5e",
    color: "#ffffff",
    weight: 2.5,
    fillOpacity: 1,
  })
    .bindPopup(`<b>Crash SOS Point</b><br/><span style="color:#94a3b8;">${crash.lat.toFixed(4)}, ${crash.lon.toFixed(4)}</span>`)
    .addTo(overlayGroup);

  // Skipped Under-Equipped Clinic (Dashed Rose Line)
  if (skipped) {
    boundsPoints.push([skipped.lat, skipped.lon]);
    L.polyline(skipped.polyline, {
      color: "#fb7185",
      weight: 2.5,
      dashArray: "6, 8",
      opacity: 0.72,
    }).addTo(overlayGroup);

    L.circleMarker([skipped.lat, skipped.lon], {
      radius: 7.5,
      fillColor: "#be123c",
      color: "#fecdd3",
      weight: 2,
      fillOpacity: 0.92,
    })
      .bindPopup(
        `<b style="color:#fda4af;">SKIPPED · ${skipped.name}</b><br/>` +
        `Drive: <b>${skipped.drive_time_min} min</b> (+${skipped.capability_penalty_min}m transfer penalty)<br/>` +
        `<span style="color:#fb7185;">Lacks: ${skipped.missing_capabilities.join(", ")}</span>`
      )
      .addTo(overlayGroup);
  }

  // Luminous Definitive Care Route (Glow Underlay + Crisp Top Polyline)
  L.polyline(rec.polyline, {
    color: "#10b981",
    weight: 10,
    opacity: 0.22,
  }).addTo(overlayGroup);

  L.polyline(rec.polyline, {
    color: "#34d399",
    weight: 4,
    opacity: 0.95,
  }).addTo(overlayGroup);

  L.circleMarker([rec.lat, rec.lon], {
    radius: 9,
    fillColor: "#10b981",
    color: "#ecfdf5",
    weight: 2.5,
    fillOpacity: 1,
  })
    .bindPopup(
      `<b style="color:#34d399;">RANK #1 · ${rec.name}</b><br/>` +
      `Drive ETA: <b>${rec.drive_time_min} min</b> (${rec.distance_km} km)<br/>` +
      `Effective Care Time: <b>${rec.effective_time_min} min</b>`
    )
    .addTo(overlayGroup)
    .openPopup();

  map.fitBounds(L.latLngBounds(boundsPoints), { padding: [38, 38] });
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
  <div class="relative w-full h-60 rounded-2xl overflow-hidden border border-white/[0.1] bg-[#070b14] shadow-inner">
    <div ref="mapEl" class="w-full h-full z-10"></div>

    <!-- Floating Top-Left Source Pill -->
    <div
      v-if="result"
      class="absolute top-2.5 left-2.5 z-20 px-2.5 py-1 rounded-full bg-[#090d18]/85 backdrop-blur-md border border-white/[0.1] text-[10px] font-medium text-slate-300 flex items-center gap-1.5"
    >
      <span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
      {{ result.routing.recommended.routing_source }}
    </div>

    <!-- Floating Bottom-Left Legend -->
    <div
      v-if="result"
      class="absolute bottom-2.5 left-2.5 z-20 bg-[#090d18]/85 backdrop-blur-md border border-white/[0.1] rounded-xl px-3 py-1.5 text-[10px] text-slate-300 flex items-center gap-3"
    >
      <span class="flex items-center gap-1.5">
        <span class="w-2.5 h-2.5 rounded-full bg-emerald-400 shadow-[0_0_8px_#34d399]"></span>
        Definitive Trauma Route
      </span>
      <span v-if="result.routing.nearest_skipped" class="flex items-center gap-1.5">
        <span class="w-2.5 h-2.5 rounded-full bg-rose-500"></span>
        Skipped Clinic
      </span>
    </div>
  </div>
</template>