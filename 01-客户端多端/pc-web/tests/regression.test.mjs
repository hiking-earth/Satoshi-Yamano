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

import { firstCandidate, routeReader, trackOf, weatherFor } from '../src/services/overview.ts'
import { fitTrack, geoToScreen } from '../src/components/map/street-canvas.ts'

test('榜外详情合并请求，乱序时只最新一次选择能驱动镜头',async()=>{
  const pending=new Map()
  let requests=0
  const reader=routeReader(id=>new Promise(resolve=>{
    requests++
    pending.set(id,()=>resolve({route:{id}}))
  }))
  const flights=[]
  const choose=async id=>{
    const route=await reader.select(id)
    if(route) flights.push(route.id)
  }
  const all=Promise.all([choose('a'),choose('b'),choose('b')])
  pending.get('b')()
  pending.get('a')()
  await all
  assert.equal(requests,2)
  assert.deepEqual(flights,['b'])
  assert.equal((await reader.read('a')).id,'a')
})
test('同角色换路线、仅装备、无效候选和天气归属',()=>{
  const a={routeId:'a',inLibrary:true,roleKey:'safe'}
  const b={...a,routeId:'b'}
  assert.equal(firstCandidate([a,b],'b'),b)
  assert.equal(firstCandidate([a,b],'a'),a)
  assert.equal(firstCandidate([{...a,inLibrary:false},b]),b)
  assert.equal(firstCandidate([]),undefined)
  for(const [id,weather] of [['a','晴'],['b','雪']]){
    const w={targetRouteId:id,weather}
    assert.equal(weatherFor(w,id).weather,weather)
    assert.equal(weatherFor(w,id==='a'?'b':'a'),undefined)
  }
})
test('不补造缺失、两点或非法轨迹，手机和桌面全段可见',()=>{
  const p={lat:30,lon:119}
  for(const track of [undefined,[p,p],[p,p,{lat:99,lon:0}]]) assert.deepEqual(trackOf({track}),[])
  const track=[p,{lat:30.02,lon:119.05},{lat:30.01,lon:119.04}]
  for(const [w,h] of [[355,260],[890,550]]){
    const view=fitTrack(track,w,h)
    for(const {lon,lat} of track){
      const {x,y}=geoToScreen(lon,lat,view,w,h)
      assert.ok(x>65 && x<w-65 && y>60 && y<h-60)
    }
  }
})
