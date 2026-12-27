<!-- 帖子详情（pages/forum/detail.vue）
  职责：GET /api/forum/posts/{id} 展示正文、标签、关联路线/装备小卡、作者与时间；支持点赞/取消点赞（需登录）、
  评论列表与输入框（需登录）、举报（记录原因）、删除自己的评论；「推荐装备」帖提供「收录到装备库」
  （POST /api/gear/recommendations/from-post，需登录）；游客只读，互动前提示并跳转登录。 -->
<template>
  <PageShell active="forum" :version="version">
    <PageHeader icon="chat" eyebrow="FORUM POST" title="帖子详情" :desc="post ? post.categoryLabel + ' · ' + post.authorName : '查看帖子正文与评论'">
      <template #actions>
        <AppButton variant="ghost" size="md" icon="back" @click="goForum">返回论坛</AppButton>
      </template>
    </PageHeader>

    <AppSkeleton v-if="loading" variant="card" :loading="true" />
    <AppError v-else-if="error" :message="error" title="帖子加载失败" @retry="load" />
    <AppEmpty v-else-if="!post" title="帖子不存在" desc="可能已被作者删除，返回论坛看看其它帖子。" cta-text="返回论坛" @cta="goForum" />

    <template v-else>
      <AppCard class="post-card">
        <view class="pd-head">
          <view class="pd-avatar" aria-hidden="true">{{ (post.authorName || '山').slice(0, 1) }}</view>
          <view class="pd-author-wrap">
            <text class="pd-author">{{ post.authorName }}</text>
            <text class="pd-time">{{ formatTime(post.createdAt) }} · {{ post.categoryLabel }}</text>
          </view>
          <AppButton variant="ghost" size="sm" icon="notification" @click="reportPost">举报</AppButton>
        </view>
        <text class="pd-title">{{ post.title }}</text>
        <text class="pd-body" selectable="true">{{ post.body }}</text>
        <view v-if="post.tags.length" class="pd-tags">
          <text v-for="tag in post.tags" :key="tag" class="pd-tag">#{{ tag }}</text>
        </view>
        <view v-if="post.routeName || post.gearName" class="pd-ref">
          <text class="pd-ref-label">{{ post.gearName ? '关联装备' : '关联路线' }}</text>
          <text class="pd-ref-name">{{ post.gearName || post.routeName }}</text>
          <AppButton v-if="post.gearName && post.routeId" variant="ghost" size="sm" icon="map-pin" @click="openRoute">查看路线</AppButton>
        </view>
        <view v-if="post.category === 'gear' && post.gearName" class="pd-collect">
          <AppButton variant="primary" size="md" icon="gear" :loading="collecting" :disabled="collected" @click="collectToGear">{{ collected ? '已收录到装备库' : '收录到装备库' }}</AppButton>
          <text class="pd-collect-note">收录后出现在「装备 → 推荐装备库（论坛收录）」，来源显示作者与帖子入口；非平台实测，请自行判断。</text>
        </view>
        <view class="pd-actions">
          <view class="pd-like" :class="{ on: post.liked }" role="button" tabindex="0" :aria-label="post.liked ? '取消点赞' : '点赞'" @click="toggleLike" @keydown.enter.prevent="toggleLike">
            <UniIcons type="star" size="16" :color="post.liked ? '#14261C' : '#58695D'" /><text>{{ post.liked ? '已赞' : '点赞' }} {{ post.likes }}</text>
          </view>
          <text class="pd-comment-count">评论 {{ post.comments }}</text>
        </view>
      </AppCard>

      <AppCard class="comment-card">
        <text class="pd-section-title">评论（{{ comments.length }}）</text>
        <view class="cm-input-row">
          <input v-model="commentDraft" class="he-input cm-input" maxlength="500" placeholder="友善发言，说说你的经验…" aria-label="写评论" confirm-type="send" @confirm="submitComment" />
          <AppButton variant="primary" size="md" icon="paperplane" :loading="posting" :disabled="!commentDraft.trim()" @click="submitComment">发表</AppButton>
        </view>
        <text class="pd-hint">评论需为 1–500 字；禁止广告与医疗功效宣称；登录后才能发表。</text>
        <AppEmpty v-if="!comments.length" title="还没有评论" desc="来说说你的经验或疑问吧。" />
        <view v-else class="cm-list">
          <view v-for="comment in comments" :key="comment.id" class="cm-item">
            <view class="cm-head">
              <view class="cm-avatar" aria-hidden="true">{{ (comment.authorName || '山').slice(0, 1) }}</view>
              <text class="cm-author">{{ comment.authorName }}</text>
              <text class="cm-time">{{ formatTime(comment.createdAt) }}</text>
              <view class="cm-del" role="button" tabindex="0" aria-label="删除评论" @click="removeComment(comment.id)" @keydown.enter.prevent="removeComment(comment.id)">删除</view>
            </view>
            <text class="cm-body">{{ comment.body }}</text>
          </view>
        </view>
      </AppCard>
    </template>
  </PageShell>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showConfirm, showToast } from '@/components/ui/feedback';
import {
  createForumComment, deleteForumComment, gearRecommendationFromPost, getForumPost, getMeta,
  likeForumPost, reportForumPost, unlikeForumPost,
} from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import { session } from '@/store/session';
import type { ForumComment, ForumPost } from '@/types';

const version = ref('v0.0.3');
const postId = ref('');
const post = ref<ForumPost | null>(null);
const comments = ref<ForumComment[]>([]);
const loading = ref(true);
const error = ref('');
const commentDraft = ref('');
const posting = ref(false);
const collecting = ref(false);
const collected = ref(false);

function formatTime(value: string): string {
  return (value || '').replace('T', ' ').slice(0, 16) || '刚刚';
}
function requireLogin(): boolean {
  if (session.token) return true;
  showToast('请先登录后再互动', 'warning');
  navigateSafe('/pages/account/account?focus=auth');
  return false;
}
async function load(): Promise<void> {
  if (!postId.value) { loading.value = false; post.value = null; return; }
  loading.value = true;
  error.value = '';
  try {
    const data = await getForumPost(postId.value);
    post.value = data.post;
    comments.value = data.comments || [];
  } catch (err) {
    error.value = err instanceof Error ? err.message : '帖子加载失败';
  } finally {
    loading.value = false;
  }
}
async function toggleLike(): Promise<void> {
  if (!post.value || !requireLogin()) return;
  try {
    const result = post.value.liked ? await unlikeForumPost(post.value.id) : await likeForumPost(post.value.id);
    post.value.liked = result.liked;
    post.value.likes = result.likes;
  } catch (err) {
    showToast(err instanceof Error ? err.message : '操作失败，请稍后重试', 'error');
  }
}
async function submitComment(): Promise<void> {
  if (!post.value || posting.value) return;
  const text = commentDraft.value.trim();
  if (!text) return;
  if (!requireLogin()) return;
  posting.value = true;
  try {
    const data = await createForumComment(post.value.id, text);
    comments.value.push(data.comment);
    post.value.comments = comments.value.length;
    commentDraft.value = '';
    showToast('评论已发表', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '评论失败，请稍后重试', 'error');
  } finally {
    posting.value = false;
  }
}
async function removeComment(id: string): Promise<void> {
  if (!requireLogin()) return;
  const ok = await showConfirm({ title: '删除评论', msg: '确定删除这条评论吗？', confirmButtonText: '删除' });
  if (!ok) return;
  try {
    await deleteForumComment(id);
    comments.value = comments.value.filter((item) => item.id !== id);
    if (post.value) post.value.comments = comments.value.length;
    showToast('评论已删除', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '只能删除自己的评论', 'error');
  }
}
async function reportPost(): Promise<void> {
  if (!post.value) return;
  const ok = await showConfirm({ title: '举报帖子', msg: '确认举报该帖子（广告、医疗宣称或不当内容）吗？举报记录不公开。', confirmButtonText: '举报' });
  if (!ok) return;
  try {
    const result = await reportForumPost(post.value.id, '用户举报：请核查内容');
    showToast(result.message || '举报已记录', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '举报失败，请稍后重试', 'error');
  }
}
async function collectToGear(): Promise<void> {
  if (!post.value || collecting.value || collected.value) return;
  if (!requireLogin()) return;
  collecting.value = true;
  try {
    const result = await gearRecommendationFromPost(post.value.id);
    collected.value = true;
    showToast(result.created ? '已收录到推荐装备库' : '该装备已在推荐装备库中', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '收录失败，请稍后重试', 'error');
  } finally {
    collecting.value = false;
  }
}
function openRoute(): void {
  if (post.value?.routeId) navigateSafe(withQuery('/pages/route/detail', { id: post.value.routeId }));
}
function goForum(): void {
  navigateSafe('/pages/forum/forum');
}

onLoad((options: Record<string, string> | undefined) => {
  postId.value = options?.id || '';
  void load();
  void getMeta().then((meta) => { version.value = meta.version; }).catch(() => undefined);
});
onMounted(() => { /* 已由 onLoad 加载 */ });
</script>

<style scoped>
.post-card, .comment-card { display: flex; flex-direction: column; gap: 10px; margin-bottom: 14px; }
.pd-head { display: flex; align-items: center; gap: 8px; }
.pd-avatar, .cm-avatar { width: 34px; height: 34px; border-radius: 50%; background: var(--he-color-accent); color: var(--he-color-on-accent, #14261C); border: 1.5px solid var(--he-color-border); display: grid; place-items: center; font-size: 14px; font-weight: 800; flex: none; }
.pd-author-wrap { display: flex; flex-direction: column; min-width: 0; flex: 1; }
.pd-author { font-size: 14px; font-weight: 800; color: var(--he-color-text); }
.pd-time { font-size: 11px; color: var(--he-color-muted); }
.pd-title { font-size: 19px; font-weight: 800; color: var(--he-color-text); line-height: 1.4; overflow-wrap: anywhere; }
.pd-body { font-size: 14px; line-height: 1.8; color: var(--he-color-text); white-space: pre-wrap; overflow-wrap: anywhere; }
.pd-tags { display: flex; flex-wrap: wrap; gap: 6px; }
.pd-tag { font-size: 12px; font-weight: 700; color: var(--he-color-info); }
.pd-ref { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; padding: 8px 10px; border-radius: 14px; background: var(--he-color-surface); border: 1.5px solid var(--he-color-border); }
.pd-ref-label { font-size: 11px; font-weight: 800; color: var(--he-color-muted); }
.pd-ref-name { font-size: 13px; font-weight: 800; color: var(--he-color-text); flex: 1; }
.pd-collect { display: flex; flex-direction: column; gap: 6px; align-items: flex-start; padding: 10px; border-radius: 16px; border: 1px solid var(--he-line); }
.pd-collect-note { font-size: 11.5px; color: var(--he-color-muted); line-height: 1.55; }
.pd-actions { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.pd-like { display: inline-flex; align-items: center; gap: 5px; min-height: 40px; padding: 0 14px; border-radius: 999px; border: 2px solid var(--he-color-border); background: var(--he-color-panel); font-size: 13px; font-weight: 800; color: var(--he-color-text); cursor: pointer; }
.pd-like.on { background: var(--he-color-accent); }
.pd-comment-count { font-size: 12px; font-weight: 700; color: var(--he-color-muted); }
.pd-section-title { font-size: 14px; font-weight: 800; color: var(--he-color-text); }
.cm-input-row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.cm-input { flex: 1; min-width: 180px; min-height: 44px; border-radius: 999px; border: 2px solid var(--he-color-border); padding: 0 14px; font-size: 13px; color: var(--he-color-text); background: var(--he-color-panel); box-sizing: border-box; }
.pd-hint { font-size: 11.5px; color: var(--he-color-muted); line-height: 1.5; }
.cm-list { display: flex; flex-direction: column; gap: 10px; }
.cm-item { display: flex; flex-direction: column; gap: 4px; padding: 10px; border-radius: 16px; background: var(--he-color-surface); border: 1.5px solid var(--he-line); }
.cm-head { display: flex; align-items: center; gap: 8px; }
.cm-author { font-size: 12.5px; font-weight: 800; color: var(--he-color-text); }
.cm-time { font-size: 11px; color: var(--he-color-muted); margin-right: auto; }
.cm-del { font-size: 11px; font-weight: 700; color: var(--he-color-muted); padding: 6px 4px; cursor: pointer; min-height: 28px; display: inline-flex; align-items: center; }
.cm-body { font-size: 13px; line-height: 1.7; color: var(--he-color-text); white-space: pre-wrap; overflow-wrap: anywhere; }
</style>
