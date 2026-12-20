<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from "vue";
import BystanderView from "./components/BystanderView.vue";
import ERConsoleView from "./components/ERConsoleView.vue";
import { fetchPresets, fetchHospitals, createERWebSocket } from "./services/api";

const viewMode = ref("split"); // 'split' | 'bystander' | 'er'
const isDark = ref(false); // Clean shadcn light mode by default
const presets = ref([]);
const hospitals = ref([]);
const dispatches = ref([]);
const wsConnected = ref(false);
const loadVersion = ref(0);

let ws = null;

const acknowledgedIds = computed(() =>
  dispatches.value.filter((d) => d.status === "ER_BAY_READY").map((d) => d.dispatch_id)
);

function toggleTheme() {
  isDark.value = !isDark.value;
  document.documentElement.classList.toggle("dark", isDark.value);
}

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
  <div class="h-screen flex flex-col bg-zinc-50 dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50">
    <!-- Clean shadcn Top Navbar -->
    <header class="h-14 px-4 lg:px-6 bg-white dark:bg-zinc-950 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-4 shrink-0">
      <div class="flex items-center gap-2.5 min-w-0">
        <div class="w-8 h-8 rounded-md bg-zinc-900 dark:bg-zinc-50 text-white dark:text-zinc-950 flex items-center justify-center font-bold text-xs shrink-0">
          GR
        </div>
        <div class="min-w-0">
          <div class="flex items-center gap-2">
            <h1 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
              GoldenRoute
            </h1>
            <span class="hidden sm:inline-flex items-center rounded-md border border-zinc-200 dark:border-zinc-800 bg-zinc-100 dark:bg-zinc-900 px-2 py-0.5 text-[11px] font-medium text-zinc-600 dark:text-zinc-400">
              NH-16 Trauma Routing
            </span>
          </div>
        </div>
      </div>

      <!-- Center: shadcn Segmented Tabs -->
      <div class="inline-flex h-9 items-center justify-center rounded-lg bg-zinc-100 dark:bg-zinc-900 p-1 text-zinc-500 dark:text-zinc-400">
        <button
          @click="viewMode = 'split'"
          :class="viewMode === 'split' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm' : 'hover:text-zinc-900 dark:hover:text-zinc-200'"
          class="inline-flex items-center justify-center whitespace-nowrap rounded-md px-3 py-1 text-xs font-medium transition-all"
        >
          Split View
        </button>
        <button
          @click="viewMode = 'bystander'"
          :class="viewMode === 'bystander' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm' : 'hover:text-zinc-900 dark:hover:text-zinc-200'"
          class="inline-flex items-center justify-center whitespace-nowrap rounded-md px-3 py-1 text-xs font-medium transition-all"
        >
          Responder PWA
        </button>
        <button
          @click="viewMode = 'er'"
          :class="viewMode === 'er' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm' : 'hover:text-zinc-900 dark:hover:text-zinc-200'"
          class="inline-flex items-center justify-center whitespace-nowrap rounded-md px-3 py-1 text-xs font-medium transition-all"
        >
          ER Console
        </button>
      </div>

      <!-- Right: Live Indicator + Theme Toggle -->
      <div class="flex items-center gap-2 shrink-0">
        <div class="hidden md:inline-flex items-center gap-1.5 rounded-md border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 px-2.5 py-1 text-xs font-medium text-zinc-700 dark:text-zinc-300">
          <span
            :class="wsConnected ? 'bg-emerald-500' : 'bg-red-500'"
            class="h-2 w-2 rounded-full"
          ></span>
          {{ wsConnected ? "ER Sync Live" : "Offline" }}
        </div>

        <button
          @click="toggleTheme"
          title="Toggle theme"
          class="inline-flex h-8 w-8 items-center justify-center rounded-md border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 hover:bg-zinc-100 dark:hover:bg-zinc-900 text-zinc-700 dark:text-zinc-300 transition-colors"
        >
          <svg v-if="!isDark" class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
          </svg>
          <svg v-else class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="5" />
            <path stroke-linecap="round" d="M12 1v2m0 18v2M4.22 4.22l1.42 1.42m12.72 12.72l1.42 1.42M1 12h2m18 0h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
          </svg>
        </button>
      </div>
    </header>

    <!-- Main Workspace -->
    <main class="flex-1 min-h-0 p-3 lg:p-4">
      <div
        :class="viewMode === 'split' ? 'grid grid-cols-1 lg:grid-cols-2 gap-4 h-full' : 'h-full max-w-3xl mx-auto'"
      >
        <BystanderView
          v-if="viewMode === 'split' || viewMode === 'bystander'"
          :presets="presets"
          :load-version="loadVersion"
          :acknowledged-ids="acknowledgedIds"
          :is-dark="isDark"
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