<script setup>
import { computed } from 'vue';
import { marked } from 'marked';
import DOMPurify from 'dompurify';
import ChartBlock from './ChartBlock.vue';

const props = defineProps({
  msg: { type: Object, required: true },
});

marked.setOptions({ breaks: true });

const isAssistant = computed(() => props.msg.role === 'assistant');
const thinking = computed(
  () => isAssistant.value && !props.msg.content && !props.msg.error
);
const html = computed(() =>
  DOMPurify.sanitize(marked.parse(props.msg.content || ''))
);
</script>

<template>
  <div class="msg" :class="msg.role">
    <div class="avatar" :class="msg.role">
      {{ msg.role === 'user' ? '我' : 'AI' }}
    </div>
    <div class="bubble">
      <template v-if="msg.role === 'user'">
        <span class="user-text">{{ msg.content }}</span>
      </template>
      <template v-else>
        <div v-if="thinking" class="dots"><span></span><span></span><span></span></div>
        <div v-else class="md" v-html="html"></div>
        <div v-if="msg.error" class="msg-error">⚠ {{ msg.error }}</div>
        <ChartBlock v-for="(c, i) in msg.charts" :key="i" :spec="c" />
      </template>
    </div>
  </div>
</template>
