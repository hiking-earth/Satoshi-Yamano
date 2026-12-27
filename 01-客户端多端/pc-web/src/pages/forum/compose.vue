<!-- 发帖页（pages/forum/compose.vue）
  职责：登录后发布论坛帖子：标题（4–60 字）、分类（推荐装备/路线分享/经验问答）、正文（10–5000 字）、
  标签（最多 5 个，空格或逗号分隔）、关联路线（可选，来自路线库）、关联装备名（可选）；提交 POST /api/forum/posts，
  成功后跳转帖子详情。未登录显示登录提示；后端敏感词/医疗宣称拦截以具体错误提示展示。 -->
<template>
  <PageShell active="forum" :version="version">
    <PageHeader icon="chat" eyebrow="NEW POST" title="发帖" desc="分享你的路线、装备经验或提问；请友善、真实、可核对，不发布广告或医疗功效宣称。">
      <template #actions>
        <AppButton variant="ghost" size="md" icon="back" @click="goForum">返回论坛</AppButton>
      </template>
    </PageHeader>

    <AppEmpty v-if="!loggedIn" title="登录后才能发帖" desc="游客可以浏览论坛内容；登录后即可发帖、评论与点赞。" cta-text="去登录 / 注册" @cta="goLogin" />

    <AppCard v-else class="compose-card">
      <view class="field">
        <text class="field-label">标题（4–60 字）</text>
        <input v-model="form.title" class="he-input" maxlength="60" placeholder="例如：周末半日轻徒步装备分享" aria-label="帖子标题" />
        <text class="cp-count">{{ form.title.trim().length }}/60</text>
      </view>
      <view class="field">
        <text class="field-label">分类</text>
        <view class="chip-row">
          <AppChip v-for="c in categories" :key="c.value" :label="c.label" :selected="form.category === c.value" @change="form.category = c.value" />
        </view>
      </view>
      <view class="field">
        <text class="field-label">正文（10–5000 字）</text>
        <textarea v-model="form.body" class="he-textarea cp-textarea" maxlength="5000" placeholder="写下完整经验、路线信息或问题，方便其他山友核对与回复。" aria-label="帖子正文" />
        <text class="cp-count">{{ form.body.trim().length }}/5000</text>
      </view>
      <view class="field">
        <text class="field-label">标签（最多 5 个，用空格或逗号分隔）</text>
        <input v-model="tagsText" class="he-input" maxlength="80" placeholder="例如：新手 轻量 雨天" aria-label="标签" />
      </view>
      <view class="cp-grid">
        <view class="field">
          <text class="field-label">关联路线（可选）</text>
          <picker :range="routeLabels" :value="routeIndex" @change="onRoutePick">
            <view class="he-input cp-picker">{{ routeLabels[routeIndex] }} ▾</view>
          </picker>
        </view>
        <view class="field">
          <text class="field-label">关联装备名（可选）</text>
          <input v-model="form.gearName" class="he-input" maxlength="80" placeholder="例如：中帮防水徒步鞋" aria-label="关联装备名" />
        </view>
      </view>
      <text v-if="form.category === 'gear' && !form.gearName.trim()" class="cp-note">「推荐装备」分类建议填写关联装备名，其他山友才能在帖子详情一键「收录到装备库」。</text>
      <text v-if="error" class="field-error">{{ error }}</text>
      <view class="cp-actions">
        <AppButton variant="primary" size="lg" icon="paperplane" :loading="saving" :disabled="!canSubmit" @click="submit">发布帖子</AppButton>
        <AppButton variant="ghost" size="lg" @click="goForum">取消</AppButton>
      </view>
    </AppCard>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showToast } from '@/components/ui/feedback';
import { createForumPost, getMeta, listRoutes } from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import { session } from '@/store/session';
import type { Route } from '@/types';

const version = ref('v0.0.3');
const loggedIn = computed(() => Boolean(session.token));
const categories = [
  { value: 'gear', label: '推荐装备' },
  { value: 'route', label: '路线分享' },
  { value: 'qa', label: '经验问答' },
];
const form = reactive({ title: '', category: 'qa', body: '', gearName: '' });
const tagsText = ref('');
const routes = ref<Route[]>([]);
const routeIndex = ref(0);
const routeLabels = computed(() => ['不关联路线', ...routes.value.map((route) => route.name)]);
const saving = ref(false);
const error = ref('');

const tagList = computed(() => tagsText.value.split(/[\s,，、]+/).map((tag) => tag.trim().slice(0, 12)).filter(Boolean).slice(0, 5));
const canSubmit = computed(() => form.title.trim().length >= 4 && form.body.trim().length >= 10 && !saving.value);

function onRoutePick(e: { detail: { value: number | string } }): void {
  routeIndex.value = Number(e.detail.value) || 0;
}
async function submit(): Promise<void> {
  if (!canSubmit.value) return;
  error.value = '';
  const title = form.title.trim();
  const body = form.body.trim();
  if (title.length < 4 || title.length > 60) { error.value = '标题需为 4–60 字'; return; }
  if (body.length < 10 || body.length > 5000) { error.value = '正文需为 10–5000 字'; return; }
  saving.value = true;
  try {
    const route = routeIndex.value > 0 ? routes.value[routeIndex.value - 1] : undefined;
    const result = await createForumPost({
      title, body, category: form.category, tags: tagList.value,
      routeId: route?.id || '', routeName: route?.name || '', gearName: form.gearName.trim(),
    });
    showToast('帖子已发布', 'success');
    navigateSafe(withQuery('/pages/forum/detail', { id: result.post.id }));
  } catch (err) {
    error.value = err instanceof Error ? err.message : '发布失败，请稍后重试';
  } finally {
    saving.value = false;
  }
}
function goForum(): void {
  navigateSafe('/pages/forum/forum');
}
function goLogin(): void {
  navigateSafe('/pages/account/account?focus=auth');
}

onLoad((options: Record<string, string> | undefined) => {
  if (options?.category && categories.some((c) => c.value === options.category)) form.category = options.category;
});
onMounted(async () => {
  void getMeta().then((meta) => { version.value = meta.version; }).catch(() => undefined);
  try {
    const data = await listRoutes();
    routes.value = data.routes || [];
  } catch { /* 路线列表加载失败不阻塞发帖 */ }
});
</script>

<style scoped>
.compose-card { display: flex; flex-direction: column; gap: 12px; max-width: 820px; }
.cp-count { font-size: 11px; color: var(--he-color-muted); align-self: flex-end; font-family: var(--he-font-mono); }
.cp-textarea { min-height: 180px !important; border-radius: 20px !important; padding: 12px 14px !important; font-size: 13.5px; line-height: 1.7; width: 100%; box-sizing: border-box; }
.cp-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.cp-picker { display: flex; align-items: center; min-height: 42px; }
.cp-note { font-size: 12px; color: var(--he-color-caution); line-height: 1.6; }
.cp-actions { display: flex; gap: 10px; flex-wrap: wrap; }
@media (max-width: 560px) { .cp-grid { grid-template-columns: 1fr; } }
</style>
