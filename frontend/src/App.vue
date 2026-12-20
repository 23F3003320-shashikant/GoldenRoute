<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from "vue";
import BystanderView from "./components/BystanderView.vue";
import ERConsoleView from "./components/ERConsoleView.vue";
import { fetchPresets, fetchHospitals, createERWebSocket } from "./services/api";

// Default 1st Priority: 108 Responder App on both Mobile & Desktop
const viewMode = ref("bystander"); // 'bystander' (primary) | 'er' | 'split' (optional)
const isDark = ref(false);
const presets = ref([]);
const hospitals = ref([]);
const dispatches = ref([]);
const wsConnected = ref(false);
const loadVersion = ref(0);

let ws = null;

const acknowledgedIds = computed(() =>
  dispatches.value.filter((d) => d.status === "ER_BAY_READY").map((d) => d.dispatch_id)
);

const workspaceClass = computed(() => {
  if (viewMode.value === "split") return "grid grid-cols-1 lg:grid-cols-2 gap-4 h-full";
  if (viewMode.value === "er") return "h-full max-w-3xl mx-auto";
  return "h-full max-w-2xl mx-auto"; // Clean centered 108 App view
});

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
  <div class="h-[100dvh] flex flex-col bg-zinc-50 dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50">
    <!-- Clean Header: 108 App Primary + Optional Views -->
    <header class="h-14 px-3 lg:px-6 bg-white dark:bg-zinc-950 border-b border-zinc-200 dark:border-zinc-800 flex items-center justify-between gap-2 shrink-0">
      <!-- Brand -->
      <div class="flex items-center gap-2 min-w-0">
        <div class="w-8 h-8 rounded-md bg-zinc-900 dark:bg-zinc-50 text-white dark:text-zinc-950 flex items-center justify-center font-bold text-xs shrink-0">
          GR
        </div>
        <div class="min-w-0">
          <h1 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50 leading-none">
            GoldenRoute
          </h1>
          <span class="text-[10px] text-zinc-500 dark:text-zinc-400 hidden sm:inline">
            108 Golden Hour Trauma Routing
          </span>
        </div>
      </div>

      <!-- Primary 108 App + Optional Views -->
      <div class="inline-flex h-8 items-center rounded-lg bg-zinc-100 dark:bg-zinc-900 p-0.5 text-zinc-500 dark:text-zinc-400">
        <!-- 1st Priority -->
        <button
          @click="viewMode = 'bystander'"
          :class="viewMode === 'bystander' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm font-semibold' : 'hover:text-zinc-900 dark:hover:text-zinc-200 font-medium'"
          class="inline-flex items-center rounded-md px-3 py-1 text-xs transition-all"
        >
          108 App
        </button>

        <span class="h-3.5 w-[1px] bg-zinc-300 dark:bg-zinc-700 mx-0.5"></span>

        <!-- Optional Views -->
        <button
          @click="viewMode = 'er'"
          :class="viewMode === 'er' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm' : 'hover:text-zinc-900 dark:hover:text-zinc-200'"
          class="inline-flex items-center rounded-md px-2.5 py-1 text-xs font-medium transition-all"
        >
          ER Console
          <span
            v-if="dispatches.length > 0"
            class="ml-1.5 px-1.5 rounded-full text-[10px] font-semibold bg-red-600 text-white"
          >
            {{ dispatches.length }}
          </span>
        </button>
        <button
          @click="viewMode = 'split'"
          :class="viewMode === 'split' ? 'bg-white dark:bg-zinc-950 text-zinc-950 dark:text-zinc-50 shadow-sm' : 'hover:text-zinc-900 dark:hover:text-zinc-200'"
          class="hidden lg:inline-flex items-center rounded-md px-2.5 py-1 text-xs font-medium transition-all"
        >
          Split Demo
        </button>
      </div>

      <!-- Live Status + Theme Toggle -->
      <div class="flex items-center gap-1.5 shrink-0">
        <span
          :title="wsConnected ? 'ER Sync Live' : 'Offline'"
          class="inline-flex items-center gap-1.5 rounded-md border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 px-2 py-1 text-[11px] font-medium text-zinc-700 dark:text-zinc-300"
        >
          <span :class="wsConnected ? 'bg-emerald-500' : 'bg-red-500'" class="h-2 w-2 rounded-full"></span>
          <span class="hidden sm:inline">{{ wsConnected ? "Live" : "Offline" }}</span>
        </span>

        <button
          @click="toggleTheme"
          title="Toggle light/dark mode"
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

    <!-- Main Container -->
    <main class="flex-1 min-h-0 p-2 sm:p-3 lg:p-4">
      <div :class="workspaceClass">
        <BystanderView
          v-if="viewMode === 'bystander' || viewMode === 'split'"
          :presets="presets"
          :load-version="loadVersion"
          :acknowledged-ids="acknowledgedIds"
          :is-dark="isDark"
        />
        <ERConsoleView
          v-if="viewMode === 'er' || viewMode === 'split'"
          :dispatches="dispatches"
          :hospitals="hospitals"
          :ws-connected="wsConnected"
        />
      </div>
    </main>
  </div>
</template>