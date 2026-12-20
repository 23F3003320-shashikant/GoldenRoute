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
  <section class="h-full flex flex-col rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 shadow-sm overflow-hidden">
    <!-- Card Header -->
    <div class="px-5 py-3.5 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-3 shrink-0">
      <div>
        <h2 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
          Hospital ER Pre-Arrival Console
        </h2>
        <p class="text-xs text-zinc-500 dark:text-zinc-400">
          Live incoming trauma alerts and real-time capacity control.
        </p>
      </div>
      <span
        :class="wsConnected ? 'text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-900' : 'text-red-700 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-900'"
        class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium shrink-0"
      >
        <span :class="wsConnected ? 'bg-emerald-500' : 'bg-red-500'" class="h-1.5 w-1.5 rounded-full"></span>
        {{ wsConnected ? "Connected" : "Offline" }}
      </span>
    </div>

    <!-- Scrollable Dashboard Body -->
    <div class="flex-1 overflow-y-auto p-5 space-y-5">
      <!-- Metric Strip -->
      <div class="grid grid-cols-3 gap-3">
        <div class="rounded-lg border border-zinc-200 dark:border-zinc-800 p-3">
          <div class="text-[11px] font-medium text-zinc-500 dark:text-zinc-400">Active Alerts</div>
          <div class="text-2xl font-bold tracking-tight font-mono text-zinc-950 dark:text-zinc-50 mt-0.5">
            {{ dispatches.length }}
          </div>
        </div>
        <div class="rounded-lg border border-zinc-200 dark:border-zinc-800 p-3">
          <div class="text-[11px] font-medium text-zinc-500 dark:text-zinc-400">ER Bays Ready</div>
          <div class="text-2xl font-bold tracking-tight font-mono text-emerald-600 dark:text-emerald-400 mt-0.5">
            {{ readyCount }}
          </div>
        </div>
        <div class="rounded-lg border border-zinc-200 dark:border-zinc-800 p-3">
          <div class="text-[11px] font-medium text-zinc-500 dark:text-zinc-400">Transfer Saved</div>
          <div class="text-2xl font-bold tracking-tight font-mono text-zinc-950 dark:text-zinc-50 mt-0.5">
            {{ totalMinutesSaved }}m
          </div>
        </div>
      </div>

      <!-- Incoming Pre-Arrival Queue -->
      <div class="space-y-2.5">
        <div class="flex items-center justify-between">
          <h3 class="text-xs font-semibold text-zinc-900 dark:text-zinc-100">
            Incoming Pre-Arrival Queue
          </h3>
          <span class="font-mono text-[11px] text-zinc-400">/ws/er</span>
        </div>

        <div
          v-if="dispatches.length === 0"
          class="rounded-lg border border-dashed border-zinc-300 dark:border-zinc-800 p-6 text-center space-y-1"
        >
          <p class="text-xs font-medium text-zinc-900 dark:text-zinc-100">No incoming alerts yet</p>
          <p class="text-xs text-zinc-500 dark:text-zinc-400">
            Click <b>Confirm Route &amp; Alert ER Now</b> on the Responder panel to test the live handshake.
          </p>
        </div>

        <TransitionGroup name="dispatch" tag="div" class="space-y-3">
          <div
            v-for="d in dispatches"
            :key="d.dispatch_id"
            :class="[
              d.tier === 'RED' && d.status !== 'ER_BAY_READY'
                ? 'border-l-4 border-l-red-600 border-zinc-200 dark:border-zinc-800 bg-red-50/30 dark:bg-red-950/15'
                : 'border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950'
            ]"
            class="rounded-lg border p-4 space-y-3 shadow-sm"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="space-y-1">
                <div class="flex items-center gap-2">
                  <span
                    :class="{
                      'bg-red-600 text-white': d.tier === 'RED',
                      'bg-amber-500 text-white': d.tier === 'AMBER',
                      'bg-emerald-600 text-white': d.tier === 'GREEN',
                    }"
                    class="rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase"
                  >
                    {{ d.tier }}
                  </span>
                  <span class="font-mono text-xs font-medium text-zinc-500 dark:text-zinc-400">
                    {{ d.dispatch_id }}
                  </span>
                </div>
                <div class="text-sm font-semibold text-zinc-950 dark:text-zinc-50">
                  {{ d.hospital_name }}
                </div>
              </div>

              <div class="text-right shrink-0">
                <div class="text-lg font-bold font-mono text-zinc-950 dark:text-zinc-50 leading-none">
                  {{ d.eta_min }} min
                </div>
                <div class="text-[11px] text-zinc-500 dark:text-zinc-400 mt-0.5">
                  {{ d.distance_km }} km ETA
                </div>
              </div>
            </div>

            <div class="flex flex-wrap gap-1.5">
              <span
                v-for="(sym, i) in d.symptoms"
                :key="i"
                class="rounded-md border border-zinc-200 dark:border-zinc-800 bg-zinc-100 dark:bg-zinc-900 px-2 py-0.5 text-[11px] font-medium text-zinc-700 dark:text-zinc-300"
              >
                {{ sym }}
              </span>
            </div>

            <div class="rounded-md bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 p-2.5 space-y-1">
              <div class="text-[11px] font-semibold text-zinc-900 dark:text-zinc-100">
                ER Readiness Checklist
              </div>
              <div
                v-for="(item, i) in d.er_prep_checklist"
                :key="i"
                class="text-xs text-zinc-600 dark:text-zinc-300"
              >
                • {{ item }}
              </div>
            </div>

            <div class="flex items-center justify-between gap-2 pt-1">
              <span class="font-mono text-[11px] text-zinc-500 dark:text-zinc-400">
                GPS: {{ d.crash.lat.toFixed(4) }}, {{ d.crash.lon.toFixed(4) }}
              </span>

              <button
                v-if="d.status !== 'ER_BAY_READY'"
                @click="handleAck(d.dispatch_id)"
                class="inline-flex items-center justify-center h-8 px-3 rounded-md bg-zinc-900 hover:bg-zinc-800 dark:bg-zinc-50 dark:hover:bg-zinc-200 text-white dark:text-zinc-950 text-xs font-medium transition-colors"
              >
                Acknowledge &amp; Bay Ready
              </button>
              <span
                v-else
                class="inline-flex items-center rounded-md border border-emerald-200 dark:border-emerald-900 bg-emerald-50 dark:bg-emerald-950/40 px-2.5 py-1 text-[11px] font-semibold text-emerald-700 dark:text-emerald-400"
              >
                ER Bay Ready
              </span>
            </div>
          </div>
        </TransitionGroup>
      </div>

      <!-- Live Capacity Controls -->
      <div class="space-y-2.5 pt-2 border-t border-zinc-200 dark:border-zinc-800">
        <div>
          <h3 class="text-xs font-semibold text-zinc-900 dark:text-zinc-100">
            Trauma Centre Capacity Status
          </h3>
          <p class="text-[11px] text-zinc-500 dark:text-zinc-400">
            Set a hospital to <b>Divert (+45m)</b> to trigger automatic live re-routing.
          </p>
        </div>

        <div class="rounded-lg border border-zinc-200 dark:border-zinc-800 divide-y divide-zinc-200 dark:divide-zinc-800">
          <div
            v-for="h in hospitals.filter((x) => x.capabilities.ct_scan || x.capabilities.xray_ortho)"
            :key="h.id"
            class="flex items-center justify-between gap-3 px-3 py-2.5"
          >
            <div class="min-w-0">
              <div class="text-xs font-medium text-zinc-950 dark:text-zinc-50 truncate">
                {{ h.name }}
              </div>
              <div class="text-[11px] text-zinc-500 dark:text-zinc-400">
                {{ h.capabilities.ct_scan ? "CT · ICU · Blood Bank" : "24x7 Ortho (No CT)" }}
              </div>
            </div>

            <div class="inline-flex rounded-md bg-zinc-100 dark:bg-zinc-900 p-0.5 shrink-0">
              <button
                @click="setLoad(h.id, 'GREEN')"
                :class="h.load_status === 'GREEN' ? 'bg-white dark:bg-zinc-950 text-emerald-700 dark:text-emerald-400 shadow-sm' : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200'"
                class="rounded px-2 py-1 text-[11px] font-medium transition-all"
              >
                OK
              </button>
              <button
                @click="setLoad(h.id, 'BUSY')"
                :class="h.load_status === 'BUSY' ? 'bg-white dark:bg-zinc-950 text-amber-600 dark:text-amber-400 shadow-sm' : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200'"
                class="rounded px-2 py-1 text-[11px] font-medium transition-all"
              >
                Busy
              </button>
              <button
                @click="setLoad(h.id, 'DIVERT')"
                :class="h.load_status === 'DIVERT' ? 'bg-red-600 text-white shadow-sm' : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200'"
                class="rounded px-2 py-1 text-[11px] font-medium transition-all"
              >
                Divert
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>