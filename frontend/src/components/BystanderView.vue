<script setup>
import { ref, computed, watch } from "vue";
import RouteMap from "./RouteMap.vue";
import { computeTriageRoute, dispatchEmergency } from "../services/api";

const props = defineProps({
  presets: { type: Array, required: true },
  loadVersion: { type: Number, default: 0 },
  acknowledgedIds: { type: Array, default: () => [] },
  isDark: { type: Boolean, default: false },
});

const STEPS = [
  { num: 1, label: "Location" },
  { num: 2, label: "Injuries" },
  { num: 3, label: "Hospital" },
  { num: 4, label: "ER & Help" },
];

const currentStep = ref(1);
const selectedPresetId = ref("nh16_pitapalli");
const crashLat = ref(20.1950);
const crashLon = ref(85.7020);
const gpsStatus = ref("NH-16 Pitapalli / Jatni Stretch");
const gpsLoading = ref(false);

// 4-Question Triage State
const unconscious = ref(false);
const heavyBleeding = ref(true);
const headNeckChest = ref(true);
const breathingTrouble = ref(false);
const deepWoundOrFracture = ref(false);
const skippedInPanic = ref(false);

const loading = ref(false);
const dispatching = ref(false);
const voiceListening = ref(false);
const voiceTranscript = ref("");
const routeResult = ref(null);
const lastDispatchedId = ref(null);

// Nearest Hospitals System state
const nearestSortMode = ref("smart"); // 'smart' | 'distance'
const focusedHospitalId = ref(null);

const isBayConfirmed = computed(
  () => lastDispatchedId.value && props.acknowledgedIds.includes(lastDispatchedId.value)
);

const selectedInjuryCount = computed(() => {
  if (skippedInPanic.value) return "Panic Safe Mode";
  const count = [
    unconscious.value,
    heavyBleeding.value,
    headNeckChest.value,
    breathingTrouble.value,
    deepWoundOrFracture.value,
  ].filter(Boolean).length;
  return count === 0 ? "Minor / None selected" : `${count} selected`;
});

const sortedNearbyHospitals = computed(() => {
  const list = routeResult.value?.routing?.candidates || [];
  const copy = [...list];
  if (nearestSortMode.value === "distance") {
    copy.sort((a, b) => a.drive_time_min - b.drive_time_min);
  } else {
    copy.sort((a, b) => a.effective_time_min - b.effective_time_min);
  }
  return copy.slice(0, 5);
});

function focusHospitalOnMap(id) {
  focusedHospitalId.value = null;
  setTimeout(() => {
    focusedHospitalId.value = id;
  }, 10);
}

function selectPreset(preset) {
  selectedPresetId.value = preset.id;
  crashLat.value = preset.lat;
  crashLon.value = preset.lon;
  gpsStatus.value = preset.label;
}

function captureLiveGps() {
  if (!navigator.geolocation) {
    gpsStatus.value = "GPS not supported on this browser; using selected spot.";
    return;
  }
  gpsLoading.value = true;
  gpsStatus.value = "Detecting your live location...";
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      selectedPresetId.value = "live_gps";
      crashLat.value = Number(pos.coords.latitude.toFixed(5));
      crashLon.value = Number(pos.coords.longitude.toFixed(5));
      gpsStatus.value = `Live GPS Locked (${crashLat.value}, ${crashLon.value})`;
      gpsLoading.value = false;
    },
    () => {
      gpsStatus.value = "GPS permission denied — select a highway spot below.";
      gpsLoading.value = false;
    },
    { timeout: 6000 }
  );
}

function startVoiceTriage() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    window.alert("Voice input works best in Chrome/Edge. Tap the cards below directly.");
    return;
  }
  const rec = new SpeechRec();
  rec.lang = "en-IN";
  rec.interimResults = false;
  voiceListening.value = true;
  voiceTranscript.value = "Boliyen: head injury, bleeding, unconscious, ya breathing...";

  rec.onresult = (event) => {
    const text = event.results[0][0].transcript.toLowerCase();
    voiceTranscript.value = `Heard: "${text}"`;
    skippedInPanic.value = false;
    if (/(unconscious|behosh|not responding|faint)/.test(text)) unconscious.value = true;
    if (/(bleed|blood|khoon)/.test(text)) heavyBleeding.value = true;
    if (/(head|neck|chest|sir|sar|gardan)/.test(text)) headNeckChest.value = true;
    if (/(breath|saans|chok)/.test(text)) breathingTrouble.value = true;
    if (/(fracture|broken|haddi|wound)/.test(text)) deepWoundOrFracture.value = true;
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
  goToRouteStep();
}

function toggleSymptom(key) {
  skippedInPanic.value = false;
  if (key === "unconscious") unconscious.value = !unconscious.value;
  if (key === "bleeding") heavyBleeding.value = !heavyBleeding.value;
  if (key === "head") headNeckChest.value = !headNeckChest.value;
  if (key === "breathing") breathingTrouble.value = !breathingTrouble.value;
  if (key === "fracture") deepWoundOrFracture.value = !deepWoundOrFracture.value;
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
    window.alert("Route calculation failed: " + err.message);
  } finally {
    loading.value = false;
  }
}

async function goToRouteStep() {
  currentStep.value = 3;
  await runRouting();
}

async function sendPreArrivalAlert() {
  dispatching.value = true;
  try {
    const res = await dispatchEmergency({
      ...buildPayload(),
      caller_note: `Mobile Responder (${gpsStatus.value})`,
    });
    routeResult.value = res;
    lastDispatchedId.value = res.dispatch.dispatch_id;
    currentStep.value = 4;
  } catch (err) {
    window.alert("Dispatch failed: " + err.message);
  } finally {
    dispatching.value = false;
  }
}

async function jumpToStep(stepNum) {
  if (stepNum === 3) {
    await goToRouteStep();
  } else if (stepNum === 4) {
    if (!routeResult.value) await runRouting();
    currentStep.value = 4;
  } else {
    currentStep.value = stepNum;
  }
}

function resetEmergency() {
  lastDispatchedId.value = null;
  currentStep.value = 1;
}

watch(
  () => props.loadVersion,
  () => {
    if (routeResult.value && (currentStep.value === 3 || currentStep.value === 4)) {
      runRouting();
    }
  }
);
</script>

<template>
  <section class="h-full flex flex-col rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 shadow-sm overflow-hidden">
    <!-- Top 4-Step Progress Bar -->
    <div class="px-4 pt-3 pb-2.5 border-b border-zinc-200 dark:border-zinc-800 bg-zinc-50/70 dark:bg-zinc-900/40 shrink-0">
      <div class="grid grid-cols-4 gap-1.5">
        <button
          v-for="s in STEPS"
          :key="s.num"
          @click="jumpToStep(s.num)"
          class="flex flex-col items-start gap-1 text-left group"
        >
          <div
            :class="currentStep >= s.num ? 'bg-zinc-900 dark:bg-zinc-50' : 'bg-zinc-200 dark:bg-zinc-800'"
            class="h-1.5 w-full rounded-full transition-colors"
          ></div>
          <span
            :class="currentStep === s.num ? 'text-zinc-950 dark:text-zinc-50 font-semibold' : 'text-zinc-500 dark:text-zinc-400 font-medium'"
            class="text-[11px] truncate"
          >
            {{ s.num }}. {{ s.label }}
          </span>
        </button>
      </div>
    </div>

    <!-- Scrollable Step Content -->
    <div class="flex-1 overflow-y-auto p-3.5 sm:p-4">
      <!-- ==================== STEP 1: LOCATION ==================== -->
      <div v-if="currentStep === 1" class="space-y-4">
        <div>
          <span class="text-[11px] font-semibold uppercase tracking-wider text-zinc-500 dark:text-zinc-400">
            Step 1 of 4
          </span>
          <h2 class="text-lg font-bold tracking-tight text-zinc-950 dark:text-zinc-50 mt-0.5">
            Accident kahan hua hai?
          </h2>
          <p class="text-xs text-zinc-500 dark:text-zinc-400 mt-1">
            Live GPS lock karein ya testing ke liye NH-16 corridor spot choose karein.
          </p>
        </div>

        <button
          @click="captureLiveGps"
          :disabled="gpsLoading"
          class="w-full rounded-xl border-2 border-dashed border-zinc-300 dark:border-zinc-700 hover:border-zinc-900 dark:hover:border-zinc-400 bg-zinc-50 dark:bg-zinc-900/60 p-4 flex items-center gap-3.5 text-left transition-colors"
        >
          <div class="w-11 h-11 rounded-lg bg-red-600 text-white flex items-center justify-center shrink-0">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a2 2 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
              <circle cx="12" cy="11" r="3" />
            </svg>
          </div>
          <div class="min-w-0 flex-1">
            <div class="text-sm font-semibold text-zinc-950 dark:text-zinc-50">
              {{ gpsLoading ? "Detecting GPS..." : "1-Tap Live GPS Location" }}
            </div>
            <div class="text-xs text-zinc-500 dark:text-zinc-400 truncate mt-0.5">
              {{ gpsStatus }}
            </div>
          </div>
        </button>

        <div class="relative flex items-center py-1">
          <div class="flex-grow border-t border-zinc-200 dark:border-zinc-800"></div>
          <span class="px-3 text-[11px] font-medium text-zinc-400 uppercase">Or select NH-16 spot</span>
          <div class="flex-grow border-t border-zinc-200 dark:border-zinc-800"></div>
        </div>

        <div class="space-y-2">
          <button
            v-for="p in presets"
            :key="p.id"
            @click="selectPreset(p)"
            :class="selectedPresetId === p.id
              ? 'border-zinc-900 dark:border-zinc-100 bg-zinc-50 dark:bg-zinc-900 ring-1 ring-zinc-900 dark:ring-zinc-100'
              : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
            class="w-full rounded-xl border p-3.5 text-left transition-all flex items-center justify-between gap-3"
          >
            <div class="min-w-0">
              <div class="text-xs font-semibold text-zinc-950 dark:text-zinc-50 leading-snug">
                {{ p.label }}
              </div>
              <div class="font-mono text-[11px] text-zinc-500 dark:text-zinc-400 mt-1">
                GPS: {{ p.lat.toFixed(4) }}, {{ p.lon.toFixed(4) }}
              </div>
            </div>
            <span
              :class="selectedPresetId === p.id ? 'bg-zinc-900 dark:bg-zinc-100 border-zinc-900 dark:border-zinc-100' : 'border-zinc-300 dark:border-zinc-700'"
              class="w-4 h-4 rounded-full border-2 shrink-0 flex items-center justify-center"
            >
              <span v-if="selectedPresetId === p.id" class="w-1.5 h-1.5 rounded-full bg-white dark:bg-zinc-950"></span>
            </span>
          </button>
        </div>
      </div>

      <!-- ==================== STEP 2: 4-QUESTION TRIAGE ==================== -->
      <div v-else-if="currentStep === 2" class="space-y-4">
        <div class="flex items-start justify-between gap-2">
          <div>
            <span class="text-[11px] font-semibold uppercase tracking-wider text-zinc-500 dark:text-zinc-400">
              Step 2 of 4 · {{ selectedInjuryCount }}
            </span>
            <h2 class="text-lg font-bold tracking-tight text-zinc-950 dark:text-zinc-50 mt-0.5">
              Victim ki condition check karein
            </h2>
          </div>

          <button
            @click="startVoiceTriage"
            :class="voiceListening ? 'bg-red-600 text-white border-red-600' : 'bg-white dark:bg-zinc-950 text-zinc-800 dark:text-zinc-200 border-zinc-200 dark:border-zinc-800 hover:bg-zinc-100 dark:hover:bg-zinc-900'"
            class="inline-flex items-center gap-1.5 h-9 px-3 rounded-lg border text-xs font-medium shrink-0 transition-colors"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
            </svg>
            {{ voiceListening ? "Listening..." : "Speak" }}
          </button>
        </div>

        <p
          v-if="voiceTranscript"
          class="text-xs text-zinc-700 dark:text-zinc-300 bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg px-3 py-2"
        >
          {{ voiceTranscript }}
        </p>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          <button
            @click="toggleSymptom('unconscious')"
            :class="unconscious
              ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 dark:border-red-500'
              : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
            class="flex items-center justify-between gap-3 rounded-xl border p-3.5 text-left transition-colors"
          >
            <div>
              <div class="text-sm font-semibold text-zinc-950 dark:text-zinc-50">Unconscious?</div>
              <div class="text-xs text-zinc-500 dark:text-zinc-400">Hosh mein nahi hai / unresponsive</div>
            </div>
            <span
              :class="unconscious ? 'bg-red-600 border-red-600 text-white' : 'border-zinc-300 dark:border-zinc-700'"
              class="flex h-5 w-5 shrink-0 items-center justify-center rounded-md border"
            >
              <svg v-if="unconscious" class="h-3.5 w-3.5" fill="none" stroke="currentColor" stroke-width="3" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </span>
          </button>

          <button
            @click="toggleSymptom('bleeding')"
            :class="heavyBleeding
              ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 dark:border-red-500'
              : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
            class="flex items-center justify-between gap-3 rounded-xl border p-3.5 text-left transition-colors"
          >
            <div>
              <div class="text-sm font-semibold text-zinc-950 dark:text-zinc-50">Heavy Bleeding?</div>
              <div class="text-xs text-zinc-500 dark:text-zinc-400">Tez khoon beh raha hai</div>
            </div>
            <span
              :class="heavyBleeding ? 'bg-red-600 border-red-600 text-white' : 'border-zinc-300 dark:border-zinc-700'"
              class="flex h-5 w-5 shrink-0 items-center justify-center rounded-md border"
            >
              <svg v-if="heavyBleeding" class="h-3.5 w-3.5" fill="none" stroke="currentColor" stroke-width="3" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </span>
          </button>

          <button
            @click="toggleSymptom('head')"
            :class="headNeckChest
              ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 dark:border-red-500'
              : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
            class="flex items-center justify-between gap-3 rounded-xl border p-3.5 text-left transition-colors"
          >
            <div>
              <div class="text-sm font-semibold text-zinc-950 dark:text-zinc-50">Head / Neck / Chest?</div>
              <div class="text-xs text-zinc-500 dark:text-zinc-400">Sir, gardan ya seene mein chot</div>
            </div>
            <span
              :class="headNeckChest ? 'bg-red-600 border-red-600 text-white' : 'border-zinc-300 dark:border-zinc-700'"
              class="flex h-5 w-5 shrink-0 items-center justify-center rounded-md border"
            >
              <svg v-if="headNeckChest" class="h-3.5 w-3.5" fill="none" stroke="currentColor" stroke-width="3" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </span>
          </button>

          <button
            @click="toggleSymptom('breathing')"
            :class="breathingTrouble
              ? 'border-red-600 bg-red-50/70 dark:bg-red-950/30 dark:border-red-500'
              : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
            class="flex items-center justify-between gap-3 rounded-xl border p-3.5 text-left transition-colors"
          >
            <div>
              <div class="text-sm font-semibold text-zinc-950 dark:text-zinc-50">Breathing Trouble?</div>
              <div class="text-xs text-zinc-500 dark:text-zinc-400">Saans lene mein takleef</div>
            </div>
            <span
              :class="breathingTrouble ? 'bg-red-600 border-red-600 text-white' : 'border-zinc-300 dark:border-zinc-700'"
              class="flex h-5 w-5 shrink-0 items-center justify-center rounded-md border"
            >
              <svg v-if="breathingTrouble" class="h-3.5 w-3.5" fill="none" stroke="currentColor" stroke-width="3" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </span>
          </button>
        </div>

        <button
          @click="toggleSymptom('fracture')"
          :class="deepWoundOrFracture
            ? 'border-amber-500 bg-amber-50/70 dark:bg-amber-950/30'
            : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-50 dark:hover:bg-zinc-900'"
          class="w-full flex items-center justify-between rounded-xl border p-3.5 text-left transition-colors"
        >
          <div>
            <div class="text-xs font-semibold text-zinc-950 dark:text-zinc-50">
              Deep Wound / Suspected Fracture
            </div>
            <div class="text-[11px] text-zinc-500 dark:text-zinc-400">
              Victim hosh mein hai par haddi tootne ya gehri chot ka shaq hai (Amber)
            </div>
          </div>
          <span
            :class="deepWoundOrFracture ? 'bg-amber-500 text-white' : 'bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400'"
            class="rounded-md px-2 py-0.5 text-[11px] font-semibold shrink-0 ml-2"
          >
            {{ deepWoundOrFracture ? "YES" : "NO" }}
          </span>
        </button>

        <button
          @click="triggerPanicSkip"
          class="w-full py-2.5 px-3 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 hover:bg-zinc-100 dark:hover:bg-zinc-800 text-xs font-medium text-zinc-700 dark:text-zinc-300 transition-colors"
        >
          Samajh nahi aa raha? <b class="underline">Skip Triage (Safe RED Trauma Route)</b>
        </button>
      </div>

      <!-- ==================== STEP 3: BIG MAP + NEAREST HOSPITALS SYSTEM ==================== -->
      <div v-else-if="currentStep === 3" class="space-y-3">
        <div v-if="loading && !routeResult" class="py-16 text-center space-y-2">
          <div class="w-7 h-7 border-2 border-zinc-900 dark:border-zinc-100 border-t-transparent rounded-full animate-spin mx-auto"></div>
          <p class="text-xs font-medium text-zinc-600 dark:text-zinc-400">
            Best Trauma Centre aur road route calculate ho raha hai...
          </p>
        </div>

        <template v-else-if="routeResult">
          <!-- Compact Hero Decision Header (Leaves maximum room for Big Map) -->
          <div class="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/80 dark:bg-zinc-900/50 px-3.5 py-2.5 flex items-center justify-between gap-3">
            <div class="min-w-0">
              <div class="flex items-center gap-1.5 flex-wrap">
                <span
                  :class="{
                    'bg-red-600 text-white': routeResult.triage.tier === 'RED',
                    'bg-amber-500 text-white': routeResult.triage.tier === 'AMBER',
                    'bg-emerald-600 text-white': routeResult.triage.tier === 'GREEN',
                  }"
                  class="rounded px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wide"
                >
                  {{ routeResult.triage.tier }}
                </span>
                <span class="text-xs font-bold text-zinc-950 dark:text-zinc-50 truncate">
                  {{ routeResult.routing.recommended.name }}
                </span>
              </div>

              <div
                v-if="routeResult.routing.nearest_skipped"
                class="text-[11px] text-emerald-700 dark:text-emerald-400 font-medium mt-0.5 truncate"
              >
                Skipped <b>{{ routeResult.routing.nearest_skipped.name }}</b> ({{ routeResult.routing.nearest_skipped.drive_time_min }}m, no CT/ICU) ·
                <span class="font-mono font-bold">~{{ routeResult.routing.transfer_saved_min }}m saved</span>
              </div>
              <div v-else class="text-[11px] text-zinc-500 dark:text-zinc-400 mt-0.5">
                {{ routeResult.routing.recommended.type }}
              </div>
            </div>

            <div class="text-right shrink-0 pl-2 border-l border-zinc-200 dark:border-zinc-800">
              <div class="text-xl font-bold font-mono text-emerald-600 dark:text-emerald-400 leading-none">
                {{ routeResult.routing.recommended.drive_time_min }}m
              </div>
              <div class="text-[10px] text-zinc-500 dark:text-zinc-400 mt-0.5">
                {{ routeResult.routing.recommended.distance_km }} km
              </div>
            </div>
          </div>

          <!-- BIG, CRYSTAL-CLEAR INTERACTIVE MAP (with Full Map button) -->
          <RouteMap
            :result="routeResult"
            :is-dark="isDark"
            :focused-hospital-id="focusedHospitalId"
          />

          <!-- NEAREST HOSPITALS COMPARISON SYSTEM -->
          <div class="rounded-xl border border-zinc-200 dark:border-zinc-800 overflow-hidden">
            <div class="px-3 py-2 bg-zinc-50 dark:bg-zinc-900/60 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-2">
              <span class="text-[11px] font-semibold text-zinc-900 dark:text-zinc-100">
                Nearby Hospitals (Tap to locate on map)
              </span>
              <div class="inline-flex rounded-md bg-zinc-200/70 dark:bg-zinc-800 p-0.5 text-[10px] font-semibold">
                <button
                  @click="nearestSortMode = 'smart'"
                  :class="nearestSortMode === 'smart' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm' : 'text-zinc-500 dark:text-zinc-400'"
                  class="px-2 py-0.5 rounded transition-all"
                >
                  Smart Rank
                </button>
                <button
                  @click="nearestSortMode = 'distance'"
                  :class="nearestSortMode === 'distance' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm' : 'text-zinc-500 dark:text-zinc-400'"
                  class="px-2 py-0.5 rounded transition-all"
                >
                  Nearest First
                </button>
              </div>
            </div>

            <div class="divide-y divide-zinc-200 dark:divide-zinc-800">
              <button
                v-for="h in sortedNearbyHospitals"
                :key="h.id"
                @click="focusHospitalOnMap(h.id)"
                :class="h.id === routeResult.routing.recommended.id ? 'bg-emerald-50/50 dark:bg-emerald-950/20' : 'hover:bg-zinc-50 dark:hover:bg-zinc-900/50'"
                class="w-full px-3 py-2 text-left flex items-center justify-between gap-2 transition-colors"
              >
                <div class="min-w-0">
                  <div class="flex items-center gap-1.5">
                    <span class="text-xs font-semibold text-zinc-950 dark:text-zinc-50 truncate">
                      {{ h.name }}
                    </span>
                  </div>
                  <div class="text-[10.5px] text-zinc-500 dark:text-zinc-400 flex items-center gap-1.5 mt-0.5">
                    <span class="font-mono">{{ h.drive_time_min }}m ({{ h.distance_km }} km)</span>
                    <span>·</span>
                    <span v-if="h.missing_capabilities.length === 0" class="text-emerald-700 dark:text-emerald-400">
                      CT · ICU · Blood Ready
                    </span>
                    <span v-else class="text-red-600 dark:text-red-400">
                      Missing {{ h.missing_capabilities.join(", ") }} (+60m)
                    </span>
                  </div>
                </div>

                <div class="shrink-0 text-right">
                  <span
                    v-if="h.id === routeResult.routing.recommended.id"
                    class="inline-block px-2 py-0.5 rounded-md text-[10px] font-bold bg-emerald-600 text-white"
                  >
                    BEST ROUTE
                  </span>
                  <span
                    v-else-if="h.missing_capabilities.length > 0"
                    class="inline-block px-2 py-0.5 rounded-md text-[10px] font-bold bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300"
                  >
                    SKIPPED
                  </span>
                  <span
                    v-else-if="h.load_status === 'DIVERT'"
                    class="inline-block px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300"
                  >
                    DIVERT (+45m)
                  </span>
                  <span
                    v-else
                    class="inline-block px-2 py-0.5 rounded-md text-[10px] font-semibold bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-300"
                  >
                    BACKUP
                  </span>
                  <div class="font-mono text-[10px] text-zinc-400 mt-0.5">
                    Eff: {{ h.effective_time_min }}m
                  </div>
                </div>
              </button>
            </div>
          </div>

          <!-- Offline Fallback Strip -->
          <div class="flex items-center justify-between rounded-lg border border-zinc-200 dark:border-zinc-800 px-3 py-1.5 text-[11px]">
            <span class="text-zinc-500 dark:text-zinc-400">Highway network dead-zone?</span>
            <a
              :href="'sms:108?body=' + encodeURIComponent(routeResult.offline_sms_payload)"
              class="font-semibold text-zinc-900 dark:text-zinc-100 underline underline-offset-2"
            >
              Send Offline SMS to 108 →
            </a>
          </div>
        </template>
      </div>

      <!-- ==================== STEP 4: LIVE ER STATUS, FIRST-AID & GOVT AID ==================== -->
      <div v-else-if="currentStep === 4 && routeResult" class="space-y-4">
        <div
          v-if="isBayConfirmed"
          class="rounded-xl border border-emerald-300 dark:border-emerald-800 bg-emerald-50 dark:bg-emerald-950/40 p-4 space-y-1"
        >
          <div class="flex items-center gap-2 text-emerald-800 dark:text-emerald-300 font-bold text-sm">
            <svg class="w-5 h-5 shrink-0" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
            </svg>
            ER Bay Ready Confirmed!
          </div>
          <p class="text-xs text-emerald-900/90 dark:text-emerald-200">
            <b>{{ routeResult.routing.recommended.name }}</b> ne alert confirm kar diya hai (ID: <span class="font-mono">{{ lastDispatchedId }}</span>). Trauma team gate par ready rahegi.
          </p>
        </div>

        <div
          v-else-if="lastDispatchedId"
          class="rounded-xl border border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/30 p-4 space-y-1"
        >
          <div class="flex items-center gap-2 text-amber-900 dark:text-amber-300 font-bold text-sm">
            <span class="w-2.5 h-2.5 rounded-full bg-amber-500 animate-pulse"></span>
            Pre-Arrival Alert Sent to ER
          </div>
          <p class="text-xs text-amber-900/90 dark:text-amber-200">
            <b>{{ routeResult.routing.recommended.name }}</b> (ETA {{ routeResult.routing.recommended.drive_time_min }}m) ko alert bhej diya gaya hai. ID: <span class="font-mono">{{ lastDispatchedId }}</span>.
          </p>
        </div>

        <!-- Numbered First-Aid Steps -->
        <div class="rounded-xl border border-zinc-200 dark:border-zinc-800 p-4 space-y-3">
          <div class="text-sm font-semibold text-zinc-950 dark:text-zinc-50">
            Abhi Kya Karein (Immediate First-Aid)
          </div>
          <ol class="space-y-2.5">
            <li
              v-for="(step, idx) in routeResult.triage.first_aid_steps"
              :key="idx"
              class="flex items-start gap-2.5 text-xs text-zinc-700 dark:text-zinc-300 leading-relaxed"
            >
              <span class="w-5 h-5 rounded-full bg-zinc-900 dark:bg-zinc-100 text-white dark:text-zinc-950 text-[11px] font-bold flex items-center justify-center shrink-0 mt-0.5">
                {{ idx + 1 }}
              </span>
              <span>{{ step }}</span>
            </li>
          </ol>
        </div>

        <!-- Govt Cashless Treatment & Financial Relief Card -->
        <div
          v-if="routeResult.good_samaritan_receipt.govt_financial_aid"
          class="rounded-xl border border-emerald-200 dark:border-emerald-900 bg-emerald-50/50 dark:bg-emerald-950/20 p-4 space-y-2.5"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-bold text-emerald-900 dark:text-emerald-300">
              Paison ki Chinta Nahi — Govt. Financial Aid
            </span>
            <span class="text-[10px] font-semibold px-2 py-0.5 rounded bg-emerald-600 text-white">
              MoRTH India
            </span>
          </div>

          <div class="space-y-2">
            <div
              v-for="(aid, idx) in routeResult.good_samaritan_receipt.govt_financial_aid"
              :key="idx"
              class="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 p-2.5"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-semibold text-zinc-950 dark:text-zinc-50">{{ aid.title }}</span>
                <span class="text-[10px] font-medium px-1.5 py-0.5 rounded bg-zinc-100 dark:bg-zinc-900 text-zinc-600 dark:text-zinc-300 shrink-0">
                  {{ aid.badge }}
                </span>
              </div>
              <p class="text-[11px] text-zinc-600 dark:text-zinc-400 mt-1 leading-snug">{{ aid.detail }}</p>
            </div>
          </div>
        </div>

        <!-- MoRTH Good Samaritan Protection Card -->
        <div class="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/50 p-4 space-y-2.5">
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-bold text-zinc-950 dark:text-zinc-50">
              Good Samaritan Legal Protection
            </span>
            <span class="font-mono text-[11px] px-2 py-0.5 rounded bg-white dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 text-zinc-700 dark:text-zinc-300">
              {{ routeResult.good_samaritan_receipt.incident_id }}
            </span>
          </div>
          <p class="text-[11px] font-semibold text-zinc-700 dark:text-zinc-300">
            {{ routeResult.good_samaritan_receipt.law_reference }}
          </p>
          <ul class="space-y-1 text-xs text-zinc-600 dark:text-zinc-400 list-disc pl-4 leading-relaxed">
            <li v-for="(p, idx) in routeResult.good_samaritan_receipt.protections" :key="idx">{{ p }}</li>
          </ul>
        </div>
      </div>
    </div>

    <!-- Sticky Bottom Action Bar -->
    <div class="p-3 border-t border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 shrink-0">
      <button
        v-if="currentStep === 1"
        @click="currentStep = 2"
        class="w-full h-11 rounded-lg bg-zinc-900 hover:bg-zinc-800 dark:bg-zinc-50 dark:hover:bg-zinc-200 text-white dark:text-zinc-950 text-sm font-semibold transition-colors"
      >
        Next: Check Victim Condition →
      </button>

      <div v-else-if="currentStep === 2" class="flex gap-2">
        <button
          @click="currentStep = 1"
          class="h-11 px-4 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-100 dark:hover:bg-zinc-900 text-xs font-semibold text-zinc-700 dark:text-zinc-300"
        >
          ← Back
        </button>
        <button
          @click="goToRouteStep"
          :disabled="loading"
          class="flex-1 h-11 rounded-lg bg-zinc-900 hover:bg-zinc-800 dark:bg-zinc-50 dark:hover:bg-zinc-200 text-white dark:text-zinc-950 text-sm font-semibold transition-colors disabled:opacity-50"
        >
          {{ loading ? "Finding Hospital..." : "Find Best Hospital →" }}
        </button>
      </div>

      <div v-else-if="currentStep === 3" class="flex gap-2">
        <button
          @click="currentStep = 2"
          class="h-11 px-4 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-100 dark:hover:bg-zinc-900 text-xs font-semibold text-zinc-700 dark:text-zinc-300"
        >
          ← Edit
        </button>
        <button
          @click="sendPreArrivalAlert"
          :disabled="dispatching || loading || !routeResult"
          class="flex-1 h-11 rounded-lg bg-red-600 hover:bg-red-700 text-white text-sm font-semibold shadow-sm transition-colors disabled:opacity-50"
        >
          {{ dispatching ? "Sending ER Alert..." : "Confirm Route & Alert ER Now" }}
        </button>
      </div>

      <div v-else class="flex gap-2">
        <button
          @click="currentStep = 3"
          class="h-11 px-4 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-100 dark:hover:bg-zinc-900 text-xs font-semibold text-zinc-700 dark:text-zinc-300"
        >
          ← Route Map
        </button>
        <button
          @click="resetEmergency"
          class="flex-1 h-11 rounded-lg bg-zinc-900 hover:bg-zinc-800 dark:bg-zinc-50 dark:hover:bg-zinc-200 text-white dark:text-zinc-950 text-sm font-semibold transition-colors"
        >
          Start New Emergency
        </button>
      </div>
    </div>
  </section>
</template>