<script setup>
import { ref, watch } from "vue";
import RouteMap from "./RouteMap.vue";
import { computeTriageRoute, dispatchEmergency } from "../services/api";

const props = defineProps({
  presets: { type: Array, required: true },
  loadVersion: { type: Number, default: 0 },
  acknowledgedIds: { type: Array, default: () => [] },
});

const selectedPresetId = ref("nh16_pitapalli");
const crashLat = ref(20.1950);
const crashLon = ref(85.7020);
const gpsStatus = ref("NH-16 Rural Corridor Preset Locked");

// 4-question binary triage state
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
    gpsStatus.value = "Geolocation unavailable; using preset GPS.";
    return;
  }
  gpsStatus.value = "Locking device GPS...";
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      crashLat.value = Number(pos.coords.latitude.toFixed(5));
      crashLon.value = Number(pos.coords.longitude.toFixed(5));
      gpsStatus.value = `Live GPS Locked (${crashLat.value}, ${crashLon.value})`;
      runRouting();
    },
    () => {
      gpsStatus.value = "GPS permission denied; keeping NH-16 corridor coordinates.";
    },
    { timeout: 6000 }
  );
}

function startVoiceTriage() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    window.alert("Web Speech API works best in Chrome/Edge. You can tap the visual triage cards directly.");
    return;
  }
  const rec = new SpeechRec();
  rec.lang = "en-IN";
  rec.interimResults = false;
  voiceListening.value = true;
  voiceTranscript.value = "Listening (Hindi/English keywords: head, bleeding, unconscious, breathing)...";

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
      caller_note: `NH-16 Bystander / 108 Unit (${gpsStatus.value})`,
    });
    routeResult.value = res;
    lastDispatchedId.value = res.dispatch.dispatch_id;
  } catch (err) {
    window.alert("Dispatch failed: " + err.message);
  } finally {
    dispatching.value = false;
  }
}

watch(() => props.presets, (list) => {
  if (list.length && !routeResult.value) runRouting();
}, { immediate: true });

// Re-route automatically whenever an ER hospital toggles GREEN/BUSY/DIVERT
watch(() => props.loadVersion, () => {
  if (routeResult.value) runRouting();
});
</script>

<template>
  <section class="h-full flex flex-col bg-slate-900/70 border border-slate-800 rounded-2xl overflow-hidden">
    <!-- Mobile PWA Header -->
    <div class="px-4 py-3 bg-slate-950 border-b border-slate-800 flex items-center justify-between shrink-0">
      <div>
        <div class="flex items-center gap-2">
          <span class="px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider rounded bg-rose-500/20 text-rose-300 border border-rose-500/40">
            Bystander / 108 PWA
          </span>
          <h2 class="text-sm font-bold text-white">1-Tap SOS &amp; Rapid Trauma Triage</h2>
        </div>
        <p class="text-[11px] text-slate-400 mt-0.5">{{ gpsStatus }}</p>
      </div>
      <button
        @click="captureLiveGps"
        class="px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-sky-600/20 hover:bg-sky-600/30 text-sky-300 border border-sky-500/40 transition"
      >
        Use Live GPS
      </button>
    </div>

    <!-- Scrollable PWA Body -->
    <div class="flex-1 overflow-y-auto p-4 space-y-4">
      <!-- Step 1: Crash Corridor Lock -->
      <div class="space-y-1.5">
        <label class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          1. Crash Location (NH-16 Rural Corridor Test Spots)
        </label>
        <select
          v-model="selectedPresetId"
          @change="applyPreset"
          class="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-emerald-500"
        >
          <option v-for="p in presets" :key="p.id" :value="p.id">{{ p.label }}</option>
        </select>
      </div>

      <!-- Step 2: 4-Question Visual + Voice Triage -->
      <div class="space-y-2">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            2. Rapid Injury Triage (Tap or Speak)
          </span>
          <div class="flex gap-1.5">
            <button
              @click="startVoiceTriage"
              :class="voiceListening ? 'bg-rose-600 text-white' : 'bg-slate-800 hover:bg-slate-700 text-slate-200'"
              class="px-2.5 py-1 rounded-md text-[11px] font-semibold border border-slate-700 transition"
            >
              {{ voiceListening ? "Listening..." : "Voice Input" }}
            </button>
            <button
              @click="triggerPanicSkip"
              :class="skippedInPanic ? 'bg-amber-600 text-white border-amber-400' : 'bg-slate-800 hover:bg-slate-700 text-amber-300 border-slate-700'"
              class="px-2.5 py-1 rounded-md text-[11px] font-semibold border transition"
            >
              Skip (Panic Safe)
            </button>
          </div>
        </div>

        <p v-if="voiceTranscript" class="text-[11px] text-sky-300 bg-sky-950/40 border border-sky-800/50 rounded-md px-2.5 py-1">
          {{ voiceTranscript }}
        </p>

        <div class="grid grid-cols-2 gap-2">
          <button
            @click="toggleSymptom('unconscious')"
            :class="unconscious ? 'bg-rose-600/25 border-rose-500 text-white' : 'bg-slate-950 border-slate-800 text-slate-300 hover:border-slate-600'"
            class="p-2.5 rounded-xl border text-left transition"
          >
            <div class="text-xs font-bold">Unconscious?</div>
            <div class="text-[10.5px] opacity-80">Hosh mein nahi hai / unresponsive</div>
          </button>

          <button
            @click="toggleSymptom('bleeding')"
            :class="heavyBleeding ? 'bg-rose-600/25 border-rose-500 text-white' : 'bg-slate-950 border-slate-800 text-slate-300 hover:border-slate-600'"
            class="p-2.5 rounded-xl border text-left transition"
          >
            <div class="text-xs font-bold">Heavy Bleeding?</div>
            <div class="text-[10.5px] opacity-80">Active uncontrolled blood loss</div>
          </button>

          <button
            @click="toggleSymptom('head')"
            :class="headNeckChest ? 'bg-rose-600/25 border-rose-500 text-white' : 'bg-slate-950 border-slate-800 text-slate-300 hover:border-slate-600'"
            class="p-2.5 rounded-xl border text-left transition"
          >
            <div class="text-xs font-bold">Head / Neck / Chest?</div>
            <div class="text-[10.5px] opacity-80">Sir, gardan ya seene mein chot</div>
          </button>

          <button
            @click="toggleSymptom('breathing')"
            :class="breathingTrouble ? 'bg-rose-600/25 border-rose-500 text-white' : 'bg-slate-950 border-slate-800 text-slate-300 hover:border-slate-600'"
            class="p-2.5 rounded-xl border text-left transition"
          >
            <div class="text-xs font-bold">Breathing Trouble?</div>
            <div class="text-[10.5px] opacity-80">Saans lene mein takleef</div>
          </button>
        </div>

        <button
          @click="toggleSymptom('fracture')"
          :class="deepWoundOrFracture ? 'bg-amber-600/25 border-amber-500 text-white' : 'bg-slate-950 border-slate-800 text-slate-300 hover:border-slate-600'"
          class="w-full px-3 py-2 rounded-xl border text-left text-xs transition flex items-center justify-between"
        >
          <span><b>Deep Wound / Suspected Fracture</b> (Conscious — AMBER tier)</span>
          <span class="text-[10px] font-bold uppercase">{{ deepWoundOrFracture ? "YES" : "NO" }}</span>
        </button>
      </div>

      <!-- Step 3: Capability-Matched Decision Card -->
      <div v-if="routeResult" class="space-y-3">
        <div
          :class="{
            'bg-rose-950/60 border-rose-600/60': routeResult.triage.tier === 'RED',
            'bg-amber-950/60 border-amber-600/60': routeResult.triage.tier === 'AMBER',
            'bg-emerald-950/60 border-emerald-600/60': routeResult.triage.tier === 'GREEN',
          }"
          class="rounded-xl border p-3 space-y-2"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-extrabold uppercase tracking-wider text-white">
              Triage Tier: {{ routeResult.triage.tier }}
            </span>
            <span class="text-[10px] px-2 py-0.5 rounded bg-slate-950/70 text-slate-200">
              {{ routeResult.routing.recommended.routing_source }}
            </span>
          </div>
          <p class="text-[11px] text-slate-200 leading-snug">{{ routeResult.triage.reason }}</p>

          <!-- Selected Definitive Centre -->
          <div class="bg-slate-950/85 border border-emerald-500/50 rounded-lg p-2.5">
            <div class="flex items-center justify-between">
              <span class="text-[10px] font-bold uppercase text-emerald-400">Rank #1 Definitive Care</span>
              <span class="text-xs font-bold text-emerald-300">
                ETA {{ routeResult.routing.recommended.drive_time_min }} min · {{ routeResult.routing.recommended.distance_km }} km
              </span>
            </div>
            <div class="text-sm font-bold text-white mt-0.5">{{ routeResult.routing.recommended.name }}</div>
            <div class="text-[11px] text-slate-400">
              {{ routeResult.routing.recommended.type }} · Effective Time:
              <b class="text-emerald-300">{{ routeResult.routing.recommended.effective_time_min }} min</b>
              (Load Buffer: +{{ routeResult.routing.recommended.load_buffer_min }}m)
            </div>
          </div>

          <!-- Hospital Ping-Pong Prevented Callout -->
          <div
            v-if="routeResult.routing.nearest_skipped"
            class="bg-rose-950/80 border border-rose-500/40 rounded-lg p-2.5 text-[11px]"
          >
            <div class="flex items-center justify-between font-bold text-rose-300">
              <span>Hospital Ping-Pong Avoided</span>
              <span class="px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300">
                ~{{ routeResult.routing.transfer_saved_min }} min saved
              </span>
            </div>
            <p class="text-slate-300 mt-1">
              Skipped closer <b>{{ routeResult.routing.nearest_skipped.name }}</b>
              ({{ routeResult.routing.nearest_skipped.drive_time_min }} min away) because it lacks
              <b>{{ routeResult.routing.nearest_skipped.missing_capabilities.join(", ") }}</b>
              (+60 min secondary transfer penalty).
            </p>
          </div>
        </div>

        <!-- Leaflet Map -->
        <RouteMap :result="routeResult" />

        <!-- Primary Action: Live WebSocket Pre-Arrival Handshake + Offline SMS Fallback -->
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
          <button
            @click="sendPreArrivalAlert"
            :disabled="dispatching"
            class="py-2.5 px-3 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow-lg shadow-emerald-900/40 transition disabled:opacity-50"
          >
            {{ dispatching ? "Sending ER Handshake..." : "Confirm Route & Alert ER Now" }}
          </button>

          <a
            :href="'sms:108?body=' + encodeURIComponent(routeResult.offline_sms_payload)"
            class="py-2.5 px-3 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-amber-300 border border-slate-700 text-center transition"
          >
            Offline Dead-Zone SMS (108)
          </a>
        </div>

        <div
          v-if="lastDispatchedId && acknowledgedIds.includes(lastDispatchedId)"
          class="rounded-xl bg-emerald-950/70 border border-emerald-500/60 p-2.5 text-xs text-emerald-200 font-semibold"
        >
          ER Handshake Confirmed ({{ lastDispatchedId }}): Hospital trauma bay is being prepared for arrival.
        </div>

        <!-- Step 4: Visual First-Aid Guidance -->
        <div class="bg-slate-950 border border-slate-800 rounded-xl p-3 space-y-1.5">
          <div class="text-xs font-bold text-sky-400">While Waiting / In Transit: Immediate First-Aid</div>
          <ul class="list-disc pl-4 space-y-1 text-[11px] text-slate-300">
            <li v-for="(step, idx) in routeResult.triage.first_aid_steps" :key="idx">{{ step }}</li>
          </ul>
        </div>

        <!-- Step 5: Official MoRTH Good Samaritan Protection Card -->
        <div class="bg-indigo-950/40 border border-indigo-500/40 rounded-xl p-3 space-y-1.5">
          <div class="flex items-center justify-between">
            <span class="text-xs font-bold text-indigo-300">MoRTH Good Samaritan Protection Card</span>
            <span class="font-mono text-[10px] text-indigo-200 bg-indigo-900/60 px-2 py-0.5 rounded">
              {{ routeResult.good_samaritan_receipt.incident_id }}
            </span>
          </div>
          <div class="text-[10.5px] font-semibold text-slate-200">
            {{ routeResult.good_samaritan_receipt.law_reference }}
          </div>
          <ul class="list-disc pl-4 space-y-0.5 text-[10.5px] text-slate-300">
            <li v-for="(p, idx) in routeResult.good_samaritan_receipt.protections" :key="idx">{{ p }}</li>
          </ul>
        </div>
      </div>
    </div>
  </section>
</template>