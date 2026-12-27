/**
 * 前端纯逻辑回归测试（tests/regression.test.mjs）
 * 运行：node --test tests/regression.test.mjs（Node 22 直接执行 TS 纯函数）
 * 覆盖：共享导航 hash 归一化 / 已知路由判断 / 查询参数编码、规划结果标题计数文案。
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import { normalizeHashPath, isKnownHash, withQuery, KNOWN_ROUTES } from '../src/services/nav.ts';
import { planOptionsTitle, shouldShowOptionComparison } from '../src/services/plan-copy.ts';

test('normalizeHashPath 处理空 hash、query、尾斜杠与重复斜杠', () => {
  assert.equal(normalizeHashPath(''), '/');
  assert.equal(normalizeHashPath('#/'), '/');
  assert.equal(normalizeHashPath('#/pages/routes/routes'), '/pages/routes/routes');
  assert.equal(normalizeHashPath('#/pages/routes/routes/'), '/pages/routes/routes');
  assert.equal(normalizeHashPath('#/pages/routes/routes/?x=1'), '/pages/routes/routes');
  assert.equal(normalizeHashPath('#pages/routes//routes'), '/pages/routes/routes');
  assert.equal(normalizeHashPath('#/pages/route/detail?id=abc'), '/pages/route/detail');
});

test('isKnownHash 覆盖七个主路由与 NotFound，并拒绝未知路径', () => {
  for (const path of ['/pages/index/index', '/pages/plan/plan', '/pages/routes/routes', '/pages/route/detail', '/pages/gear/gear', '/pages/insole/insole', '/pages/trips/trips', '/pages/account/account']) {
    assert.equal(isKnownHash(`#${path}`), true, path);
    assert.equal(isKnownHash(`#${path}/`), true, `${path}/`);
  }
  assert.equal(isKnownHash('#/pages/not-found/index'), true);
  assert.equal(KNOWN_ROUTES.includes('/pages/not-found/index'), true);
  assert.equal(isKnownHash('#/pages/not-exist/index'), false);
  assert.equal(isKnownHash('#/pages/not-exist/index/?a=1'), false);
  assert.equal(isKnownHash('#/legacy-old-link'), false);
});

test('withQuery 每个参数只做一次 encodeURIComponent 且跳过空值', () => {
  const url = withQuery('/pages/plan/plan', { routeName: '嵩山三皇寨—少林寺穿越', activity: '徒步登山', region: '河南·登封', empty: '' });
  assert.equal(url.includes('%25'), false);
  assert.equal(url.includes('routeName=%E5%B5%A9%E5%B1%B1'), true);
  assert.equal(url.includes('empty='), false);
  assert.equal(decodeURIComponent(url.split('routeName=')[1].split('&')[0]), '嵩山三皇寨—少林寺穿越');
});

test('规划结果标题按真实方案数量生成，不硬编码三套', () => {
  assert.equal(planOptionsTitle(0), '方案详情');
  assert.equal(planOptionsTitle(1), '方案详情');
  assert.equal(planOptionsTitle(2), '对比 2 套方案');
  assert.equal(planOptionsTitle(3), '对比 3 套方案');
  assert.equal(planOptionsTitle(5), '对比 5 套方案');
  assert.equal(shouldShowOptionComparison(0), false);
  assert.equal(shouldShowOptionComparison(1), false);
  assert.equal(shouldShowOptionComparison(2), true);
  assert.equal(shouldShowOptionComparison(3), true);
});

import { scoreBars } from '../src/services/plan-score.ts';
test('方案五维按各自满分换算，区分缺失、零分和越界值', () => {
  const bars = scoreBars({ fitness:25, time:25, season:10, risk:20, support:15 });
  assert.deepEqual(bars.map(b => Math.round(b.percent)), [100,100,67,100,100]);
  const edge = scoreBars({ fitness:0, season:-1, risk:23, support:NaN });
  assert.deepEqual(edge.map(b => b.percent), [0,0,0,100,0]);
  assert.deepEqual(edge.map(b => b.text), ['0/25','暂无数据','-1/15','23/20','暂无数据']);
  assert.ok(scoreBars().every(b => b.text === '暂无数据'));
});

import { validAccountSource, accountDestination } from '../src/services/nav.ts';
test('头像返回只接受已知非账号来源，含查询的子页仍可返回', () => {
  for (const path of ['#/pages/index/index','pages/trips/trips?from=mine','/pages/forum/compose']) assert.ok(validAccountSource(path));
  for (const path of [undefined,'','https://example.org/', '#/pages/account/account?focus=auth','/pages/unknown','pages/not-found/index']) assert.equal(validAccountSource(path),false);
});
test('访客独立读隐私，登录后恢复原设置分组', () => {
  assert.equal(accountDestination('privacy',false),'privacy');
  for (const key of ['llm','account']) {
    assert.equal(accountDestination(key,false),'auth');
    assert.equal(accountDestination(key,true),key);
  }
  assert.equal(accountDestination('auth',false),'auth');
});

import { readFilters, restoreCatalog, changeSport, parsePage, catalogPageCount, pageSize } from '../src/services/catalog-filters.ts';

test('目录恢复分页和滚动，地图过滤不带分页或焦点', () => {
  const saved = {sport:'cycling',q:' 千岛湖 ',page:'2',scroll:'420',mapInfo:'track',status:'plan',source:'demo',focusRouteId:'x'};
  const {filters,page,scroll}=restoreCatalog(saved);
  assert.equal(page,2);
  assert.equal(scroll,420);
  assert.equal(filters.q,'千岛湖');
  assert.deepEqual(readFilters(filters),filters);
  assert.equal('page' in filters || 'focusRouteId' in filters,false);
  assert.equal(restoreCatalog({page:'-1'}).page,1);
  assert.equal(readFilters({legacy:'1'}).source,'demo');
});

test('切换运动只清除不兼容的类型，重按可取消', () => {
  const old=readFilters({sport:'mountaineering',kind:'peak',q:'朱山',source:'collected'});
  const next=changeSport(old,'cycling',['route']);
  assert.deepEqual(next,{...old,kind:'',sport:'cycling'});
  assert.equal(changeSport(next,'cycling',['route']).sport,'');
  assert.equal(changeSport({...next,kind:'route'},'driving',['route']).kind,'route');
});

test('潜点入水方式可恢复，切换到骑行后不保留潜点条件', () => {
  const state=restoreCatalog({sport:'diving',entryType:'shore',difficulty:'beginner',page:'2',q:'岛'});
  assert.equal(state.filters.entryType,'shore');
  const next=changeSport(state.filters,'cycling',['route']);
  assert.equal(next.entryType,'');
  assert.equal(next.difficulty,'');
  assert.equal(next.q,'岛');
});

test('目录按十二条分页，边界、末页与三位页数按总数计算',()=>{
  assert.equal(pageSize,12)
  assert.deepEqual([0,1,12,13,231,1201].map(catalogPageCount),[0,1,1,2,20,101])
  assert.equal(231-(catalogPageCount(231)-1)*pageSize,3)
})
test('目标页必须是完整的十进制正整数',()=>{
  for(const bad of ['',' ',' 3','-1','+3','0','2.5','3abc','1e2','21','0x10','9007199254740993']){
    assert.equal(parsePage(bad,20),0,bad)
  }
  assert.equal(parsePage('15',20),15)
  assert.equal(parsePage('20',20),20)
  assert.equal(parsePage('101',101),101)
})
test('恢复第十五页时不丢失项目、来源与滚动位置，非法深链回首页',()=>{
  const params={sport:'hiking',source:'collected',page:'15',scroll:'562',region:'长三角',mapInfo:'point',q:'山'}
  assert.deepEqual(restoreCatalog(params),{filters:readFilters(params),page:15,scroll:562})
  assert.equal(restoreCatalog({...params,page:'1e2'}).page,1)
})
