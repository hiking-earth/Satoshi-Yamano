<!-- 论坛列表（pages/forum/forum.vue · v0.4 替代原行程 Tab）
  职责：页头「论坛」+ 搜索 + 分类胶囊（全部 / 推荐装备 / 路线分享 / 经验问答）+ 排序（最新 / 热门）+
  信息流卡片（作者昵称、时间、分类标签、标题、摘要、标签、关联路线/装备小卡、点赞/评论数）+ 右下悬浮「发帖」贴纸按钮。
  权限：游客可读；点赞/发帖需登录（点击时提示并跳转「我的」登录）；内容由后端做敏感词与医疗宣称拦截。 -->
<template>
  <PageShell active="forum" :version="version">
    <PageHeader icon="chat" eyebrow="TRAIL FORUM" title="论坛" desc="分享路线、装备与经验；请勿发布广告或医疗功效宣称，内容需友善、可核对。" />

    <view class="fm-toolbar">
      <view class="fm-search">
        <input v-model="keyword" class="fm-input" maxlength="60" placeholder="搜索帖子 / 装备 / 路线关键词" aria-label="搜索论坛" confirm-type="search" @input="onSearchInput" @confirm="applySearch" />
        <view v-if="keyword" class="fm-clear" role="button" tabindex="0" aria-label="清空搜索" @click="clearSearch" @keydown.enter.prevent="clearSearch">清空</view>
      </view>
      <view class="chip-row">
        <AppChip v-for="c in categoryOptions" :key="c.value" :label="c.label" :selected="category === c.value" @change="setCategory(c.value)" />
      </view>
      <view class="fm-sort-row">
        <view class="fm-sorts" role="group" aria-label="排序方式">
          <view class="fm-sort" :class="{ on: sort === 'latest' }" role="button" tabindex="0" @click="setSort('latest')" @keydown.enter.prevent="setSort('latest')">最新</view>
          <view class="fm-sort" :class="{ on: sort === 'hot' }" role="button" tabindex="0" @click="setSort('hot')" @keydown.enter.prevent="setSort('hot')">热门</view>
        </view>
        <text v-if="!loading && !error" class="fm-count">共 {{ total }} 帖</text>
      </view>
    </view>

    <AppSkeleton v-if="loading" variant="card" :loading="true" />
    <AppError v-else-if="error" :message="error" title="论坛加载失败" @retry="load" />
    <!-- v0.9 空态三态区分：筛选无匹配（清除筛选）/ 游客无帖（登录后发帖，单一入口）/ 已登录无帖（去发帖） -->
    <AppEmpty v-else-if="!posts.length && (category || appliedKeyword)" title="没有匹配的帖子" desc="当前分类或关键词下暂无内容，可清除筛选查看全部帖子。" cta-text="清除筛选" @cta="clearForumFilters" />
    <AppEmpty v-else-if="!posts.length && !session.token" title="还没有相关帖子" desc="游客可先浏览；登录后即可发帖分享路线、装备与经验。" cta-text="登录后发帖" @cta="goLoginForPost" />
    <AppEmpty v-else-if="!posts.length" title="还没有相关帖子" desc="成为第一个发帖的人，分享路线、装备或经验问答。" cta-text="去发帖" @cta="goCompose" />
    <view v-else class="fm-list">
      <AppCard v-for="post in posts" :key="post.id" padding="sm" hoverable clickable class="fm-card" @click="openDetail(post.id)">
        <view class="fm-head">
          <view class="fm-avatar" aria-hidden="true">{{ (post.authorName || '山').slice(0, 1) }}</view>
          <text class="fm-author">{{ post.authorName }}</text>
          <text class="fm-time">{{ formatTime(post.createdAt) }}</text>
          <AppTag :tone="post.category === 'gear' ? 'info' : post.category === 'route' ? 'accent' : 'warn'" :label="post.categoryLabel" />
        </view>
        <text class="fm-title">{{ post.title }}</text>
        <text class="fm-excerpt">{{ post.body }}</text>
        <view v-if="post.tags.length" class="fm-tags">
          <text v-for="tag in post.tags" :key="tag" class="fm-tag">#{{ tag }}</text>
        </view>
        <view v-if="post.gearName || post.routeName" class="fm-ref">
          <text class="fm-ref-label">{{ post.gearName ? '关联装备' : '关联路线' }}</text>
          <text class="fm-ref-name">{{ post.gearName || post.routeName }}</text>
        </view>
        <view class="fm-foot">
          <view class="fm-like" :class="{ on: post.liked }" role="button" tabindex="0" :aria-label="post.liked ? '取消点赞' : '点赞'" @click.stop="toggleLike(post)" @keydown.enter.stop.prevent="toggleLike(post)">
            <UniIcons type="star" size="15" color="currentColor" /><text>{{ post.liked ? '已赞' : '点赞' }} {{ post.likes }}</text>
          </view>
          <text class="fm-comments">评论 {{ post.comments }}</text>
        </view>
      </AppCard>
      <view v-if="hasMore" class="fm-more">
        <AppButton variant="ghost" size="md" :loading="loadingMore" @click="loadMore">加载更多</AppButton>
      </view>
    </view>

    <!-- 有帖子时才显示悬浮发帖，避免空态同时出现两个发帖入口 -->
    <view v-if="posts.length" class="fm-fab" role="button" data-kbd-own="true" tabindex="0" aria-label="发帖" @click="goCompose" @keydown.enter.prevent="goCompose">
      <UniIcons type="compose" size="18" color="currentColor" /><text>发帖</text>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { onShow } from '@dcloudio/uni-app';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showToast } from '@/components/ui/feedback';
import { getMeta, likeForumPost, listForumPosts, unlikeForumPost } from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import { session } from '@/store/session';
import type { ForumPost } from '@/types';

const version = ref('v0.0.3');
const keyword = ref('');
const appliedKeyword = ref('');
const category = ref('');
const sort = ref<'latest' | 'hot'>('latest');
const posts = ref<ForumPost[]>([]);
const total = ref(0);
const page = ref(1);
const hasMore = ref(false);
const loading = ref(true);
const loadingMore = ref(false);
const error = ref('');
let searchTimer: ReturnType<typeof setTimeout> | undefined;
const categoryOptions = [
  { value: '', label: '全部' },
  { value: 'gear', label: '推荐装备' },
  { value: 'route', label: '路线分享' },
  { value: 'qa', label: '经验问答' },
];

function formatTime(value: string): string {
  const text = (value || '').replace('T', ' ').slice(0, 16);
  return text || '刚刚';
}
async function load(reset = true): Promise<void> {
  if (reset) { loading.value = true; page.value = 1; }
  error.value = '';
  try {
    const data = await listForumPosts({ category: category.value, q: appliedKeyword.value, sort: sort.value, page: page.value, pageSize: 10 });
    posts.value = reset ? data.items : [...posts.value, ...data.items];
    total.value = data.total;
    hasMore.value = data.hasMore;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '论坛加载失败';
  } finally {
    loading.value = false;
    loadingMore.value = false;
  }
}
async function loadMore(): Promise<void> {
  if (loadingMore.value || !hasMore.value) return;
  loadingMore.value = true;
  page.value += 1;
  await load(false);
}
function onSearchInput(): void {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => { appliedKeyword.value = keyword.value; void load(); }, 400);
}
function applySearch(): void {
  clearTimeout(searchTimer);
  appliedKeyword.value = keyword.value;
  void load();
}
function clearSearch(): void {
  keyword.value = '';
  appliedKeyword.value = '';
  void load();
}
function setCategory(value: string): void {
  category.value = value;
  void load();
}
function setSort(value: 'latest' | 'hot'): void {
  if (sort.value === value) return;
  sort.value = value;
  void load();
}
function requireLogin(): boolean {
  if (session.token) return true;
  showToast('请先登录后再互动', 'warning');
  navigateSafe('/pages/account/account');
  return false;
}
async function toggleLike(post: ForumPost): Promise<void> {
  if (!requireLogin()) return;
  try {
    const result = post.liked ? await unlikeForumPost(post.id) : await likeForumPost(post.id);
    post.liked = result.liked;
    post.likes = result.likes;
  } catch (err) {
    showToast(err instanceof Error ? err.message : '操作失败，请稍后重试', 'error');
  }
}
function openDetail(id: string): void {
  navigateSafe(withQuery('/pages/forum/detail', { id }));
}
function goCompose(): void {
  if (!requireLogin()) return;
  navigateSafe(withQuery('/pages/forum/compose', { category: category.value }));
}
/** 筛选无匹配：恢复默认分类与空关键词 */
function clearForumFilters(): void {
  clearTimeout(searchTimer);
  keyword.value = '';
  appliedKeyword.value = '';
  category.value = '';
  sort.value = 'latest';
  void load();
}
/** 游客空态唯一入口：跳「我的」并把已有登录表单滚到可见位置 */
function goLoginForPost(): void {
  navigateSafe('/pages/account/account?focus=auth');
}

let loaded = false;
onMounted(async () => {
  void getMeta().then((meta) => { version.value = meta.version; }).catch(() => undefined);
  await load();
  loaded = true;
});
onShow(() => {
  if (loaded) void load();
});
</script>

<style scoped>
.fm-toolbar { display: flex; flex-direction: column; gap: 10px; margin-bottom: 12px; }
.fm-search { display: flex; align-items: center; gap: 8px; background: var(--he-color-panel); border: 2px solid var(--he-color-border); border-radius: 999px; box-shadow: 2px 2px 0 var(--pop-ink); padding: 0 4px 0 16px; min-height: 50px; }
.fm-input { flex: 1; min-width: 0; border: 0; outline: none; background: transparent; font-size: 14px; font-weight: 600; color: var(--he-color-text); height: 44px; }
.fm-search:focus-within { box-shadow: var(--he-focus-ring), 2px 2px 0 var(--pop-ink); }
.fm-clear { font-size: 12px; font-weight: 700; padding: 6px 10px; border-radius: 999px; background: var(--he-color-surface); color: var(--he-color-text); cursor: pointer; min-height: 44px; min-width: 44px; display: inline-flex; align-items: center; justify-content: center; }
.fm-sort-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.fm-sorts { display: flex; gap: 4px; padding: 4px; border-radius: 14px; background: var(--he-color-surface); border: 2px solid var(--he-color-border); }
.fm-sort { min-height: 44px; min-width: 64px; display: flex; align-items: center; justify-content: center; border-radius: 10px; font-size: 13px; font-weight: 700; color: var(--he-color-muted); cursor: pointer; padding: 0 10px; }
.fm-sort.on { background: var(--he-color-accent); color: var(--he-color-on-accent); }
.fm-count { font-size: 12px; font-weight: 500; color: var(--he-color-muted); }
.fm-list { display: flex; flex-direction: column; gap: 12px; padding-bottom: 72px; }
.fm-card { cursor: pointer; display: flex; flex-direction: column; gap: 6px; }
.fm-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.fm-avatar { width: 30px; height: 30px; border-radius: 50%; background: var(--he-color-accent); color: var(--he-color-on-accent); border: 1.5px solid var(--he-color-border); display: grid; place-items: center; font-size: 13px; font-weight: 700; flex: none; }
.fm-author { font-size: 13px; font-weight: 700; color: var(--he-color-text); }
.fm-time { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); margin-right: auto; }
.fm-title { font-size: 16px; font-weight: 700; color: var(--he-color-text); line-height: 1.4; overflow-wrap: anywhere; text-wrap: pretty; }
.fm-excerpt { font-size: 13px; font-weight: 400; color: var(--he-color-muted); line-height: 1.65; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; text-wrap: pretty; }
.fm-tags { display: flex; flex-wrap: wrap; gap: 6px; }
.fm-tag { font-size: 11.5px; font-weight: 600; color: var(--he-color-info); }
.fm-ref { display: flex; align-items: center; gap: 8px; padding: 7px 10px; border-radius: 12px; background: var(--he-color-surface); border: 1.5px solid var(--he-color-border); }
.fm-ref-label { font-size: 11px; font-weight: 600; color: var(--he-color-muted); padding: 1px 6px; border-radius: 999px; border: 1px solid var(--he-line); white-space: nowrap; }
.fm-ref-name { font-size: 12.5px; font-weight: 600; color: var(--he-color-text); }
.fm-foot { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 2px; }
.fm-like { display: inline-flex; align-items: center; gap: 4px; min-height: 44px; min-width: 44px; padding: 0 10px; border-radius: 999px; border: 1.5px solid var(--he-color-border); background: var(--he-color-panel); font-size: 12px; font-weight: 600; color: var(--he-color-muted); cursor: pointer; }
.fm-like.on { background: var(--he-color-accent); color: var(--he-color-on-accent); }
.fm-comments { font-size: 12px; font-weight: 500; color: var(--he-color-muted); }
.fm-more { display: flex; justify-content: center; padding: 10px 0; }
.fm-fab {
  position: fixed; right: 20px; bottom: calc(96px + var(--syz-safe-bottom)); z-index: 60;
  display: inline-flex; align-items: center; gap: 6px; min-height: 48px; padding: 0 18px; border-radius: 999px;
  background: var(--he-color-caution); color: var(--he-color-on-caution); border: 2.5px solid var(--he-color-border);
  box-shadow: 3px 3px 0 var(--pop-ink); font-size: 14px; font-weight: 700; cursor: pointer;
}
.fm-fab:active { transform: translate(1px, 1px); box-shadow: 1px 1px 0 var(--pop-ink); }
@media (min-width: 901px) {
  .fm-fab { bottom: 32px; right: 32px; }
  .fm-list { padding-bottom: 40px; }
}
</style>
