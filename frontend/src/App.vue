<script setup>
import { onMounted } from 'vue';
import Sidebar from './components/Sidebar.vue';
import ChatView from './components/ChatView.vue';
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
    <ChatView />
    <div v-if="store.toast" class="toast">{{ store.toast }}</div>
  </div>
</template>
