<script setup lang="ts">
// Element Plus 全局中文环境（T29 约定：所有日期、分页、空态文案统一走 zh-cn）。
import zhCn from 'element-plus/es/locale/lang/zh-cn'
</script>

<template>
  <el-config-provider :locale="zhCn">
    <router-view />
  </el-config-provider>
</template>
