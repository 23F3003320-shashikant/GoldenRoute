<script setup>
import { ref, watch } from "vue";
import RouteMap from "./RouteMap.vue";
import { computeTriageRoute, dispatchEmergency } from "../services/api";

const props = defineProps({
  presets: { type: Array, required: true },
  loadVersion: { type: Number, default: 0 },
  acknowledgedIds: { type: Array, default: () => [] },
  isDark: { type: Boolean, default: false },
});

const selectedPresetId = ref("nh16_pitapalli");
const crashLat = ref(20.1950);
const crashLon = ref(85.7020);
const gpsStatus = ref("NH-16 Rural Corridor Preset");

const unconscious = ref(false);
const heavyBleeding = ref(true);
const headNeckChest = ref(true);
const breathingTrouble = ref(false);
const deepWoundOrFracture = ref(false);
const skippedInPanic = ref(false);

const activeSubTab = ref("map"); // 'map' | 'firstaid' | 'legal'
const loading = ref(false);
const dispatching = ref(false);
const voiceListening = ref(false);
const voiceTranscript = ref("");
const routeResult = ref(null);
const lastDispatchedId = ref(null);

function applyPreset() {
  const found = props.presets.find((p) => p.id === selectedPresetId.value);
  if (found) {
    crashLat.value = found.lat;
    crashLon.value = found.lon;
    gpsStatus.value = found.label;
    runRouting();
  }
}

function captureLiveGps() {
  if (!navigator.geolocation) {
    gpsStatus.value = "Geolocation unavailable; using preset coordinates.";
    return;
  }
  gpsStatus.value = "Detecting device GPS...";
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      crashLat.value = Number(pos.coords.latitude.toFixed(5));
      crashLon.value = Number(pos.coords.longitude.toFixed(5));
      gpsStatus.value = `Live GPS (${crashLat.value}, ${crashLon.value})`;
      runRouting();
    },
    () => {
      gpsStatus.value = "GPS denied; using NH-16 corridor preset.";
    },
    { timeout: 6000 }
  );
}

function startVoiceTriage() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    window.alert("Voice input works in Chrome or Edge. You can tap the checkboxes directly.");
    return;
  }
  const rec = new SpeechRec();
  rec.lang = "en-IN";
  rec.interimResults = false;
  voiceListening.value = true;
  voiceTranscript.value = "Listening... say head injury, bleeding, unconscious, or breathing.";

  rec.onresult = (event) => {
    const text = event.results[0][0].transcript.toLowerCase();
    voiceTranscript.value = `Heard: "${text}"`;
    skippedInPanic.value = false;
    if (/(unconscious|behosh|not responding|faint)/.test(text)) unconscious.value = true;
    if (/(bleed|blood|khoon)/.test(text)) heavyBleeding.value = true;
    if (/(head|neck|chest|sir|sar|gardan)/.test(text)) headNeckChest.value = true;
    if (/(breath|saans|chok)/.test(text)) breathingTrouble.value = true;
    if (/(fracture|broken|haddi|wound)/.test(text)) deepWoundOrFracture.value = true;
    runRouting();
  };
  rec.onend = () => {
    voiceListening.value = false;
  };
  rec.start();
}

function triggerPanicSkip() {
  unconscious.value = false;
  heavyBleeding.value = false;
  headNeckChest.value = false;
  breathingTrouble.value = false;
  deepWoundOrFracture.value = false;
  skippedInPanic.value = true;
  runRouting();
}

function toggleSymptom(key) {
  skippedInPanic.value = false;
  if (key === "unconscious") unconscious.value = !unconscious.value;
  if (key === "bleeding") heavyBleeding.value = !heavyBleeding.value;
  if (key === "head") headNeckChest.value = !headNeckChest.value;
  if (key === "breathing") breathingTrouble.value = !breathingTrouble.value;
  if (key === "fracture") deepWoundOrFracture.value = !deepWoundOrFracture.value;
  runRouting();
}

function buildPayload() {
  return {
    lat: Number(crashLat.value),
    lon: Number(crashLon.value),
    unconscious: unconscious.value,
    heavy_bleeding: heavyBleeding.value,
    head_neck_chest: headNeckChest.value,
    breathing_trouble: breathingTrouble.value,
    deep_wound_or_fracture: deepWoundOrFracture.value,
    skipped_in_panic: skippedInPanic.value,
  };
}

async function runRouting() {
  loading.value = true;
  try {
    routeResult.value = await computeTriageRoute(buildPayload());
  } catch (err) {
    console.error(err);
  } finally {
    loading.value = false;
  }
}

async function sendPreArrivalAlert() {
  dispatching.value = true;
  try {
    const res = await dispatchEmergency({
      ...buildPayload(),
      caller_note: `NH-16 Responder (${gpsStatus.value})`,
    });
    routeResult.value = res;
    lastDispatchedId.value = res.dispatch.dispatch_id;
  } catch (err) {
    window.alert("Dispatch failed: " + err.message);
  } finally {
    dispatching.value = false;
  }
}

watch(
  () => props.presets,
  (list) => {
    if (list.length && !routeResult.value) runRouting();
  },
  { immediate: true }
);

watch(
  () => props.loadVersion,
  () => {
    if (routeResult.value) runRouting();
  }
);
</script>

<template>
  <section class="h-full flex flex-col rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 shadow-sm overflow-hidden">
    <!-- Card Header -->
    <div class="px-5 py-3.5 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-3 shrink-0">
      <div>
        <h2 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
          Crash Triage &amp; Routing
        </h2>
        <p class="text-xs text-zinc-500 dark:text-zinc-400">
          Select injuries to route straight to a capable trauma centre.
        </p>
      </div>
      <button
        @click="captureLiveGps"
        class="inline-flex items-center gap-1.5 h-8 px-3 rounded-md border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-100 dark:hover:bg-zinc-900 text-xs font-medium text-zinc-900 dark:text-zinc-100 transition-colors shrink-0"
      >
        <svg class="w-3.5 h-3.5 text-zinc-500" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a2 2 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
          <circle cx="12" cy="11" r="3" />
        </svg>
        Use GPS
      </button>
    </div>

    <!-- Scrollable Body -->
    <div class="flex-1 overflow-y-auto p-5 space-y-5">
      <!-- Step 1: Crash Location -->
      <div class="space-y-1.5">
        <div class="flex items-center justify-between">
          <label class="text-xs font-medium text-zinc-900 dark:text-zinc-100">
            1. Crash Location
          </label>
          <span class="font-mono text-[11px] text-zinc-500 dark:text-zinc-400">
            {{ crashLat.toFixed(4) }}, {{ crashLon.toFixed(4) }}
          </span>
        </div>
        <select
          v-model="selectedPresetId"
          @change="applyPreset"
          class="flex h-9 w-full rounded-md border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 px-3 py-1 text-xs text-zinc-900 dark:text-zinc-100 shadow-sm focus:outline-none focus:ring-2 focus:ring-zinc-950 dark:focus:ring-zinc-300"
        >
          <option v-for="p in presets" :key="p.id" :value="p.id">{{ p.label }}</option>
        </select>
      </div>

      <!-- Step 2: Simple 4-Check Injury Triage -->
      <div class="space-y-2.5">
        <div class="flex items-center justify-between gap-2">
          <span class="text-xs font-medium text-zinc-900 dark:text-zinc-100">
            2. Victim Condition (Tap all that apply)
          </span>
          <div class="flex items-center gap-1.5">
            <button
              @click="startVoiceTriage"
              :class="voiceListening ? 'bg-red-600 text-white border-red-600' : 'bg-white dark:bg-zinc-950 text-zinc-700 dark:text-zinc-300 border-zinc-200 dark:border-zinc-800 hover:bg-zinc-100 dark:hover:bg-zinc-900'"
              class="inline-flex items-center gap-1 h-7 px-2.5 rounded-md border text-[11px] font-medium transition-colors"
            >
              {{ voiceListening ? "Listening..." : "Voice" }}
            </button>
            <button
              @click="triggerPanicSkip"
              :class="skippedInPanic ? 'bg-zinc-900 dark:bg-zinc-100 text-white dark:text-zinc-950 border-zinc-900' : 'bg-white dark:bg-zinc-950 text-zinc-700 dark:text-zinc-300 border-zinc-200 dark:border-zinc-800 hover:bg-zinc-100 dark:hover:bg-zinc-900'"
              class="inline-flex items-center h-7 px-2.5 rounded-md border text-[11px] font-medium transition-colors"
            >
              Not Sure (Skip)
            </button>
          </div>
        </div>

        <p
          v-if="voiceTranscript"
          class="text-xs text-zinc-700 dark:text-zinc-300 bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-md px-3 py-1.5"
        >
          {{ voiceTranscript }}
        </p>

        <div class="grid grid-cols-2 gap-2">
          <!-- Item 1 -->
          <button
            @click="toggleSymptom('unconscious')"
            :class="unconscious
              ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 dark:border-red-500'
              : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
            class="flex items-start gap-2.5 rounded-lg border p-3 text-left transition-colors"
          >
            <span
              :class="unconscious ? 'bg-red-600 border-red-600 text-white' : 'border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-950'"
              class="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border text-[10px]"
            >
              <svg v-if="unconscious" class="h-3 w-3" fill="none" stroke="currentColor" stroke-width="3" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </span>
            <div>
              <div class="text-xs font-medium text-zinc-950 dark:text-zinc-50">Unconscious</div>
              <div class="text-[11px] text-zinc-500 dark:text-zinc-400">Hosh mein nahi hai</div>
            </div>
          </button>

          <!-- Item 2 -->
          <button
            @click="toggleSymptom('bleeding')"
            :class="heavyBleeding
              ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 dark:border-red-500'
              : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
            class="flex items-start gap-2.5 rounded-lg border p-3 text-left transition-colors"
          >
            <span
              :class="heavyBleeding ? 'bg-red-600 border-red-600 text-white' : 'border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-950'"
              class="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border text-[10px]"
            >
              <svg v-if="heavyBleeding" class="h-3 w-3" fill="none" stroke="currentColor" stroke-width="3" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </span>
            <div>
              <div class="text-xs font-medium text-zinc-950 dark:text-zinc-50">Heavy Bleeding</div>
              <div class="text-[11px] text-zinc-500 dark:text-zinc-400">Uncontrolled blood loss</div>
            </div>
          </button>

          <!-- Item 3 -->
          <button
            @click="toggleSymptom('head')"
            :class="headNeckChest
              ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 dark:border-red-500'
              : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
            class="flex items-start gap-2.5 rounded-lg border p-3 text-left transition-colors"
          >
            <span
              :class="headNeckChest ? 'bg-red-600 border-red-600 text-white' : 'border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-950'"
              class="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border text-[10px]"
            >
              <svg v-if="headNeckChest" class="h-3 w-3" fill="none" stroke="currentColor" stroke-width="3" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </span>
            <div>
              <div class="text-xs font-medium text-zinc-950 dark:text-zinc-50">Head / Neck / Chest</div>
              <div class="text-[11px] text-zinc-500 dark:text-zinc-400">Sir, gardan ya seene mein</div>
            </div>
          </button>

          <!-- Item 4 -->
          <button
            @click="toggleSymptom('breathing')"
            :class="breathingTrouble
              ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 dark:border-red-500'
              : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
            class="flex items-start gap-2.5 rounded-lg border p-3 text-left transition-colors"
          >
            <span
              :class="breathingTrouble ? 'bg-red-600 border-red-600 text-white' : 'border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-950'"
              class="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border text-[10px]"
            >
              <svg v-if="breathingTrouble" class="h-3 w-3" fill="none" stroke="currentColor" stroke-width="3" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </span>
            <div>
              <div class="text-xs font-medium text-zinc-950 dark:text-zinc-50">Breathing Trouble</div>
              <div class="text-[11px] text-zinc-500 dark:text-zinc-400">Saans mein takleef</div>
            </div>
          </button>
        </div>

        <!-- Secondary Fracture Check -->
        <button
          @click="toggleSymptom('fracture')"
          :class="deepWoundOrFracture ? 'border-amber-500 bg-amber-50/60 dark:bg-amber-950/30' : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
          class="w-full flex items-center justify-between rounded-lg border px-3 py-2 text-xs transition-colors"
        >
          <span class="font-medium text-zinc-900 dark:text-zinc-100">
            Conscious with Deep Wound / Fracture
            <span class="text-zinc-500 dark:text-zinc-400 font-normal">(Amber Tier)</span>
          </span>
          <span
            :class="deepWoundOrFracture ? 'bg-amber-500 text-white' : 'bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400'"
            class="rounded px-2 py-0.5 text-[10px] font-semibold"
          >
            {{ deepWoundOrFracture ? "YES" : "NO" }}
          </span>
        </button>
      </div>

      <!-- Step 3: Clean Recommendation Card & Actions -->
      <div v-if="routeResult" class="space-y-4 pt-1 border-t border-zinc-200 dark:border-zinc-800">
        <!-- Recommended Hospital Card -->
        <div class="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50/70 dark:bg-zinc-900/50 p-4 space-y-3">
          <div class="flex items-start justify-between gap-3">
            <div class="space-y-1 min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <span
                  :class="{
                    'bg-red-600 text-white': routeResult.triage.tier === 'RED',
                    'bg-amber-500 text-white': routeResult.triage.tier === 'AMBER',
                    'bg-emerald-600 text-white': routeResult.triage.tier === 'GREEN',
                  }"
                  class="inline-flex items-center rounded-md px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide"
                >
                  {{ routeResult.triage.tier }} Priority
                </span>
                <span class="text-[11px] font-medium text-zinc-500 dark:text-zinc-400">
                  {{ routeResult.routing.recommended.type }}
                </span>
              </div>
              <h3 class="text-base font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                {{ routeResult.routing.recommended.name }}
              </h3>
              <p class="text-xs text-zinc-500 dark:text-zinc-400 font-mono">
                Effective: {{ routeResult.routing.recommended.effective_time_min }} min
                ({{ routeResult.routing.recommended.drive_time_min }}m drive + {{ routeResult.routing.recommended.load_buffer_min }}m load)
              </p>
            </div>

            <div class="text-right shrink-0">
              <div class="text-2xl font-bold tracking-tight text-emerald-600 dark:text-emerald-400 font-mono leading-none">
                {{ routeResult.routing.recommended.drive_time_min }}m
              </div>
              <div class="text-[11px] text-zinc-500 dark:text-zinc-400 mt-1">
                {{ routeResult.routing.recommended.distance_km }} km
              </div>
            </div>
          </div>

          <!-- Skipped Clinic Alert Box -->
          <div
            v-if="routeResult.routing.nearest_skipped"
            class="rounded-md border border-emerald-200 dark:border-emerald-900/60 bg-emerald-50/70 dark:bg-emerald-950/30 px-3 py-2 text-xs text-emerald-950 dark:text-emerald-200 flex items-start justify-between gap-3"
          >
            <div>
              <span class="font-semibold">Hospital Ping-Pong Avoided:</span>
              Skipped closer <b>{{ routeResult.routing.nearest_skipped.name }}</b>
              ({{ routeResult.routing.nearest_skipped.drive_time_min }}m) — lacks
              {{ routeResult.routing.nearest_skipped.missing_capabilities.join(", ") }}.
            </div>
            <span class="font-mono font-semibold text-emerald-700 dark:text-emerald-300 shrink-0">
              ~{{ routeResult.routing.transfer_saved_min }}m saved
            </span>
          </div>

          <!-- Primary & Secondary Actions -->
          <div class="flex flex-col sm:flex-row gap-2 pt-1">
            <button
              @click="sendPreArrivalAlert"
              :disabled="dispatching"
              class="flex-1 inline-flex items-center justify-center h-10 px-4 rounded-md bg-zinc-900 hover:bg-zinc-800 dark:bg-zinc-50 dark:hover:bg-zinc-200 text-white dark:text-zinc-950 text-xs font-semibold shadow-sm transition-colors disabled:opacity-50"
            >
              {{ dispatching ? "Sending Alert..." : "Confirm Route & Alert ER Now" }}
            </button>

            <a
              :href="'sms:108?body=' + encodeURIComponent(routeResult.offline_sms_payload)"
              class="inline-flex items-center justify-center h-10 px-4 rounded-md border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-100 dark:hover:bg-zinc-900 text-zinc-900 dark:text-zinc-100 text-xs font-medium transition-colors"
            >
              Offline SMS (108)
            </a>
          </div>

          <div
            v-if="lastDispatchedId && acknowledgedIds.includes(lastDispatchedId)"
            class="rounded-md border border-emerald-300 dark:border-emerald-800 bg-white dark:bg-zinc-950 px-3 py-2 text-xs font-medium text-emerald-700 dark:text-emerald-400 flex items-center gap-2"
          >
            <svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
            </svg>
            ER Bay Ready confirmed for {{ lastDispatchedId }}
          </div>
        </div>

        <!-- Clean shadcn Tabs: Route Map | First-Aid | Sec 134A Card -->
        <div class="space-y-3">
          <div class="inline-flex w-full h-9 items-center rounded-lg bg-zinc-100 dark:bg-zinc-900 p-1 text-zinc-500 dark:text-zinc-400">
            <button
              @click="activeSubTab = 'map'"
              :class="activeSubTab === 'map' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm' : 'hover:text-zinc-900 dark:hover:text-zinc-200'"
              class="flex-1 rounded-md py-1 text-xs font-medium transition-all"
            >
              Route Map
            </button>
            <button
              @click="activeSubTab = 'firstaid'"
              :class="activeSubTab === 'firstaid' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm' : 'hover:text-zinc-900 dark:hover:text-zinc-200'"
              class="flex-1 rounded-md py-1 text-xs font-medium transition-all"
            >
              First-Aid Guide
            </button>
            <button
              @click="activeSubTab = 'legal'"
              :class="activeSubTab === 'legal' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm' : 'hover:text-zinc-900 dark:hover:text-zinc-200'"
              class="flex-1 rounded-md py-1 text-xs font-medium transition-all"
            >
              Good Samaritan (Sec 134A)
            </button>
          </div>

          <RouteMap v-if="activeSubTab === 'map'" :result="routeResult" :is-dark="isDark" />

          <div
            v-else-if="activeSubTab === 'firstaid'"
            class="rounded-lg border border-zinc-200 dark:border-zinc-800 p-4 space-y-2"
          >
            <div class="text-xs font-semibold text-zinc-950 dark:text-zinc-50">
              Immediate Bystander First-Aid Steps
            </div>
            <ul class="space-y-1.5 text-xs text-zinc-600 dark:text-zinc-300 list-disc pl-4 leading-relaxed">
              <li v-for="(step, idx) in routeResult.triage.first_aid_steps" :key="idx">{{ step }}</li>
            </ul>
          </div>

          <div
            v-else
            class="rounded-lg border border-zinc-200 dark:border-zinc-800 p-4 space-y-2.5"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-semibold text-zinc-950 dark:text-zinc-50">
                Official MoRTH Good Samaritan Protection
              </span>
              <span class="font-mono text-[11px] rounded bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 px-2 py-0.5 text-zinc-700 dark:text-zinc-300">
                {{ routeResult.good_samaritan_receipt.incident_id }}
              </span>
            </div>
            <p class="text-xs font-medium text-zinc-700 dark:text-zinc-300">
              {{ routeResult.good_samaritan_receipt.law_reference }}
            </p>
            <ul class="space-y-1 text-xs text-zinc-600 dark:text-zinc-400 list-disc pl-4 leading-relaxed">
              <li v-for="(p, idx) in routeResult.good_samaritan_receipt.protections" :key="idx">{{ p }}</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>