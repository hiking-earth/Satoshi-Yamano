/**
 * 存储模块（store.mjs）
 * 职责：零依赖的 JSON 文件持久化，按 clientId 做简单数据隔离；写入采用临时文件 + 原子重命名。
 * 说明：MVP 使用单文件存储（06-存储层/runtime/store.json，Docker 中挂载持久化卷）；
 * 后续如需多实例可平滑替换为 SQLite / PostgreSQL，接口保持 list/get/create/update/remove 不变。
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const COLLECTIONS = new Set(['gear', 'trips', 'insole']);

export class JsonStore {
  constructor(dataDir) {
    this.dataDir = dataDir;
    this.file = path.join(dataDir, 'store.json');
    fs.mkdirSync(dataDir, { recursive: true });
    this.data = this.#load();
  }

  #load() {
    try {
      const raw = JSON.parse(fs.readFileSync(this.file, 'utf8'));
      if (raw && raw.version === 1 && Array.isArray(raw.gear) && Array.isArray(raw.trips) && Array.isArray(raw.insole)) return raw;
    } catch { /* 首次运行或文件损坏时重建空库 */ }
    return { version: 1, gear: [], trips: [], insole: [] };
  }

  #save() {
    const tmp = `${this.file}.${process.pid}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify(this.data, null, 2));
    fs.renameSync(tmp, this.file);
  }

  #check(collection) {
    if (!COLLECTIONS.has(collection)) throw new Error('unknown collection');
  }

  #owner(clientId) {
    const value = String(clientId || 'demo').replace(/[^a-zA-Z0-9_-]/g, '').slice(0, 64);
    return value || 'demo';
  }

  list(clientId, collection) {
    this.#check(collection);
    const owner = this.#owner(clientId);
    return this.data[collection].filter((item) => item.owner === owner).sort((a, b) => String(b.createdAt).localeCompare(String(a.createdAt)));
  }

  get(clientId, collection, id) {
    this.#check(collection);
    const owner = this.#owner(clientId);
    return this.data[collection].find((item) => item.owner === owner && item.id === id) || null;
  }

  create(clientId, collection, record) {
    this.#check(collection);
    const now = new Date().toISOString();
    const item = { ...record, id: crypto.randomUUID(), owner: this.#owner(clientId), createdAt: now, updatedAt: now };
    this.data[collection].push(item);
    this.#save();
    return item;
  }

  update(clientId, collection, id, patch) {
    this.#check(collection);
    const owner = this.#owner(clientId);
    const index = this.data[collection].findIndex((item) => item.owner === owner && item.id === id);
    if (index < 0) return null;
    const next = { ...this.data[collection][index], ...patch, id, owner, updatedAt: new Date().toISOString() };
    this.data[collection][index] = next;
    this.#save();
    return next;
  }

  remove(clientId, collection, id) {
    this.#check(collection);
    const owner = this.#owner(clientId);
    const index = this.data[collection].findIndex((item) => item.owner === owner && item.id === id);
    if (index < 0) return false;
    this.data[collection].splice(index, 1);
    this.#save();
    return true;
  }
}
