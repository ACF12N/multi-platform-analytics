<script setup>
import { onMounted } from 'vue';
import Sidebar from './components/Sidebar.vue';
import ChatView from './components/ChatView.vue';
import DataView from './components/DataView.vue';
import { loadSessions, loadSuggestions, loadMeta, store } from './store';

onMounted(() => {
  loadSessions();
  loadSuggestions();
  loadMeta();
});
</script>

<template>
  <div class="layout">
    <Sidebar />
    <DataView v-if="store.view === 'data'" />
    <ChatView v-else />
    <div v-if="store.toast" class="toast">{{ store.toast }}</div>
  </div>
</template>
