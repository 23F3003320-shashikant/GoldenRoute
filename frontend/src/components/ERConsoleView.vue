<script setup>
import { computed } from "vue";
import { acknowledgeDispatch, updateHospitalLoad } from "../services/api";

const props = defineProps({
  dispatches: { type: Array, required: true },
  hospitals: { type: Array, required: true },
  wsConnected: { type: Boolean, default: false },
});

const readyCount = computed(() => props.dispatches.filter((d) => d.status === "ER_BAY_READY").length);
const totalMinutesSaved = computed(() =>
  Math.round(props.dispatches.reduce((acc, d) => acc + (d.transfer_saved_min || 0), 0))
);

async function handleAck(dispatchId) {
  await acknowledgeDispatch(dispatchId);
}

async function setLoad(hospitalId, status) {
  await updateHospitalLoad(hospitalId, status);
}
</script>

<template>
  <section class="h-full flex flex-col bento-glass rounded-3xl overflow-hidden">
    <!-- Console Header -->
    <div class="px-5 py-3.5 border-b border-white/[0.07] bg-white/[0.02] flex items-center justify-between gap-3 shrink-0">
      <div>
        <div class="flex items-center gap-2">
          <span class="px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider rounded-full bg-sky-500/15 text-sky-300 border border-sky-400/30">
            Hospital ER Console
          </span>
          <h2 class="text-sm font-bold text-white">Pre-Arrival Trauma Handshake</h2>
        </div>
        <p class="text-[11px] text-slate-400 mt-0.5">Live WebSocket telemetry for trauma bay activation</p>
      </div>

      <span
        :class="wsConnected ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border-rose-500/30'"
        class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-semibold border shrink-0"
      >
        <span :class="wsConnected ? 'bg-emerald-400' : 'bg-rose-400'" class="w-2 h-2 rounded-full"></span>
        {{ wsConnected ? "Live Stream" : "Offline" }}
      </span>
    </div>

    <!-- Scrollable Operations Body -->
    <div class="flex-1 overflow-y-auto p-4 space-y-4">
      <!-- Top Mini Bento KPI Strip -->
      <div class="grid grid-cols-3 gap-2.5">
        <div class="bento-subcard rounded-2xl p-3">
          <div class="text-[10px] uppercase tracking-wider text-slate-400 font-semibold">Incoming</div>
          <div class="text-xl font-extrabold font-mono text-white mt-0.5">{{ dispatches.length }}</div>
        </div>
        <div class="bento-subcard rounded-2xl p-3">
          <div class="text-[10px] uppercase tracking-wider text-slate-400 font-semibold">Bays Ready</div>
          <div class="text-xl font-extrabold font-mono text-emerald-400 mt-0.5">{{ readyCount }}</div>
        </div>
        <div class="bento-subcard rounded-2xl p-3">
          <div class="text-[10px] uppercase tracking-wider text-slate-400 font-semibold">Ping-Pong Saved</div>
          <div class="text-xl font-extrabold font-mono text-sky-300 mt-0.5">{{ totalMinutesSaved }}m</div>
        </div>
      </div>

      <!-- Incoming Trauma Feed -->
      <div class="space-y-2.5">
        <div class="flex items-center justify-between">
          <h3 class="text-[10.5px] font-bold uppercase tracking-wider text-slate-400">
            Live Pre-Arrival Queue
          </h3>
          <span class="text-[10px] font-mono text-slate-500">WS /ws/er</span>
        </div>

        <div
          v-if="dispatches.length === 0"
          class="rounded-2xl border border-dashed border-white/[0.12] bg-white/[0.02] p-7 text-center space-y-1.5"
        >
          <div class="w-10 h-10 rounded-2xl bg-sky-500/10 border border-sky-400/25 text-sky-400 mx-auto flex items-center justify-center mb-2">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
            </svg>
          </div>
          <div class="text-xs font-semibold text-slate-200">Standby for Trauma Dispatches</div>
          <p class="text-[11px] text-slate-400 max-w-xs mx-auto">
            Click <b>Confirm Route &amp; Push ER Alert</b> on the Bystander PWA to flash a live pre-arrival card here.
          </p>
        </div>

        <TransitionGroup name="dispatch" tag="div" class="space-y-3">
          <div
            v-for="d in dispatches"
            :key="d.dispatch_id"
            :class="[
              d.tier === 'RED' && d.status !== 'ER_BAY_READY'
                ? 'alert-flash border-rose-500/70 bg-gradient-to-br from-rose-950/55 via-[#0d1220] to-[#080c16]'
                : 'border-white/[0.1] bg-[#0b101d]/90'
            ]"
            class="rounded-2xl border p-4 space-y-3 transition-all"
          >
            <div class="flex items-start justify-between gap-3">
              <div>
                <div class="flex items-center gap-2">
                  <span
                    :class="{
                      'bg-rose-500 text-white': d.tier === 'RED',
                      'bg-amber-400 text-slate-950': d.tier === 'AMBER',
                      'bg-emerald-400 text-slate-950': d.tier === 'GREEN',
                    }"
                    class="px-2 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wide"
                  >
                    {{ d.tier }} TRAUMA
                  </span>
                  <span class="font-mono text-xs text-sky-400 font-bold">{{ d.dispatch_id }}</span>
                </div>
                <div class="text-sm font-extrabold text-white mt-1">{{ d.hospital_name }}</div>
              </div>

              <div class="text-right shrink-0 bg-black/40 border border-white/[0.08] rounded-xl px-3 py-1.5">
                <div class="text-lg font-extrabold font-mono text-emerald-400 leading-none">{{ d.eta_min }}m</div>
                <div class="text-[10px] text-slate-400 mt-0.5">{{ d.distance_km }} km ETA</div>
              </div>
            </div>

            <div class="flex flex-wrap gap-1.5">
              <span
                v-for="(sym, i) in d.symptoms"
                :key="i"
                class="text-[10.5px] font-medium px-2.5 py-0.5 rounded-full bg-rose-500/15 text-rose-200 border border-rose-500/25"
              >
                {{ sym }}
              </span>
            </div>

            <div class="rounded-xl bg-black/35 border border-white/[0.07] p-3 space-y-1.5">
              <div class="text-[10px] font-bold uppercase tracking-wider text-amber-300">
                Pre-Arrival ER Prep Protocol
              </div>
              <div
                v-for="(item, i) in d.er_prep_checklist"
                :key="i"
                class="text-[11px] text-slate-200 flex items-center gap-2"
              >
                <span class="w-1.5 h-1.5 rounded-full bg-amber-400 shrink-0"></span>
                <span>{{ item }}</span>
              </div>
            </div>

            <div
              v-if="d.skipped_clinic_name"
              class="text-[11px] text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 rounded-xl px-3 py-1.5"
            >
              Bypassed <b>{{ d.skipped_clinic_name }}</b> · saved <b>~{{ d.transfer_saved_min }} min</b> transfer delay.
            </div>

            <div class="flex items-center justify-between pt-1">
              <span class="font-mono text-[10.5px] text-slate-400">
                GPS {{ d.crash.lat.toFixed(4) }}, {{ d.crash.lon.toFixed(4) }}
              </span>

              <button
                v-if="d.status !== 'ER_BAY_READY'"
                @click="handleAck(d.dispatch_id)"
                class="px-3.5 py-1.5 rounded-xl text-xs font-bold btn-glow-emerald text-white"
              >
                Acknowledge &amp; Bay Ready
              </button>
              <span
                v-else
                class="px-3 py-1 rounded-xl text-[11px] font-bold bg-emerald-500/15 text-emerald-300 border border-emerald-400/35"
              >
                ER BAY READY · SYNCED
              </span>
            </div>
          </div>
        </TransitionGroup>
      </div>

      <!-- Live Hospital ER Load Control Matrix -->
      <div class="bento-subcard rounded-2xl p-3.5 space-y-3">
        <div class="flex items-center justify-between gap-2">
          <div>
            <h3 class="text-xs font-bold text-white">Live Trauma Capacity Control</h3>
            <p class="text-[11px] text-slate-400">
              Switch any centre to <b>DIVERT (+45m)</b> to trigger instant live re-routing.
            </p>
          </div>
          <span class="font-mono text-[10px] px-2 py-0.5 rounded bg-white/[0.06] text-slate-300">B_load</span>
        </div>

        <div class="space-y-2">
          <div
            v-for="h in hospitals.filter((x) => x.capabilities.ct_scan || x.capabilities.xray_ortho)"
            :key="h.id"
            class="flex items-center justify-between gap-2 p-2.5 rounded-xl bg-black/35 border border-white/[0.06]"
          >
            <div class="min-w-0">
              <div class="text-xs font-semibold text-slate-100 truncate">{{ h.name }}</div>
              <div class="text-[10px] text-slate-400 mt-0.5 flex items-center gap-1.5">
                <span>{{ h.type }}</span>
                <span>·</span>
                <span v-if="h.capabilities.ct_scan" class="text-emerald-400 font-medium">CT · ICU · Blood</span>
                <span v-else class="text-amber-300 font-medium">24x7 Ortho</span>
              </div>
            </div>

            <div class="flex items-center p-0.5 rounded-lg bg-black/50 border border-white/[0.08] shrink-0">
              <button
                @click="setLoad(h.id, 'GREEN')"
                :class="h.load_status === 'GREEN' ? 'bg-emerald-500 text-slate-950' : 'text-slate-400 hover:text-white'"
                class="px-2 py-1 rounded-md text-[10px] font-bold transition"
              >
                OK
              </button>
              <button
                @click="setLoad(h.id, 'BUSY')"
                :class="h.load_status === 'BUSY' ? 'bg-amber-400 text-slate-950' : 'text-slate-400 hover:text-white'"
                class="px-2 py-1 rounded-md text-[10px] font-bold transition"
              >
                BUSY
              </button>
              <button
                @click="setLoad(h.id, 'DIVERT')"
                :class="h.load_status === 'DIVERT' ? 'bg-rose-500 text-white' : 'text-slate-400 hover:text-white'"
                class="px-2 py-1 rounded-md text-[10px] font-bold transition"
              >
                DIVERT
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>