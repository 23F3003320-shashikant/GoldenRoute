<script setup>
import { acknowledgeDispatch, updateHospitalLoad } from "../services/api";

defineProps({
  dispatches: { type: Array, required: true },
  hospitals: { type: Array, required: true },
  wsConnected: { type: Boolean, default: false },
});

async function handleAck(dispatchId) {
  await acknowledgeDispatch(dispatchId);
}

async function setLoad(hospitalId, status) {
  await updateHospitalLoad(hospitalId, status);
}
</script>

<template>
  <section class="h-full flex flex-col bg-slate-900/70 border border-slate-800 rounded-2xl overflow-hidden">
    <!-- ER Console Header -->
    <div class="px-4 py-3 bg-slate-950 border-b border-slate-800 flex items-center justify-between shrink-0">
      <div>
        <div class="flex items-center gap-2">
          <span class="px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider rounded bg-sky-500/20 text-sky-300 border border-sky-500/40">
            Hospital ER Console
          </span>
          <h2 class="text-sm font-bold text-white">Live Pre-Arrival Handshake &amp; Load Status</h2>
        </div>
        <p class="text-[11px] text-slate-400 mt-0.5">Real-time WebSocket feed for trauma bay readiness</p>
      </div>
      <span
        :class="wsConnected ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40' : 'bg-rose-500/15 text-rose-300 border-rose-500/40'"
        class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold border"
      >
        <span :class="wsConnected ? 'bg-emerald-400' : 'bg-rose-400'" class="w-2 h-2 rounded-full"></span>
        {{ wsConnected ? "WebSocket Live" : "Reconnecting..." }}
      </span>
    </div>

    <div class="flex-1 overflow-y-auto p-4 space-y-4">
      <!-- Live Incoming Pre-Arrival Alerts -->
      <div class="space-y-2.5">
        <div class="flex items-center justify-between">
          <h3 class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Incoming Trauma Pre-Arrival Alerts ({{ dispatches.length }})
          </h3>
        </div>

        <div
          v-if="dispatches.length === 0"
          class="rounded-xl border border-dashed border-slate-700 bg-slate-950/50 p-6 text-center text-xs text-slate-400"
        >
          No active dispatches yet. Confirm a route on the left <b>Bystander / 108 PWA</b> to trigger a live pre-arrival ER alert here.
        </div>

        <div
          v-for="d in dispatches"
          :key="d.dispatch_id"
          :class="[
            d.tier === 'RED' && d.status !== 'ER_BAY_READY' ? 'alert-flash border-rose-500 bg-rose-950/30' : 'border-slate-700 bg-slate-950/90'
          ]"
          class="rounded-xl border p-3.5 space-y-2.5 transition"
        >
          <div class="flex items-start justify-between gap-2">
            <div>
              <div class="flex items-center gap-2">
                <span
                  :class="{
                    'bg-rose-600 text-white': d.tier === 'RED',
                    'bg-amber-500 text-slate-950': d.tier === 'AMBER',
                    'bg-emerald-500 text-slate-950': d.tier === 'GREEN',
                  }"
                  class="px-2 py-0.5 rounded text-[10px] font-extrabold uppercase"
                >
                  {{ d.tier }} TRAUMA
                </span>
                <span class="font-mono text-xs text-sky-400 font-bold">{{ d.dispatch_id }}</span>
              </div>
              <div class="text-sm font-bold text-white mt-1">{{ d.hospital_name }}</div>
            </div>

            <div class="text-right shrink-0">
              <div class="text-lg font-extrabold text-emerald-400">{{ d.eta_min }} min</div>
              <div class="text-[10px] text-slate-400">ETA ({{ d.distance_km }} km)</div>
            </div>
          </div>

          <div class="flex flex-wrap gap-1.5">
            <span
              v-for="(sym, i) in d.symptoms"
              :key="i"
              class="text-[10.5px] px-2 py-0.5 rounded-md bg-slate-800 text-rose-200 border border-slate-700"
            >
              {{ sym }}
            </span>
          </div>

          <div class="bg-slate-900/90 border border-slate-800 rounded-lg p-2.5 space-y-1">
            <div class="text-[10.5px] font-bold uppercase text-amber-300">Pre-Arrival ER Prep Actions</div>
            <div v-for="(item, i) in d.er_prep_checklist" :key="i" class="text-[11px] text-slate-200">
              • {{ item }}
            </div>
          </div>

          <div v-if="d.skipped_clinic_name" class="text-[11px] text-emerald-300">
            Direct trauma routing skipped <b>{{ d.skipped_clinic_name }}</b> (saved ~{{ d.transfer_saved_min }} min secondary transfer).
          </div>

          <div class="flex items-center justify-between pt-1">
            <span class="text-[11px] text-slate-400">
              GPS: {{ d.crash.lat.toFixed(4) }}, {{ d.crash.lon.toFixed(4) }}
            </span>
            <button
              v-if="d.status !== 'ER_BAY_READY'"
              @click="handleAck(d.dispatch_id)"
              class="px-3 py-1.5 rounded-lg text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white transition"
            >
              Acknowledge &amp; Bay Ready
            </button>
            <span
              v-else
              class="px-2.5 py-1 rounded-lg text-[11px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
            >
              ER BAY READY (SYNCED)
            </span>
          </div>
        </div>
      </div>

      <!-- Live Hospital ER Load Status Toggle (B_load in formula) -->
      <div class="bg-slate-950 border border-slate-800 rounded-xl p-3 space-y-2.5">
        <div>
          <h3 class="text-xs font-bold text-white">Live ER Load Control (Formula Buffer B_load)</h3>
          <p class="text-[11px] text-slate-400">
            Toggle any Trauma Centre to <b>DIVERT (+45m)</b> to watch the Bystander route switch live.
          </p>
        </div>

        <div class="space-y-2">
          <div
            v-for="h in hospitals.filter((x) => x.capabilities.ct_scan || x.capabilities.xray_ortho)"
            :key="h.id"
            class="flex items-center justify-between gap-2 p-2 rounded-lg bg-slate-900 border border-slate-800"
          >
            <div class="min-w-0">
              <div class="text-xs font-semibold text-slate-100 truncate">{{ h.name }}</div>
              <div class="text-[10px] text-slate-400">
                {{ h.type }} ·
                <span v-if="h.capabilities.ct_scan" class="text-emerald-400">CT · ICU · Blood</span>
                <span v-else class="text-amber-300">24x7 Ortho (No CT)</span>
              </div>
            </div>
            <div class="flex gap-1 shrink-0">
              <button
                @click="setLoad(h.id, 'GREEN')"
                :class="h.load_status === 'GREEN' ? 'bg-emerald-600 text-white' : 'bg-slate-800 text-slate-400'"
                class="px-2 py-1 rounded text-[10px] font-bold transition"
              >
                OK (0m)
              </button>
              <button
                @click="setLoad(h.id, 'BUSY')"
                :class="h.load_status === 'BUSY' ? 'bg-amber-500 text-slate-950' : 'bg-slate-800 text-slate-400'"
                class="px-2 py-1 rounded text-[10px] font-bold transition"
              >
                BUSY (+10m)
              </button>
              <button
                @click="setLoad(h.id, 'DIVERT')"
                :class="h.load_status === 'DIVERT' ? 'bg-rose-600 text-white' : 'bg-slate-800 text-slate-400'"
                class="px-2 py-1 rounded text-[10px] font-bold transition"
              >
                DIVERT (+45m)
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>