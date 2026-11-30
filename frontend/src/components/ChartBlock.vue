<script setup>
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue';
import * as echarts from 'echarts';

const props = defineProps({
  spec: { type: Object, required: true },
});

// 常见字段的中文表头（表格视图用；数值列已由后端给中文 y_names）
const FIELD_LABELS = {
  platform_name: '平台',
  order_month: '月份',
  category_name: '类目',
  product_name: '商品',
  store_name: '店铺',
  day: '日期',
  hour: '小时',
  order_status: '订单状态',
  settlement_status: '结算状态',
  member_level: '会员等级',
};

const el = ref(null);
let chart = null;

function buildOption(spec) {
  const cats = spec.data.map((r) => String(r[spec.x_field] ?? ''));

  if (spec.type === 'pie') {
    return {
      tooltip: { trigger: 'item', formatter: '{b}<br/>{c}（{d}%）' },
      legend: { bottom: 0, type: 'scroll' },
      series: [
        {
          type: 'pie',
          radius: ['35%', '62%'],
          center: ['50%', '44%'],
          data: spec.data.map((r) => ({
            name: String(r[spec.x_field] ?? ''),
            value: r[spec.y_fields[0]],
          })),
          label: { formatter: '{b}: {c}' },
        },
      ],
    };
  }

  const series = spec.y_fields.map((f, i) => ({
    name: spec.y_names[i] || f,
    type: spec.type === 'line' ? 'line' : 'bar',
    smooth: spec.type === 'line',
    barMaxWidth: 36,
    data: spec.data.map((r) => r[f]),
  }));

  const option = {
    tooltip: { trigger: 'axis' },
    legend: { bottom: 0, type: 'scroll' },
    grid: { left: 12, right: 16, top: 34, bottom: 58, containLabel: true },
    xAxis: {
      type: 'category',
      data: cats,
      axisLabel: { rotate: cats.length > 8 ? 30 : 0, hideOverlap: true },
    },
    yAxis: { type: 'value' },
    series,
  };
  if (spec.data.length > 30) {
    option.dataZoom = [{ type: 'inside' }, { type: 'slider', height: 14, bottom: 34 }];
    option.grid.bottom = 78;
  }
  return option;
}

function render() {
  if (!el.value || props.spec.type === 'table') return;
  if (!chart) chart = echarts.init(el.value);
  chart.setOption(buildOption(props.spec), true);
}

function onResize() {
  if (chart) chart.resize();
}

onMounted(() => {
  render();
  window.addEventListener('resize', onResize);
});

watch(
  () => props.spec,
  () => {
    nextTick(() => {
      if (chart) {
        chart.dispose();
        chart = null;
      }
      render();
    });
  },
  { deep: true }
);

onBeforeUnmount(() => {
  window.removeEventListener('resize', onResize);
  if (chart) chart.dispose();
});
</script>

<template>
  <div class="chart-card">
    <div class="chart-title">{{ spec.title }}</div>

    <div v-if="spec.type === 'table'" class="chart-table-wrap">
      <table class="chart-table">
        <thead>
          <tr>
            <th>{{ FIELD_LABELS[spec.x_field] || spec.x_field }}</th>
            <th v-for="(f, i) in spec.y_fields" :key="f">
              {{ spec.y_names[i] || f }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(r, i) in spec.data" :key="i">
            <td>{{ r[spec.x_field] }}</td>
            <td v-for="f in spec.y_fields" :key="f">{{ r[f] }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-else ref="el" class="chart-canvas"></div>
  </div>
</template>
