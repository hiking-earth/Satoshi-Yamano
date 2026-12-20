/**
 * 演示账号全流程（demo/demo-auth.ts）
 * 职责：移植 backend/app/services/auth.py 的内存语义（HMAC/scrypt/JWT 简化为明文比对 + demo. 前缀 token，
 * UI 行为与真实契约完全一致，ux-spec §2.10）：验证码 60s 冷却/600s TTL/5 次锁定/429 retryAfter/devCode；
 * 注册/登录（密码或验证码）/登出/me/昵称/设备/改密/注销；每次登录新建 session（可演示多端设备）。
 * R7：刷新后残留的 demo token 且内存会话表为空 → 静默清理 + 账号页一次性 notice（不弹「登录已过期」）。
 */
import type { AuthResponse, SessionInfo, User, VerificationCodeResponse } from '@/types';
import { DemoApiError } from './demo-error';
import { getDb, nextId, requireAuth, resolveSession, type DemoContext, type DemoSession, type DemoUser } from './demo-db';
import { clearSession, getToken, markDemoResetNotice } from '@/store/session';

const CODE_TTL_SECONDS = 600;
const CODE_RESEND_SECONDS = 60;
const CODE_MAX_ATTEMPTS = 5;
const TOKEN_TTL_HOURS = 168;

function nowSec(): number {
  return Math.floor(Date.now() / 1000);
}

function normalizeEmail(email: unknown): string {
  return String(email ?? '').trim().toLowerCase();
}

function publicUser(user: DemoUser): User {
  return { id: user.id, email: user.email, nickname: user.nickname, emailVerified: user.emailVerified, createdAt: user.createdAt };
}

function publicSession(session: DemoSession, currentId?: string): SessionInfo {
  return {
    id: session.id,
    platform: session.platform,
    clientId: session.clientId,
    userAgent: session.userAgent,
    createdAt: session.createdAt,
    expiresAt: session.expiresAt,
    current: Boolean(currentId && session.id === currentId),
  };
}

/** R7：演示层启动时静默清理刷新残留的 demo token（只执行一次） */
let staleChecked = false;
export function cleanupStaleDemoToken(): void {
  if (staleChecked) return;
  staleChecked = true;
  const token = getToken();
  if (token.startsWith('demo.') && getDb().sessions.size === 0) {
    clearSession();
    markDemoResetNotice();
    try {
      uni.removeStorageSync('syz_code_deadline');
    } catch {
      // 忽略存储异常
    }
  }
}

/** 签发会话：token = demo.<sessionId>（内存态，刷新即失效） */
function issueSession(user: DemoUser, ctx: DemoContext): { token: string; session: DemoSession } {
  const d = getDb();
  const now = nowSec();
  const session: DemoSession = {
    id: nextId('s'),
    userId: user.id,
    platform: (ctx.platform || 'h5').slice(0, 20),
    clientId: (ctx.clientId || '').slice(0, 64),
    userAgent: (ctx.userAgent || '').slice(0, 200),
    createdAt: now,
    expiresAt: now + TOKEN_TTL_HOURS * 3600,
    revokedAt: null,
  };
  d.sessions.set(session.id, session);
  return { token: `demo.${session.id}`, session };
}

function authPayload(user: DemoUser, ctx: DemoContext): AuthResponse {
  const issued = issueSession(user, ctx);
  return {
    token: issued.token,
    expiresAt: issued.session.expiresAt,
    user: publicUser(user),
    session: publicSession(issued.session, issued.session.id),
  };
}

/** 对应 auth.request_verification_code：冷却/注册查重/devCode（演示模式不发送真实邮件） */
export function requestCode(emailRaw: unknown, purposeRaw: unknown): VerificationCodeResponse {
  const email = normalizeEmail(emailRaw);
  const purpose = String(purposeRaw ?? '');
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    throw new DemoApiError(400, 'INVALID_EMAIL', '邮箱格式不正确');
  }
  if (!['register', 'login', 'reset'].includes(purpose)) {
    throw new DemoApiError(400, 'INVALID_PURPOSE', '验证码用途无效');
  }
  const d = getDb();
  const userId = d.usersByEmail.get(email);
  if (purpose === 'register' && userId) {
    throw new DemoApiError(409, 'EMAIL_TAKEN', '该邮箱已注册，请直接登录或使用邮箱验证码登录');
  }
  if ((purpose === 'login' || purpose === 'reset') && !userId) {
    throw new DemoApiError(404, 'ACCOUNT_NOT_FOUND', '该邮箱尚未注册');
  }
  const key = `${email}:${purpose}`;
  const latest = d.codes.get(key);
  const now = nowSec();
  if (latest && now - latest.createdAt < CODE_RESEND_SECONDS) {
    const retryAfter = CODE_RESEND_SECONDS - (now - latest.createdAt);
    throw new DemoApiError(429, 'CODE_TOO_FREQUENT', `验证码发送过于频繁，请 ${retryAfter} 秒后再试`, retryAfter);
  }
  const code = String(Math.floor(Math.random() * 1000000)).padStart(6, '0');
  d.codes.set(key, { code, createdAt: now, expiresAt: now + CODE_TTL_SECONDS, attempts: 0 });
  return {
    sent: false,
    purpose,
    expiresIn: CODE_TTL_SECONDS,
    resendAfter: CODE_RESEND_SECONDS,
    message: '演示模式：邮件服务未配置，验证码通过 devCode 返回',
    devCode: code,
  };
}

/** 对应 auth.verify_code：无记录/过期/锁定/不匹配 的错误链（文案照抄后端） */
function verifyCode(email: string, purpose: string, codeRaw: unknown): void {
  const d = getDb();
  const key = `${email}:${purpose}`;
  const record = d.codes.get(key);
  if (!record) throw new DemoApiError(400, 'CODE_INVALID', '验证码无效，请重新获取');
  const now = nowSec();
  if (record.expiresAt < now) throw new DemoApiError(400, 'CODE_EXPIRED', '验证码已过期，请重新获取');
  if (record.attempts >= CODE_MAX_ATTEMPTS) throw new DemoApiError(429, 'CODE_LOCKED', '尝试次数过多，请重新获取验证码');
  if (record.code !== String(codeRaw ?? '').trim()) {
    record.attempts += 1;
    throw new DemoApiError(400, 'CODE_INVALID', '验证码不正确');
  }
  d.codes.delete(key); // 消费后失效（等价后端 consumed_at）
}

export function register(body: Record<string, unknown>, ctx: DemoContext): AuthResponse {
  const email = normalizeEmail(body.email);
  const d = getDb();
  if (d.usersByEmail.has(email)) {
    throw new DemoApiError(409, 'EMAIL_TAKEN', '该邮箱已注册，请直接登录');
  }
  verifyCode(email, 'register', body.code);
  const password = String(body.password ?? '');
  if (password.length < 8) throw new DemoApiError(400, 'INVALID_PASSWORD', '密码至少 8 位');
  const user: DemoUser = {
    id: nextId('u'),
    email,
    password,
    nickname: (String(body.nickname ?? '').trim() || email.split('@')[0]).slice(0, 30),
    emailVerified: true,
    createdAt: new Date().toISOString(),
  };
  d.users.set(user.id, user);
  d.usersByEmail.set(email, user.id);
  return authPayload(user, ctx);
}

export function login(body: Record<string, unknown>, ctx: DemoContext): AuthResponse {
  const email = normalizeEmail(body.email);
  const d = getDb();
  const userId = d.usersByEmail.get(email);
  const user = userId ? d.users.get(userId) : undefined;
  if (!user) throw new DemoApiError(401, 'INVALID_CREDENTIALS', '邮箱或密码/验证码不正确');
  const password = body.password ? String(body.password) : '';
  const code = body.code ? String(body.code) : '';
  if (password) {
    if (password !== user.password) throw new DemoApiError(401, 'INVALID_CREDENTIALS', '邮箱或密码/验证码不正确');
  } else if (code) {
    verifyCode(email, 'login', code);
  } else {
    throw new DemoApiError(400, 'CREDENTIALS_REQUIRED', '请输入密码或邮箱验证码');
  }
  // 每次登录新建 session（设备列表可演示多端）
  return authPayload(user, ctx);
}

export function logout(ctx: DemoContext): { ok: boolean } {
  const { session } = requireAuth(ctx);
  session.revokedAt = nowSec();
  return { ok: true };
}

export function getMe(ctx: DemoContext): { user: User; session: SessionInfo } {
  const { user, session } = requireAuth(ctx);
  return { user: publicUser(user), session: publicSession(session, session.id) };
}

export function updateMe(nicknameRaw: unknown, ctx: DemoContext): { user: User } {
  const { user } = requireAuth(ctx);
  const nickname = String(nicknameRaw ?? '').trim().slice(0, 30);
  if (!nickname) throw new DemoApiError(400, 'INVALID_NICKNAME', '昵称不能为空');
  user.nickname = nickname;
  return { user: publicUser(user) };
}

export function listDevices(ctx: DemoContext): { items: SessionInfo[] } {
  const { user, session } = requireAuth(ctx);
  const now = nowSec();
  const items = [...getDb().sessions.values()]
    .filter((s) => s.userId === user.id && s.revokedAt === null && s.expiresAt > now)
    .map((s) => publicSession(s, session.id));
  return { items };
}

export function revokeDevice(sessionId: string, ctx: DemoContext): { ok: boolean } {
  const { user } = requireAuth(ctx);
  const session = getDb().sessions.get(sessionId);
  if (!session || session.userId !== user.id || session.revokedAt !== null) {
    throw new DemoApiError(404, 'SESSION_NOT_FOUND', '设备会话不存在或已退出');
  }
  // 后端允许撤销当前设备；UI 必须禁用当前设备入口（N54，前端责任）
  session.revokedAt = nowSec();
  return { ok: true };
}

export function resetPassword(body: Record<string, unknown>): { ok: boolean; message: string } {
  const email = normalizeEmail(body.email);
  const d = getDb();
  const userId = d.usersByEmail.get(email);
  const user = userId ? d.users.get(userId) : undefined;
  if (!user) throw new DemoApiError(404, 'ACCOUNT_NOT_FOUND', '该邮箱尚未注册');
  verifyCode(email, 'reset', body.code);
  const newPassword = String(body.newPassword ?? '');
  if (newPassword.length < 8) throw new DemoApiError(400, 'INVALID_PASSWORD', '密码至少 8 位');
  user.password = newPassword;
  // 重置成功后撤销该用户全部会话（后端语义）
  const now = nowSec();
  for (const session of d.sessions.values()) {
    if (session.userId === user.id && session.revokedAt === null) session.revokedAt = now;
  }
  return { ok: true, message: '密码已重置，请使用新密码重新登录' };
}

export function deleteAccount(passwordRaw: unknown, ctx: DemoContext): { ok: boolean; message: string } {
  const { user } = requireAuth(ctx);
  if (String(passwordRaw ?? '') !== user.password) {
    throw new DemoApiError(401, 'INVALID_CREDENTIALS', '密码不正确，无法注销账号');
  }
  const d = getDb();
  d.users.delete(user.id);
  d.usersByEmail.delete(user.email);
  d.gear.delete(user.id);
  d.trips.delete(user.id);
  d.insole.delete(user.id);
  d.llmConfigs.delete(user.id);
  const now = nowSec();
  for (const session of d.sessions.values()) {
    if (session.userId === user.id && session.revokedAt === null) session.revokedAt = now;
  }
  return { ok: true, message: '账号及关联的装备、行程、足垫记录已删除' };
}

/** 面板「使当前登录失效」：撤销当前会话（下次受保护请求 401 TOKEN_INVALID） */
export function invalidateCurrentLogin(ctx: DemoContext): boolean {
  const resolved = resolveSession(ctx.token);
  if (!resolved) return false;
  resolved.session.revokedAt = nowSec();
  return true;
}