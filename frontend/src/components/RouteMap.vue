<script setup>
import { ref, watch, nextTick, onMounted, onBeforeUnmount } from "vue";
import L from "leaflet";

const props = defineProps({
  result: { type: Object, default: null },
  isDark: { type: Boolean, default: false },
  focusedHospitalId: { type: String, default: null },
});

const mapEl = ref(null);
const isExpanded = ref(false);

let map = null;
let overlayGroup = null;
let currentBounds = null;
const markersById = new Map();

function shortName(name) {
  if (!name) return "";
  return name
    .replace(/Trauma Centre|Medical College & Hospital|Community Health Centre \(CHC\)|Rural Primary Health Centre|District Headquarters Hospital/gi, "")
    .replace(/,.*$/, "")
    .trim()
    .slice(0, 22);
}

function drawRoute(data) {
  if (!map || !overlayGroup || !data) return;
  overlayGroup.clearLayers();
  markersById.clear();

  const { crash, routing } = data;
  const rec = routing.recommended;
  const skipped = routing.nearest_skipped;
  const candidates = routing.candidates || [];
  const boundsPoints = [[crash.lat, crash.lon], [rec.lat, rec.lon]];

  // 1. Other nearby hospitals in corridor (subtle slate pins)
  candidates.forEach((h) => {
    if (h.id === rec.id || (skipped && h.id === skipped.id)) return;
    const isCapable = (h.missing_capabilities || []).length === 0;
    const m = L.circleMarker([h.lat, h.lon], {
      radius: 6,
      fillColor: isCapable ? "#3b82f6" : "#94a3b8",
      color: "#ffffff",
      weight: 2,
      fillOpacity: 0.9,
    })
      .bindPopup(
        `<b>${h.name}</b><br/>` +
        `Drive: <b>${h.drive_time_min} min</b> (${h.distance_km} km)<br/>` +
        (isCapable
          ? `<span style="color:#059669;font-weight:600;">Capable Backup · Load: ${h.load_status}</span>`
          : `<span style="color:#dc2626;font-weight:600;">Missing: ${h.missing_capabilities.join(", ")} (+60m)</span>`)
      )
      .addTo(overlayGroup);
    markersById.set(h.id, { marker: m, lat: h.lat, lon: h.lon });
  });

  // 2. Skipped Closest Under-Equipped Clinic (Dashed Red Line + Clear Label)
  if (skipped) {
    boundsPoints.push([skipped.lat, skipped.lon]);
    L.polyline(skipped.polyline, {
      color: "#dc2626",
      weight: 3.5,
      dashArray: "7, 7",
      opacity: 0.85,
    }).addTo(overlayGroup);

    const skipMarker = L.circleMarker([skipped.lat, skipped.lon], {
      radius: 8,
      fillColor: "#fee2e2",
      color: "#dc2626",
      weight: 3,
      fillOpacity: 1,
    })
      .bindTooltip(
        `✕ Skipped: ${shortName(skipped.name)} (${skipped.drive_time_min}m · No CT/ICU)`,
        { permanent: true, direction: "bottom", offset: [0, 8], className: "gr-pill gr-pill-skip" }
      )
      .bindPopup(
        `<b style="color:#dc2626;">SKIPPED: ${skipped.name}</b><br/>` +
        `Drive: <b>${skipped.drive_time_min} min</b> (+${skipped.capability_penalty_min}m transfer penalty)<br/>` +
        `Missing: <b>${skipped.missing_capabilities.join(", ")}</b>`
      )
      .addTo(overlayGroup);

    markersById.set(skipped.id, { marker: skipMarker, lat: skipped.lat, lon: skipped.lon });
  }

  // 3. Recommended Definitive Care Route (Glow + Crisp Emerald Line)
  L.polyline(rec.polyline, {
    color: "#10b981",
    weight: 10,
    opacity: 0.25,
  }).addTo(overlayGroup);

  L.polyline(rec.polyline, {
    color: "#059669",
    weight: 4.5,
    opacity: 0.96,
  }).addTo(overlayGroup);

  const recMarker = L.circleMarker([rec.lat, rec.lon], {
    radius: 9,
    fillColor: "#059669",
    color: "#ffffff",
    weight: 3,
    fillOpacity: 1,
  })
    .bindTooltip(
      `★ ${shortName(rec.name)} · ${rec.drive_time_min}m`,
      { permanent: true, direction: "top", offset: [0, -10], className: "gr-pill gr-pill-rec" }
    )
    .bindPopup(
      `<b style="color:#059669;">RECOMMENDED: ${rec.name}</b><br/>` +
      `Drive ETA: <b>${rec.drive_time_min} min</b> (${rec.distance_km} km)<br/>` +
      `Effective Care Time: <b>${rec.effective_time_min} min</b>`
    )
    .addTo(overlayGroup);

  markersById.set(rec.id, { marker: recMarker, lat: rec.lat, lon: rec.lon });

  // 4. Crash SOS Location (Pulse halo + red pin + label)
  L.circleMarker([crash.lat, crash.lon], {
    radius: 15,
    fillColor: "#ef4444",
    color: "#ef4444",
    weight: 1,
    fillOpacity: 0.2,
  }).addTo(overlayGroup);

  L.circleMarker([crash.lat, crash.lon], {
    radius: 7,
    fillColor: "#dc2626",
    color: "#ffffff",
    weight: 2.5,
    fillOpacity: 1,
  })
    .bindTooltip("Crash SOS", {
      permanent: true,
      direction: "left",
      offset: [-10, 0],
      className: "gr-pill gr-pill-crash",
    })
    .bindPopup(`<b>Crash SOS Point</b><br/>GPS: ${crash.lat.toFixed(4)}, ${crash.lon.toFixed(4)}`)
    .addTo(overlayGroup);

  currentBounds = L.latLngBounds(boundsPoints);
  fitRoute();
}

function fitRoute() {
  if (!map || !currentBounds) return;
  map.fitBounds(currentBounds, { padding: [55, 55], maxZoom: 13 });
}

async function toggleExpand() {
  isExpanded.value = !isExpanded.value;
  await nextTick();
  setTimeout(() => {
    if (map) {
      map.invalidateSize();
      fitRoute();
    }
  }, 120);
}

onMounted(() => {
  map = L.map(mapEl.value, { zoomControl: false }).setView([20.25, 85.76], 11);
  L.control.zoom({ position: "bottomright" }).addTo(map);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 19,
  }).addTo(map);
  overlayGroup = L.layerGroup().addTo(map);
  if (props.result) drawRoute(props.result);
});

watch(() => props.result, (val) => drawRoute(val));

watch(
  () => props.focusedHospitalId,
  (id) => {
    if (!id || !map) return;
    const entry = markersById.get(id);
    if (entry) {
      map.flyTo([entry.lat, entry.lon], 13, { duration: 0.55 });
      entry.marker.openPopup();
    }
  }
);

onBeforeUnmount(() => {
  if (map) map.remove();
});
</script>

<template>
  <!-- Backdrop when fullscreen expanded -->
  <div
    v-if="isExpanded"
    @click="toggleExpand"
    class="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm"
  ></div>

  <div
    :class="isExpanded
      ? 'fixed inset-3 sm:inset-6 z-50 h-auto shadow-2xl'
      : 'relative w-full h-[310px] sm:h-[340px]'"
    class="rounded-xl overflow-hidden border border-zinc-200 dark:border-zinc-800 bg-zinc-100 dark:bg-zinc-900 transition-all"
  >
    <div ref="mapEl" class="w-full h-full z-10"></div>

    <!-- Top-Right Map Controls: Recenter + Fullscreen Expand -->
    <div class="absolute top-2.5 right-2.5 z-20 flex items-center gap-1.5">
      <button
        @click="fitRoute"
        title="Fit full route"
        class="h-8 px-2.5 rounded-lg border border-zinc-200 dark:border-zinc-700 bg-white/95 dark:bg-zinc-950/95 hover:bg-zinc-100 dark:hover:bg-zinc-900 text-[11px] font-semibold text-zinc-800 dark:text-zinc-200 shadow-sm transition-colors"
      >
        Recenter
      </button>
      <button
        @click="toggleExpand"
        class="h-8 px-2.5 rounded-lg border border-zinc-200 dark:border-zinc-700 bg-zinc-900 dark:bg-zinc-100 text-white dark:text-zinc-950 hover:opacity-90 text-[11px] font-semibold shadow-sm transition-opacity"
      >
        {{ isExpanded ? "✕ Close Full Map" : "⤢ Full Map" }}
      </button>
    </div>

    <!-- Clean Bottom-Left Legend -->
    <div
      v-if="result"
      class="absolute bottom-2.5 left-2.5 z-20 rounded-lg border border-zinc-200 dark:border-zinc-700 bg-white/95 dark:bg-zinc-950/95 px-2.5 py-1.5 text-[11px] font-medium text-zinc-700 dark:text-zinc-300 shadow-sm flex flex-wrap items-center gap-x-3 gap-y-1"
    >
      <span class="flex items-center gap-1.5">
        <span class="w-2.5 h-2.5 rounded-full bg-emerald-600"></span>
        Best Trauma Route
      </span>
      <span v-if="result.routing.nearest_skipped" class="flex items-center gap-1.5">
        <span class="w-2.5 h-2.5 rounded-full bg-red-600"></span>
        Skipped Clinic
      </span>
      <span class="flex items-center gap-1.5">
        <span class="w-2.5 h-2.5 rounded-full bg-blue-500"></span>
        Backup Trauma
      </span>
    </div>
  </div>
</template>

<style>
.gr-pill {
  border-radius: 999px !important;
  padding: 3px 9px !important;
  font-size: 11px !important;
  font-weight: 700 !important;
  letter-spacing: -0.01em;
  box-shadow: 0 3px 10px rgba(0, 0, 0, 0.16) !important;
  border-width: 1.5px !important;
  white-space: nowrap;
}
.gr-pill::before {
  display: none !important;
}
.gr-pill-rec {
  background: #059669 !important;
  color: #ffffff !important;
  border-color: #ffffff !important;
}
.gr-pill-skip {
  background: #ffffff !important;
  color: #dc2626 !important;
  border-color: #dc2626 !important;
}
.gr-pill-crash {
  background: #18181b !important;
  color: #ffffff !important;
  border-color: #ffffff !important;
}
</style>