<script setup>
import { ref, watch, onMounted, onBeforeUnmount } from "vue";
import L from "leaflet";

const props = defineProps({
  result: { type: Object, default: null },
  isDark: { type: Boolean, default: false },
});

const mapEl = ref(null);
let map = null;
let tileLayer = null;
let overlayGroup = null;

const TILES = {
  light: "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
  dark: "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
};

function drawRoute(data) {
  if (!map || !overlayGroup || !data) return;
  overlayGroup.clearLayers();

  const { crash, routing } = data;
  const rec = routing.recommended;
  const skipped = routing.nearest_skipped;
  const boundsPoints = [[crash.lat, crash.lon], [rec.lat, rec.lon]];

  // Crash Pin
  L.circleMarker([crash.lat, crash.lon], {
    radius: 7,
    fillColor: "#dc2626",
    color: "#ffffff",
    weight: 2.5,
    fillOpacity: 1,
  })
    .bindPopup(`<b>Crash Location</b><br/>${crash.lat.toFixed(4)}, ${crash.lon.toFixed(4)}`)
    .addTo(overlayGroup);

  // Skipped Clinic (Dashed Red Line)
  if (skipped) {
    boundsPoints.push([skipped.lat, skipped.lon]);
    L.polyline(skipped.polyline, {
      color: "#dc2626",
      weight: 2.5,
      dashArray: "6, 8",
      opacity: 0.75,
    }).addTo(overlayGroup);

    L.circleMarker([skipped.lat, skipped.lon], {
      radius: 7,
      fillColor: "#fef2f2",
      color: "#dc2626",
      weight: 2.5,
      fillOpacity: 1,
    })
      .bindPopup(
        `<b style="color:#dc2626;">Skipped: ${skipped.name}</b><br/>` +
        `Drive: ${skipped.drive_time_min} min (+${skipped.capability_penalty_min}m transfer penalty)<br/>` +
        `Missing: ${skipped.missing_capabilities.join(", ")}`
      )
      .addTo(overlayGroup);
  }

  // Selected Trauma Centre Route (Clean Emerald Line)
  L.polyline(rec.polyline, {
    color: "#059669",
    weight: 4.5,
    opacity: 0.92,
  }).addTo(overlayGroup);

  L.circleMarker([rec.lat, rec.lon], {
    radius: 8,
    fillColor: "#059669",
    color: "#ffffff",
    weight: 2.5,
    fillOpacity: 1,
  })
    .bindPopup(
      `<b style="color:#059669;">Recommended: ${rec.name}</b><br/>` +
      `ETA: ${rec.drive_time_min} min (${rec.distance_km} km)<br/>` +
      `Effective Time: ${rec.effective_time_min} min`
    )
    .addTo(overlayGroup)
    .openPopup();

  map.fitBounds(L.latLngBounds(boundsPoints), { padding: [36, 36] });
}

onMounted(() => {
  map = L.map(mapEl.value, { zoomControl: false }).setView([20.25, 85.76], 11);
  L.control.zoom({ position: "bottomright" }).addTo(map);
  tileLayer = L.tileLayer(props.isDark ? TILES.dark : TILES.light, {
    attribution: "&copy; OpenStreetMap &copy; CARTO",
    maxZoom: 19,
  }).addTo(map);
  overlayGroup = L.layerGroup().addTo(map);
  if (props.result) drawRoute(props.result);
});

watch(() => props.result, (val) => drawRoute(val));

watch(
  () => props.isDark,
  (dark) => {
    if (tileLayer) tileLayer.setUrl(dark ? TILES.dark : TILES.light);
  }
);

onBeforeUnmount(() => {
  if (map) map.remove();
});
</script>

<template>
  <div class="relative w-full h-56 rounded-lg overflow-hidden border border-zinc-200 dark:border-zinc-800 bg-zinc-100 dark:bg-zinc-900">
    <div ref="mapEl" class="w-full h-full z-10"></div>

    <div
      v-if="result"
      class="absolute bottom-2 left-2 z-20 rounded-md border border-zinc-200 dark:border-zinc-800 bg-white/95 dark:bg-zinc-950/95 px-2.5 py-1 text-[11px] font-medium text-zinc-700 dark:text-zinc-300 shadow-sm flex items-center gap-3"
    >
      <span class="flex items-center gap-1.5">
        <span class="w-2 h-2 rounded-full bg-emerald-600"></span>
        Trauma Route
      </span>
      <span v-if="result.routing.nearest_skipped" class="flex items-center gap-1.5">
        <span class="w-2 h-2 rounded-full bg-red-600"></span>
        Skipped Clinic
      </span>
    </div>
  </div>
</template>