<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from "vue";
import BystanderView from "./components/BystanderView.vue";
import ERConsoleView from "./components/ERConsoleView.vue";
import { fetchPresets, fetchHospitals, createERWebSocket } from "./services/api";

const viewMode = ref("split"); // 'split' | 'bystander' | 'er'
const presets = ref([]);
const hospitals = ref([]);
const dispatches = ref([]);
const wsConnected = ref(false);
const loadVersion = ref(0);

let ws = null;

const acknowledgedIds = computed(() =>
  dispatches.value.filter((d) => d.status === "ER_BAY_READY").map((d) => d.dispatch_id)
);

const activeRedCount = computed(() =>
  dispatches.value.filter((d) => d.tier === "RED" && d.status !== "ER_BAY_READY").length
);

function handleSocketMessage(msg) {
  if (msg.event === "INIT_STATE") {
    dispatches.value = msg.dispatches || [];
    if (msg.hospitals?.length) hospitals.value = msg.hospitals;
  } else if (msg.event === "NEW_DISPATCH") {
    dispatches.value = [
      msg.dispatch,
      ...dispatches.value.filter((d) => d.dispatch_id !== msg.dispatch.dispatch_id),
    ];
  } else if (msg.event === "DISPATCH_ACK") {
    dispatches.value = dispatches.value.map((d) =>
      d.dispatch_id === msg.dispatch.dispatch_id ? msg.dispatch : d
    );
  } else if (msg.event === "HOSPITAL_LOAD_UPDATED") {
    hospitals.value = msg.hospitals;
    loadVersion.value += 1;
  }
}

onMounted(async () => {
  const [p, h] = await Promise.all([fetchPresets(), fetchHospitals()]);
  presets.value = p;
  hospitals.value = h;
  ws = createERWebSocket(handleSocketMessage, (status) => {
    wsConnected.value = status;
  });
});

onBeforeUnmount(() => {
  if (ws) ws.close();
});
</script>

<template>
  <div class="relative h-screen flex flex-col bg-[#05070e] bg-mesh-grid text-slate-100 overflow-hidden">
    <!-- Ambient SaaS Gradient Orbs -->
    <div class="pointer-events-none fixed inset-0 overflow-hidden z-0">
      <div class="absolute -top-36 -left-24 w-[420px] h-[420px] rounded-full bg-rose-600/15 blur-[130px]"></div>
      <div class="absolute -bottom-40 left-1/3 w-[480px] h-[480px] rounded-full bg-emerald-500/10 blur-[140px]"></div>
      <div class="absolute -top-28 -right-24 w-[420px] h-[420px] rounded-full bg-indigo-500/15 blur-[130px]"></div>
    </div>

    <!-- Floating Glass Header -->
    <header class="relative z-20 px-4 pt-3 pb-1 shrink-0">
      <div class="bento-glass rounded-2xl px-4 py-2.5 flex items-center justify-between gap-4">
        <!-- Brand Identity -->
        <div class="flex items-center gap-3 min-w-0">
          <div class="relative w-9 h-9 rounded-xl bg-gradient-to-br from-rose-500 via-amber-500 to-emerald-400 p-[1.5px] shrink-0 shadow-lg shadow-rose-500/20">
            <div class="w-full h-full rounded-[10px] bg-[#090d18] flex items-center justify-center">
              <svg class="w-5 h-5 text-emerald-400" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
              </svg>
            </div>
          </div>

          <div class="min-w-0">
            <div class="flex items-center gap-2 flex-wrap">
              <h1 class="text-base font-extrabold tracking-tight bg-gradient-to-r from-white via-slate-100 to-slate-400 bg-clip-text text-transparent">
                GoldenRoute
              </h1>
              <span class="text-[10px] font-semibold tracking-wide px-2 py-0.5 rounded-full bg-white/[0.06] text-amber-300 border border-amber-400/25">
                NH-16 ODISHA CORRIDOR
              </span>
              <span
                v-if="activeRedCount > 0"
                class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-rose-500/20 text-rose-300 border border-rose-500/40 animate-pulse"
              >
                {{ activeRedCount }} ACTIVE RED ALERT
              </span>
            </div>
            <p class="text-[11px] text-slate-400 truncate hidden sm:block">
              Minimising Total Time to Definitive Care ·
              <span class="font-mono text-slate-300">T_eff = T_drive + P_cap + B_load</span>
            </p>
          </div>
        </div>

        <!-- Right Segmented View Switcher + Live Status -->
        <div class="flex items-center gap-3 shrink-0">
          <div class="hidden xl:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white/[0.04] border border-white/[0.08] text-[11px] text-slate-300">
            <span class="relative flex h-2 w-2">
              <span
                :class="wsConnected ? 'bg-emerald-400 animate-ping' : 'bg-rose-400'"
                class="absolute inline-flex h-full w-full rounded-full opacity-75"
              ></span>
              <span
                :class="wsConnected ? 'bg-emerald-400' : 'bg-rose-500'"
                class="relative inline-flex rounded-full h-2 w-2"
              ></span>
            </span>
            <span>{{ wsConnected ? "ER Sync Live" : "Reconnecting" }}</span>
          </div>

          <div class="flex items-center p-1 rounded-xl bg-black/50 border border-white/[0.08] text-xs font-semibold">
            <button
              @click="viewMode = 'split'"
              :class="viewMode === 'split' ? 'bg-white text-slate-950 shadow-sm' : 'text-slate-400 hover:text-white'"
              class="px-3 py-1.5 rounded-lg transition-all"
            >
              Split Demo
            </button>
            <button
              @click="viewMode = 'bystander'"
              :class="viewMode === 'bystander' ? 'bg-rose-500 text-white shadow-sm' : 'text-slate-400 hover:text-white'"
              class="px-3 py-1.5 rounded-lg transition-all"
            >
              108 PWA
            </button>
            <button
              @click="viewMode = 'er'"
              :class="viewMode === 'er' ? 'bg-sky-500 text-white shadow-sm' : 'text-slate-400 hover:text-white'"
              class="px-3 py-1.5 rounded-lg transition-all"
            >
              ER Console
            </button>
          </div>
        </div>
      </div>
    </header>

    <!-- Main Bento Workspace -->
    <main class="relative z-10 flex-1 min-h-0 px-4 py-3">
      <div
        :class="viewMode === 'split' ? 'grid grid-cols-1 lg:grid-cols-2 gap-4 h-full' : 'h-full max-w-4xl mx-auto'"
      >
        <BystanderView
          v-if="viewMode === 'split' || viewMode === 'bystander'"
          :presets="presets"
          :load-version="loadVersion"
          :acknowledged-ids="acknowledgedIds"
        />
        <ERConsoleView
          v-if="viewMode === 'split' || viewMode === 'er'"
          :dispatches="dispatches"
          :hospitals="hospitals"
          :ws-connected="wsConnected"
        />
      </div>
    </main>
  </div>
</template>