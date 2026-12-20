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

function handleSocketMessage(msg) {
  if (msg.event === "INIT_STATE") {
    dispatches.value = msg.dispatches || [];
    if (msg.hospitals?.length) hospitals.value = msg.hospitals;
  } else if (msg.event === "NEW_DISPATCH") {
    dispatches.value = [msg.dispatch, ...dispatches.value.filter((d) => d.dispatch_id !== msg.dispatch.dispatch_id)];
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
  <div class="h-screen flex flex-col bg-slate-950 text-slate-100">
    <!-- Top Bar -->
    <header class="h-14 px-4 bg-slate-950 border-b border-slate-800 flex items-center justify-between shrink-0">
      <div class="flex items-center gap-3">
        <div class="w-8 h-8 rounded-lg bg-gradient-to-br from-rose-500 to-amber-500 flex items-center justify-center font-black text-slate-950 text-sm shadow-lg shadow-rose-900/30">
          GR
        </div>
        <div>
          <div class="flex items-center gap-2">
            <h1 class="text-base font-bold tracking-tight text-white">GoldenRoute</h1>
            <span class="text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full bg-rose-500/15 text-rose-300 border border-rose-500/30">
              Theme 3 · Golden Hour Care
            </span>
          </div>
          <p class="text-[11px] text-slate-400">
            Capability-Matched Trauma Routing (T_effective = T_drive + P_capability + B_load) &amp; Live ER Handshake
          </p>
        </div>
      </div>

      <!-- View Switcher -->
      <div class="flex items-center gap-1 bg-slate-900 p-1 rounded-xl border border-slate-800 text-xs font-semibold">
        <button
          @click="viewMode = 'split'"
          :class="viewMode === 'split' ? 'bg-emerald-600 text-white' : 'text-slate-400 hover:text-white'"
          class="px-3 py-1 rounded-lg transition"
        >
          Split-Screen Demo
        </button>
        <button
          @click="viewMode = 'bystander'"
          :class="viewMode === 'bystander' ? 'bg-rose-600 text-white' : 'text-slate-400 hover:text-white'"
          class="px-3 py-1 rounded-lg transition"
        >
          Bystander PWA
        </button>
        <button
          @click="viewMode = 'er'"
          :class="viewMode === 'er' ? 'bg-sky-600 text-white' : 'text-slate-400 hover:text-white'"
          class="px-3 py-1 rounded-lg transition"
        >
          ER Console
        </button>
      </div>
    </header>

    <!-- Workspace -->
    <main class="flex-1 min-h-0 p-3">
      <div
        :class="viewMode === 'split' ? 'grid grid-cols-1 lg:grid-cols-2 gap-3 h-full' : 'h-full max-w-4xl mx-auto'"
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