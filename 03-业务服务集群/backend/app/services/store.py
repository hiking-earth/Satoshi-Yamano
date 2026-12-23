"""存储层（store.py）

职责：基于标准库 sqlite3 的轻量持久化：用户、邮箱验证码、登录会话（设备）、
用户自定义 LLM 配置（密钥加密保存）、以及装备账本 / 行程 / 足垫会话三类业务记录。
说明：数据库文件位于 DATA_DIR/shanyezhitu.db；所有写入使用事务，敏感内容（密码、验证码）仅存哈希。
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  nickname TEXT NOT NULL DEFAULT '',
  email_verified INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS verification_codes (
  id TEXT PRIMARY KEY,
  email TEXT NOT NULL,
  purpose TEXT NOT NULL,
  code_hash TEXT NOT NULL,
  expires_at INTEGER NOT NULL,
  consumed_at INTEGER,
  attempts INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_codes_email_purpose ON verification_codes(email, purpose, created_at);
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  platform TEXT NOT NULL DEFAULT 'h5',
  client_id TEXT NOT NULL DEFAULT '',
  user_agent TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL,
  expires_at INTEGER NOT NULL,
  revoked_at INTEGER
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE TABLE IF NOT EXISTS records (
  id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  kind TEXT NOT NULL,
  payload TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_records_owner_kind ON records(owner, kind);
CREATE TABLE IF NOT EXISTS user_llm_configs (
  user_id TEXT PRIMARY KEY,
  mode TEXT NOT NULL DEFAULT 'default',
  base_url TEXT NOT NULL DEFAULT '',
  model TEXT NOT NULL DEFAULT '',
  api_key_enc TEXT NOT NULL DEFAULT '',
  api_key_last4 TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL
);
-- v0.4：我的路线（收藏/手动规划/AI 推荐）、推荐装备库、论坛、Agent 对话与偏好（均为幂等新建表）
CREATE TABLE IF NOT EXISTS user_routes (
  id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  source TEXT NOT NULL DEFAULT 'manual',
  library_route_id TEXT NOT NULL DEFAULT '',
  title TEXT NOT NULL DEFAULT '',
  activity TEXT NOT NULL DEFAULT '',
  summary TEXT NOT NULL DEFAULT '',
  distance_km REAL NOT NULL DEFAULT 0,
  ascent_m REAL NOT NULL DEFAULT 0,
  duration_hours REAL NOT NULL DEFAULT 0,
  difficulty TEXT NOT NULL DEFAULT '',
  score REAL NOT NULL DEFAULT 0,
  lat REAL,
  lon REAL,
  plan_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_user_routes_owner ON user_routes(owner, created_at);
CREATE UNIQUE INDEX IF NOT EXISTS idx_user_routes_owner_lib ON user_routes(owner, library_route_id) WHERE library_route_id != '';
CREATE TABLE IF NOT EXISTS gear_recommendations (
  id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  name TEXT NOT NULL,
  category TEXT NOT NULL DEFAULT '其他',
  price_range TEXT NOT NULL DEFAULT '',
  reason TEXT NOT NULL DEFAULT '',
  source_type TEXT NOT NULL DEFAULT 'builtin',
  source_url TEXT NOT NULL DEFAULT '',
  source_title TEXT NOT NULL DEFAULT '',
  source_post_id TEXT NOT NULL DEFAULT '',
  author_name TEXT NOT NULL DEFAULT '',
  retrieved_at TEXT NOT NULL DEFAULT '',
  uncertainty TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'active',
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_gear_recs_owner ON gear_recommendations(owner, created_at);
CREATE UNIQUE INDEX IF NOT EXISTS idx_gear_recs_owner_name ON gear_recommendations(owner, name, category);
CREATE TABLE IF NOT EXISTS forum_posts (
  id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  author_name TEXT NOT NULL DEFAULT '',
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  category TEXT NOT NULL DEFAULT 'qa',
  tags_json TEXT NOT NULL DEFAULT '[]',
  route_id TEXT NOT NULL DEFAULT '',
  route_name TEXT NOT NULL DEFAULT '',
  gear_name TEXT NOT NULL DEFAULT '',
  images_json TEXT NOT NULL DEFAULT '[]',
  likes_count INTEGER NOT NULL DEFAULT 0,
  comments_count INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'published',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_forum_posts_created ON forum_posts(created_at);
CREATE TABLE IF NOT EXISTS forum_comments (
  id TEXT PRIMARY KEY,
  post_id TEXT NOT NULL,
  owner TEXT NOT NULL,
  author_name TEXT NOT NULL DEFAULT '',
  body TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'published',
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_forum_comments_post ON forum_comments(post_id, created_at);
CREATE TABLE IF NOT EXISTS forum_likes (
  post_id TEXT NOT NULL,
  owner TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (post_id, owner)
);
CREATE TABLE IF NOT EXISTS forum_reports (
  id TEXT PRIMARY KEY,
  post_id TEXT NOT NULL,
  owner TEXT NOT NULL,
  reason TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_messages (
  id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  role TEXT NOT NULL,
  content TEXT NOT NULL DEFAULT '',
  cards_json TEXT NOT NULL DEFAULT '{}',
  meta_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_agent_messages_owner ON agent_messages(owner, created_at);
CREATE TABLE IF NOT EXISTS user_preferences (
  owner TEXT PRIMARY KEY,
  theme TEXT NOT NULL DEFAULT 'alpine-pop',
  updated_at TEXT NOT NULL
);
"""

KINDS = {"gear", "trips", "insole"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Store:
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "shanyezhitu.db"
        with closing(self._connect()) as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    # ---------------- users ----------------
    def create_user(self, email: str, password_hash: str, nickname: str) -> dict[str, Any]:
        now = now_iso()
        user_id = uuid.uuid4().hex
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO users(id,email,password_hash,nickname,email_verified,created_at,updated_at) VALUES(?,?,?,?,1,?,?)",
                (user_id, email, password_hash, nickname, now, now),
            )
        return self.user_by_id(user_id)  # type: ignore[return-value]

    def user_by_email(self, email: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        return dict(row) if row else None

    def user_by_id(self, user_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None

    def update_user(self, user_id: str, **fields: Any) -> dict[str, Any] | None:
        if not fields:
            return self.user_by_id(user_id)
        fields["updated_at"] = now_iso()
        columns = ", ".join(f"{key}=?" for key in fields)
        with closing(self._connect()) as conn, conn:
            conn.execute(f"UPDATE users SET {columns} WHERE id=?", (*fields.values(), user_id))
        return self.user_by_id(user_id)

    def delete_user(self, user_id: str) -> None:
        owner = f"user:{user_id}"
        with closing(self._connect()) as conn, conn:
            # v0.4 新增表按 owner 一并清理，满足注销即删除最小必要数据
            for table in ("user_routes", "gear_recommendations", "agent_messages", "user_preferences", "forum_likes", "forum_reports"):
                conn.execute(f"DELETE FROM {table} WHERE owner=?", (owner,))
            conn.execute("DELETE FROM forum_comments WHERE owner=?", (owner,))
            conn.execute("DELETE FROM forum_posts WHERE owner=?", (owner,))
            conn.execute("DELETE FROM records WHERE owner=?", (owner,))
            conn.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
            conn.execute("DELETE FROM user_llm_configs WHERE user_id=?", (user_id,))
            conn.execute("DELETE FROM users WHERE id=?", (user_id,))

    def public_user(self, user: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": user["id"],
            "email": user["email"],
            "nickname": user["nickname"] or user["email"].split("@")[0],
            "emailVerified": bool(user["email_verified"]),
            "createdAt": user["created_at"],
        }

    # ---------------- verification codes ----------------
    def create_code(self, email: str, purpose: str, code_hash: str, expires_at: int, now: int) -> str:
        code_id = uuid.uuid4().hex
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "UPDATE verification_codes SET consumed_at=? WHERE email=? AND purpose=? AND consumed_at IS NULL",
                (now, email, purpose),
            )
            conn.execute(
                "INSERT INTO verification_codes(id,email,purpose,code_hash,expires_at,created_at) VALUES(?,?,?,?,?,?)",
                (code_id, email, purpose, code_hash, expires_at, now),
            )
        return code_id

    def latest_code(self, email: str, purpose: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM verification_codes WHERE email=? AND purpose=? AND consumed_at IS NULL ORDER BY created_at DESC LIMIT 1",
                (email, purpose),
            ).fetchone()
        return dict(row) if row else None

    def latest_code_any(self, email: str, purpose: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM verification_codes WHERE email=? AND purpose=? ORDER BY created_at DESC LIMIT 1",
                (email, purpose),
            ).fetchone()
        return dict(row) if row else None

    def update_code(self, code_id: str, **fields: Any) -> None:
        columns = ", ".join(f"{key}=?" for key in fields)
        with closing(self._connect()) as conn, conn:
            conn.execute(f"UPDATE verification_codes SET {columns} WHERE id=?", (*fields.values(), code_id))

    # ---------------- sessions ----------------
    def create_session(self, jti: str, user_id: str, platform: str, client_id: str, user_agent: str, now: int, expires_at: int) -> dict[str, Any]:
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO sessions(id,user_id,platform,client_id,user_agent,created_at,expires_at) VALUES(?,?,?,?,?,?,?)",
                (jti, user_id, platform, client_id, user_agent, now, expires_at),
            )
        return self.session_by_id(jti)  # type: ignore[return-value]

    def session_by_id(self, session_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        return dict(row) if row else None

    def list_sessions(self, user_id: str, now: int) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM sessions WHERE user_id=? AND revoked_at IS NULL AND expires_at>? ORDER BY created_at DESC",
                (user_id, now),
            ).fetchall()
        return [dict(row) for row in rows]

    def revoke_session(self, session_id: str, user_id: str, now: int) -> bool:
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute(
                "UPDATE sessions SET revoked_at=? WHERE id=? AND user_id=? AND revoked_at IS NULL",
                (now, session_id, user_id),
            )
        return cursor.rowcount > 0

    def revoke_all_sessions(self, user_id: str, now: int) -> None:
        with closing(self._connect()) as conn, conn:
            conn.execute("UPDATE sessions SET revoked_at=? WHERE user_id=? AND revoked_at IS NULL", (now, user_id))

    # ---------------- business records ----------------
    def _check_kind(self, kind: str) -> None:
        if kind not in KINDS:
            raise ValueError("unknown collection")

    def list_records(self, owner: str, kind: str) -> list[dict[str, Any]]:
        self._check_kind(kind)
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT payload FROM records WHERE owner=? AND kind=? ORDER BY created_at DESC", (owner, kind)
            ).fetchall()
        return [json.loads(row["payload"]) for row in rows]

    def get_record(self, owner: str, kind: str, record_id: str) -> dict[str, Any] | None:
        self._check_kind(kind)
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT payload FROM records WHERE owner=? AND kind=? AND id=?", (owner, kind, record_id)
            ).fetchone()
        return json.loads(row["payload"]) if row else None

    def create_record(self, owner: str, kind: str, record: dict[str, Any]) -> dict[str, Any]:
        self._check_kind(kind)
        now = now_iso()
        record_id = uuid.uuid4().hex
        item = {**record, "id": record_id, "createdAt": now, "updatedAt": now}
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO records(id,owner,kind,payload,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                (record_id, owner, kind, json.dumps(item, ensure_ascii=False), now, now),
            )
        return item

    def update_record(self, owner: str, kind: str, record_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
        self._check_kind(kind)
        current = self.get_record(owner, kind, record_id)
        if current is None:
            return None
        updated = {**current, **patch, "id": record_id, "createdAt": current.get("createdAt"), "updatedAt": now_iso()}
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "UPDATE records SET payload=?, updated_at=? WHERE owner=? AND kind=? AND id=?",
                (json.dumps(updated, ensure_ascii=False), updated["updatedAt"], owner, kind, record_id),
            )
        return updated

    def create_records(self, owner: str, kind: str, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """同一事务批量写入多条记录（v0.5 批量入库：任一步失败整体回滚，不部分写入）。"""
        self._check_kind(kind)
        now = now_iso()
        items = [{**record, "id": uuid.uuid4().hex, "createdAt": now, "updatedAt": now} for record in records]
        with closing(self._connect()) as conn, conn:
            conn.executemany(
                "INSERT INTO records(id,owner,kind,payload,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                [(item["id"], owner, kind, json.dumps(item, ensure_ascii=False), now, now) for item in items],
            )
        return items

    def delete_record(self, owner: str, kind: str, record_id: str) -> bool:
        self._check_kind(kind)
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute("DELETE FROM records WHERE owner=? AND kind=? AND id=?", (owner, kind, record_id))
        return cursor.rowcount > 0

    # ---------------- user llm config ----------------
    def get_llm_config(self, user_id: str) -> dict[str, Any] | None:
        """读取用户自定义 LLM 配置（密文由 llm_config 服务加解密）。"""
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM user_llm_configs WHERE user_id=?", (user_id,)).fetchone()
        return dict(row) if row else None

    def set_llm_config(self, user_id: str, mode: str, base_url: str, model: str, api_key_enc: str, api_key_last4: str) -> dict[str, Any]:
        now = now_iso()
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO user_llm_configs(user_id,mode,base_url,model,api_key_enc,api_key_last4,updated_at) VALUES(?,?,?,?,?,?,?) "
                "ON CONFLICT(user_id) DO UPDATE SET mode=excluded.mode, base_url=excluded.base_url, model=excluded.model, "
                "api_key_enc=excluded.api_key_enc, api_key_last4=excluded.api_key_last4, updated_at=excluded.updated_at",
                (user_id, mode, base_url, model, api_key_enc, api_key_last4, now),
            )
        return self.get_llm_config(user_id)  # type: ignore[return-value]

    def delete_llm_config(self, user_id: str) -> bool:
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute("DELETE FROM user_llm_configs WHERE user_id=?", (user_id,))
        return cursor.rowcount > 0
