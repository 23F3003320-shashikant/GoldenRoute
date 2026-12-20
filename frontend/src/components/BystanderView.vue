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
  voiceTranscript.value = "Listening (say: head injury, bleeding, unconscious, breathing)...";

  rec.onresult = (event) => {
    const text = event.results[0][0].transcript.toLowerCase();
    voiceTranscript.value = `Voice captured: "${text}"`;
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
  <section class="h-full flex flex-col bento-glass rounded-3xl overflow-hidden">
    <!-- Panel Header -->
    <div class="px-5 py-3.5 border-b border-white/[0.07] bg-white/[0.02] flex items-center justify-between gap-3 shrink-0">
      <div class="min-w-0">
        <div class="flex items-center gap-2">
          <span class="px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider rounded-full bg-rose-500/15 text-rose-300 border border-rose-500/30">
            Field / 108 PWA
          </span>
          <h2 class="text-sm font-bold text-white truncate">1-Tap SOS &amp; Rapid Trauma Triage</h2>
        </div>
        <p class="text-[11px] text-slate-400 truncate mt-0.5">{{ gpsStatus }}</p>
      </div>

      <button
        @click="captureLiveGps"
        class="px-3 py-1.5 rounded-xl text-[11px] font-semibold bg-white/[0.05] hover:bg-white/[0.1] text-sky-300 border border-white/[0.1] flex items-center gap-1.5 shrink-0 transition"
      >
        <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a2 2 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
          <path stroke-linecap="round" stroke-linejoin="round" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
        </svg>
        Live GPS
      </button>
    </div>

    <!-- Scrollable Bento Content -->
    <div class="flex-1 overflow-y-auto p-4 space-y-4">
      <!-- Step 1: Location Selector -->
      <div class="bento-subcard rounded-2xl p-3 space-y-2">
        <div class="flex items-center justify-between">
          <label class="text-[10.5px] font-bold uppercase tracking-wider text-slate-400">
            01 · Crash Corridor Coordinates
          </label>
          <span class="font-mono text-[10.5px] text-emerald-300/90">
            {{ crashLat.toFixed(4) }}, {{ crashLon.toFixed(4) }}
          </span>
        </div>
        <select
          v-model="selectedPresetId"
          @change="applyPreset"
          class="w-full rounded-xl bg-[#070b14] border border-white/[0.1] px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-emerald-400/60 transition"
        >
          <option v-for="p in presets" :key="p.id" :value="p.id">{{ p.label }}</option>
        </select>
      </div>

      <!-- Step 2: 4-Card Bento Triage Grid -->
      <div class="space-y-2.5">
        <div class="flex items-center justify-between gap-2">
          <span class="text-[10.5px] font-bold uppercase tracking-wider text-slate-400">
            02 · 15-Sec Visual / Voice Triage
          </span>
          <div class="flex items-center gap-1.5">
            <button
              @click="startVoiceTriage"
              :class="voiceListening ? 'bg-rose-500 text-white border-rose-400 animate-pulse' : 'bg-white/[0.05] hover:bg-white/[0.1] text-slate-200 border-white/[0.1]'"
              class="px-2.5 py-1 rounded-lg text-[11px] font-semibold border flex items-center gap-1.5 transition"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
              {{ voiceListening ? "Listening..." : "Voice" }}
            </button>
            <button
              @click="triggerPanicSkip"
              :class="skippedInPanic ? 'bg-amber-500 text-slate-950 border-amber-400' : 'bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border-amber-500/25'"
              class="px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition"
            >
              Panic Skip
            </button>
          </div>
        </div>

        <p
          v-if="voiceTranscript"
          class="text-[11px] text-sky-200 bg-sky-500/10 border border-sky-400/25 rounded-xl px-3 py-1.5"
        >
          {{ voiceTranscript }}
        </p>

        <div class="grid grid-cols-2 gap-2.5">
          <!-- Card 1: Unconscious -->
          <button
            @click="toggleSymptom('unconscious')"
            :class="unconscious
              ? 'bg-gradient-to-br from-rose-500/25 to-rose-950/40 border-rose-500/70 shadow-[0_0_24px_-8px_rgba(244,63,94,0.65)]'
              : 'bg-white/[0.03] border-white/[0.08] hover:bg-white/[0.06]'"
            class="group p-3 rounded-2xl border text-left transition-all flex items-start gap-2.5"
          >
            <div :class="unconscious ? 'bg-rose-500 text-white' : 'bg-white/[0.06] text-slate-400'" class="w-8 h-8 rounded-xl flex items-center justify-center shrink-0 transition">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </div>
            <div class="min-w-0">
              <div class="text-xs font-bold text-white">Unconscious</div>
              <div class="text-[10.5px] text-slate-400 leading-tight mt-0.5">Hosh mein nahi hai</div>
            </div>
          </button>

          <!-- Card 2: Heavy Bleeding -->
          <button
            @click="toggleSymptom('bleeding')"
            :class="heavyBleeding
              ? 'bg-gradient-to-br from-rose-500/25 to-rose-950/40 border-rose-500/70 shadow-[0_0_24px_-8px_rgba(244,63,94,0.65)]'
              : 'bg-white/[0.03] border-white/[0.08] hover:bg-white/[0.06]'"
            class="group p-3 rounded-2xl border text-left transition-all flex items-start gap-2.5"
          >
            <div :class="heavyBleeding ? 'bg-rose-500 text-white' : 'bg-white/[0.06] text-slate-400'" class="w-8 h-8 rounded-xl flex items-center justify-center shrink-0 transition">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 3.25C12 3.25 6 10 6 14.25a6 6 0 0012 0C18 10 12 3.25 12 3.25z" />
              </svg>
            </div>
            <div class="min-w-0">
              <div class="text-xs font-bold text-white">Heavy Bleeding</div>
              <div class="text-[10.5px] text-slate-400 leading-tight mt-0.5">Active blood loss</div>
            </div>
          </button>

          <!-- Card 3: Head/Neck/Chest -->
          <button
            @click="toggleSymptom('head')"
            :class="headNeckChest
              ? 'bg-gradient-to-br from-rose-500/25 to-rose-950/40 border-rose-500/70 shadow-[0_0_24px_-8px_rgba(244,63,94,0.65)]'
              : 'bg-white/[0.03] border-white/[0.08] hover:bg-white/[0.06]'"
            class="group p-3 rounded-2xl border text-left transition-all flex items-start gap-2.5"
          >
            <div :class="headNeckChest ? 'bg-rose-500 text-white' : 'bg-white/[0.06] text-slate-400'" class="w-8 h-8 rounded-xl flex items-center justify-center shrink-0 transition">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01M5.07 19h13.86c1.54 0 2.5-1.67 1.73-3L13.73 4c-.77-1.33-2.69-1.33-3.46 0L3.34 16c-.77 1.33.19 3 1.73 3z" />
              </svg>
            </div>
            <div class="min-w-0">
              <div class="text-xs font-bold text-white">Head / Neck</div>
              <div class="text-[10.5px] text-slate-400 leading-tight mt-0.5">Sir, gardan, chest</div>
            </div>
          </button>

          <!-- Card 4: Breathing Trouble -->
          <button
            @click="toggleSymptom('breathing')"
            :class="breathingTrouble
              ? 'bg-gradient-to-br from-rose-500/25 to-rose-950/40 border-rose-500/70 shadow-[0_0_24px_-8px_rgba(244,63,94,0.65)]'
              : 'bg-white/[0.03] border-white/[0.08] hover:bg-white/[0.06]'"
            class="group p-3 rounded-2xl border text-left transition-all flex items-start gap-2.5"
          >
            <div :class="breathingTrouble ? 'bg-rose-500 text-white' : 'bg-white/[0.06] text-slate-400'" class="w-8 h-8 rounded-xl flex items-center justify-center shrink-0 transition">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
              </svg>
            </div>
            <div class="min-w-0">
              <div class="text-xs font-bold text-white">Breathing Issue</div>
              <div class="text-[10.5px] text-slate-400 leading-tight mt-0.5">Saans mein takleef</div>
            </div>
          </button>
        </div>

        <!-- Secondary AMBER Toggle -->
        <button
          @click="toggleSymptom('fracture')"
          :class="deepWoundOrFracture ? 'bg-amber-500/15 border-amber-400/60 text-amber-100' : 'bg-white/[0.03] border-white/[0.08] text-slate-300 hover:bg-white/[0.06]'"
          class="w-full px-3.5 py-2 rounded-xl border text-xs transition flex items-center justify-between"
        >
          <span><b>Deep Wound / Fracture</b> <span class="text-slate-400">(Conscious · AMBER Tier)</span></span>
          <span
            :class="deepWoundOrFracture ? 'bg-amber-400 text-slate-950' : 'bg-white/[0.08] text-slate-400'"
            class="text-[10px] font-bold px-2 py-0.5 rounded-md"
          >
            {{ deepWoundOrFracture ? "ACTIVE" : "OFF" }}
          </span>
        </button>
      </div>

      <!-- Step 3: Capability-Matched Decision Bento Card -->
      <div v-if="routeResult" class="space-y-3.5">
        <div
          class="rounded-2xl p-3.5 border space-y-3 relative overflow-hidden"
          :class="{
            'bg-gradient-to-br from-rose-950/60 via-[#0d1220] to-[#080c16] border-rose-500/40': routeResult.triage.tier === 'RED',
            'bg-gradient-to-br from-amber-950/50 via-[#0d1220] to-[#080c16] border-amber-500/40': routeResult.triage.tier === 'AMBER',
            'bg-gradient-to-br from-emerald-950/50 via-[#0d1220] to-[#080c16] border-emerald-500/40': routeResult.triage.tier === 'GREEN',
          }"
        >
          <div class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2">
              <span
                :class="{
                  'bg-rose-500 text-white': routeResult.triage.tier === 'RED',
                  'bg-amber-400 text-slate-950': routeResult.triage.tier === 'AMBER',
                  'bg-emerald-400 text-slate-950': routeResult.triage.tier === 'GREEN',
                }"
                class="px-2.5 py-0.5 rounded-full text-[10px] font-extrabold tracking-wider"
              >
                {{ routeResult.triage.tier }} TIER
              </span>
              <span class="text-[11px] font-medium text-slate-300">Definitive Care Match</span>
            </div>
            <span v-if="loading" class="text-[10px] font-mono text-sky-400 animate-pulse">Recalculating...</span>
          </div>

          <p class="text-[11.5px] text-slate-300 leading-relaxed">{{ routeResult.triage.reason }}</p>

          <!-- Rank #1 Hospital Hero Box -->
          <div class="rounded-xl bg-black/45 border border-emerald-500/35 p-3 flex items-center justify-between gap-3">
            <div class="min-w-0">
              <div class="text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                Rank #1 · {{ routeResult.routing.recommended.type }}
              </div>
              <div class="text-sm font-extrabold text-white mt-0.5 truncate">
                {{ routeResult.routing.recommended.name }}
              </div>
              <div class="text-[11px] text-slate-400 mt-1 font-mono">
                T_eff {{ routeResult.routing.recommended.effective_time_min }}m =
                {{ routeResult.routing.recommended.drive_time_min }}m drive +
                {{ routeResult.routing.recommended.load_buffer_min }}m load
              </div>
            </div>
            <div class="text-right shrink-0 pl-2 border-l border-white/[0.08]">
              <div class="text-xl font-extrabold font-mono text-emerald-400 leading-none">
                {{ routeResult.routing.recommended.drive_time_min }}<span class="text-xs font-semibold ml-0.5">m</span>
              </div>
              <div class="text-[10px] text-slate-400 mt-1">{{ routeResult.routing.recommended.distance_km }} km</div>
            </div>
          </div>

          <!-- Hospital Ping-Pong Avoided Highlight -->
          <div
            v-if="routeResult.routing.nearest_skipped"
            class="rounded-xl bg-rose-500/10 border border-rose-500/30 p-3 text-[11px] flex items-start justify-between gap-3"
          >
            <div class="space-y-0.5">
              <div class="font-bold text-rose-300">Hospital Ping-Pong Prevented</div>
              <p class="text-slate-300 leading-snug">
                Skipped closer <b>{{ routeResult.routing.nearest_skipped.name }}</b>
                ({{ routeResult.routing.nearest_skipped.drive_time_min }}m) — lacks
                <span class="text-rose-200 font-semibold">{{ routeResult.routing.nearest_skipped.missing_capabilities.join(", ") }}</span>.
              </p>
            </div>
            <span class="shrink-0 px-2.5 py-1 rounded-lg bg-emerald-500/20 border border-emerald-400/30 text-emerald-300 font-mono font-bold text-[11px]">
              -{{ routeResult.routing.transfer_saved_min }}m
            </span>
          </div>
        </div>

        <!-- Interactive Map -->
        <RouteMap :result="routeResult" />

        <!-- Primary Action Bar -->
        <div class="grid grid-cols-1 sm:grid-cols-5 gap-2.5">
          <button
            @click="sendPreArrivalAlert"
            :disabled="dispatching"
            class="sm:col-span-3 py-3 px-4 rounded-xl text-xs font-extrabold text-white btn-glow-emerald disabled:opacity-50"
          >
            {{ dispatching ? "Syncing with ER Console..." : "Confirm Route & Push ER Alert" }}
          </button>

          <a
            :href="'sms:108?body=' + encodeURIComponent(routeResult.offline_sms_payload)"
            class="sm:col-span-2 py-3 px-3 rounded-xl text-xs font-bold bg-white/[0.05] hover:bg-white/[0.1] text-amber-300 border border-amber-400/25 text-center transition"
          >
            Dead-Zone SMS (108)
          </a>
        </div>

        <!-- Confirmed ER Handshake Toast -->
        <div
          v-if="lastDispatchedId && acknowledgedIds.includes(lastDispatchedId)"
          class="rounded-2xl bg-emerald-500/15 border border-emerald-400/40 px-3.5 py-2.5 text-xs text-emerald-200 font-semibold flex items-center gap-2"
        >
          <svg class="w-4 h-4 text-emerald-400 shrink-0" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
          </svg>
          <span>ER Bay Ready Confirmed (<span class="font-mono">{{ lastDispatchedId }}</span>)</span>
        </div>

        <!-- Compact 2-Column Bento: First-Aid + Good Samaritan Card -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div class="bento-subcard rounded-2xl p-3 space-y-2">
            <div class="text-[11px] font-bold uppercase tracking-wider text-sky-400">Immediate First-Aid</div>
            <ul class="space-y-1.5 text-[11px] text-slate-300 leading-snug">
              <li v-for="(step, idx) in routeResult.triage.first_aid_steps" :key="idx" class="flex gap-2">
                <span class="text-sky-400 font-bold">•</span>
                <span>{{ step }}</span>
              </li>
            </ul>
          </div>

          <div class="rounded-2xl p-3 bg-indigo-500/[0.08] border border-indigo-400/25 space-y-2">
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] font-bold uppercase tracking-wider text-indigo-300">Sec 134A Protection</span>
              <span class="font-mono text-[10px] px-1.5 py-0.5 rounded bg-indigo-500/20 text-indigo-200">
                {{ routeResult.good_samaritan_receipt.incident_id }}
              </span>
            </div>
            <p class="text-[10.5px] font-semibold text-slate-200 leading-snug">
              {{ routeResult.good_samaritan_receipt.law_reference }}
            </p>
            <ul class="space-y-1 text-[10.5px] text-slate-300 leading-snug">
              <li v-for="(p, idx) in routeResult.good_samaritan_receipt.protections" :key="idx">• {{ p }}</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>