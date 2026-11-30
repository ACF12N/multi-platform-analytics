<script setup>
import { onMounted } from 'vue';
import Sidebar from './components/Sidebar.vue';
import ChatView from './components/ChatView.vue';
import { loadSessions, loadSuggestions, store } from './store';

onMounted(() => {
  loadSessions();
  loadSuggestions();
});
</script>

<template>
  <div class="layout">
    <Sidebar />
    <ChatView />
    <div v-if="store.toast" class="toast">{{ store.toast }}</div>
  </div>
</template>
