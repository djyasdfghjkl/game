import { Color, Vec3 } from 'cc';
import { EffectsAndProjectilePool } from './ObjectPool';
import { Faction } from './UnitConfig';
import { UnitEntity } from './UnitEntity';

export type ActiveSkillId = 'vines' | 'drum' | 'keg' | 'totem';

export interface ActiveSkillDef {
    id: ActiveSkillId;
    name: string;
    hint: string;
    /** 圆形按钮内的骨白剪影代号,由 UIManager 负责绘制 */
    icon: 'vine' | 'drum' | 'keg' | 'totem';
    cooldown: number;
    accent: Color;
}

export interface ActiveSkillRuntimeState {
    id: ActiveSkillId;
    cooldownLeft: number;
    cooldown: number;
    ready: boolean;
}

/** 四个原创哥布林主动技能:控场、冲锋、高风险爆破、治疗 */
export const ACTIVE_SKILLS: ActiveSkillDef[] = [
    {
        id: 'vines',
        name: '藤蔓缠绕',
        hint: '缠住最密集的敌群，定身 2.6 秒',
        icon: 'vine',
        cooldown: 14,
        accent: new Color(126, 226, 108, 255),
    },
    {
        id: 'drum',
        name: '战鼓冲锋',
        hint: '全员移速 +45%、攻击 +20%，持续 5 秒',
        icon: 'drum',
        cooldown: 18,
        accent: new Color(239, 193, 74, 255),
    },
    {
        id: 'keg',
        name: '火药桶',
        hint: '大范围爆炸，敌我都会被炸伤',
        icon: 'keg',
        cooldown: 22,
        accent: new Color(240, 100, 40, 255),
    },
    {
        id: 'totem',
        name: '灵魂图腾',
        hint: '图腾共鸣，全体友军回复 18% 生命',
        icon: 'totem',
        cooldown: 26,
        accent: new Color(124, 255, 170, 255),
    },
];

export const ACTIVE_SKILL_MAP: Record<ActiveSkillId, ActiveSkillDef> = ACTIVE_SKILLS.reduce(
    (acc, def) => { acc[def.id] = def; return acc; },
    {} as Record<ActiveSkillId, ActiveSkillDef>,
);

/** 共享冷却:任意技能释放后 1.2 秒内不能连点,避免误触叠放 */
const SHARED_COOLDOWN = 1.2;

export interface SkillCastContext {
    units: UnitEntity[];
    vfxPool: EffectsAndProjectilePool;
    playerFaction: Faction;
}

function distanceXZ(a: Vec3, b: Vec3): number {
    const dx = a.x - b.x;
    const dz = a.z - b.z;
    return Math.sqrt(dx * dx + dz * dz);
}

/** 找出敌群最密集的位置：以每个敌人为中心统计半径内同伴数量,取最高分 */
function densestCluster(units: UnitEntity[], faction: Faction, radius: number): { center: Vec3; count: number } | null {
    let best: { center: Vec3; count: number } | null = null;
    for (const u of units) {
        if (!u.isAlive || u.faction !== faction) continue;
        let count = 0;
        for (const other of units) {
            if (!other.isAlive || other.faction !== faction) continue;
            if (distanceXZ(u.pos, other.pos) <= radius) count++;
        }
        if (!best || count > best.count) {
            best = { center: new Vec3(u.pos.x, 0, u.pos.z), count };
        }
    }
    return best;
}

export class ActiveSkillSystem {
    private timers: Record<ActiveSkillId, number> = { vines: 0, drum: 0, keg: 0, totem: 0 };
    private sharedTimer = 0;

    reset() {
        this.timers = { vines: 0, drum: 0, keg: 0, totem: 0 };
        this.sharedTimer = 0;
    }

    update(dt: number) {
        for (const def of ACTIVE_SKILLS) {
            if (this.timers[def.id] > 0) {
                this.timers[def.id] = Math.max(0, this.timers[def.id] - dt);
            }
        }
        if (this.sharedTimer > 0) this.sharedTimer = Math.max(0, this.sharedTimer - dt);
    }

    isReady(id: ActiveSkillId): boolean {
        return this.timers[id] <= 0 && this.sharedTimer <= 0;
    }

    getStates(): ActiveSkillRuntimeState[] {
        return ACTIVE_SKILLS.map((def) => ({
            id: def.id,
            cooldownLeft: this.timers[def.id],
            cooldown: def.cooldown,
            ready: this.isReady(def.id),
        }));
    }

    cast(id: ActiveSkillId, ctx: SkillCastContext): { ok: boolean; reason?: string } {
        const def = ACTIVE_SKILL_MAP[id];
        if (!def) return { ok: false, reason: '未知技能' };
        if (this.timers[id] > 0) {
            return { ok: false, reason: `「${def.name}」还需 ${Math.ceil(this.timers[id])} 秒` };
        }
        if (this.sharedTimer > 0) {
            return { ok: false, reason: '技能正在冷却' };
        }
        const executed = this.execute(id, ctx);
        if (!executed.ok) return executed;
        this.timers[id] = def.cooldown;
        this.sharedTimer = SHARED_COOLDOWN;
        return { ok: true };
    }

    private execute(id: ActiveSkillId, ctx: SkillCastContext): { ok: boolean; reason?: string } {
        const { units, vfxPool } = ctx;
        const enemyFaction: Faction = ctx.playerFaction === 'left' ? 'right' : 'left';

        if (id === 'vines') {
            const cluster = densestCluster(units, enemyFaction, 3.4);
            if (!cluster) return { ok: false, reason: '战场上没有可缠绕的敌人' };
            const radius = 5.2;
            let snared = 0;
            for (const u of units) {
                if (!u.isAlive || u.faction !== enemyFaction) continue;
                if (distanceXZ(cluster.center, u.pos) > radius) continue;
                u.applyStun(2.6);
                u.applyDamage(24);
                vfxPool.spawnVfx('vfx_vine', new Vec3(u.pos.x, 0.1, u.pos.z), 0.9, 0.6, 2.4);
                snared++;
            }
            // 藤蔓:绿环从落点扩散 + 核心闪光 + 粒子环,三个通道同时给,保证一眼可见
            vfxPool.spawnVfx('vfx_ring_soul', new Vec3(cluster.center.x, 0, cluster.center.z), 0.85, 1.0, 6.4, 0, 0.42);
            vfxPool.spawnRing(cluster.center, 'p_soul', 18, 4.6, 0.24, 0.8);
            vfxPool.spawnFlash(cluster.center, 'p_soul', 2.4, 0.55);
            return { ok: snared > 0, reason: snared > 0 ? undefined : '藤蔓没有抓到目标' };
        }

        if (id === 'drum') {
            let buffed = 0;
            for (const u of units) {
                if (!u.isAlive || u.faction !== ctx.playerFaction) continue;
                u.applyBuff(5, 1.45, 1.2);
                vfxPool.spawnRing(new Vec3(u.pos.x, 0, u.pos.z), 'p_soul', 8, 2.2, 0.12, 0.5, 0.1);
                // 每个受鼓舞单位脚下亮一圈,数量多时只给前 10 个,避免刷爆特效池
                if (buffed < 10) {
                    vfxPool.spawnVfx('vfx_wind', new Vec3(u.pos.x, 0, u.pos.z), 0.55, 0.5, 2.1, 0, 0.18);
                }
                buffed++;
            }
            return { ok: buffed > 0, reason: buffed > 0 ? undefined : '没有可以鼓舞的单位' };
        }

        if (id === 'keg') {
            const cluster = densestCluster(units, enemyFaction, 3.0);
            const center = cluster ? cluster.center : new Vec3(0, 0, 0);
            const radius = 3.4;
            for (const u of units) {
                if (!u.isAlive) continue;
                if (distanceXZ(center, u.pos) > radius + u.config.collisionRadius) continue;
                const friendly = u.faction === ctx.playerFaction;
                u.applyDamage(friendly ? 70 : 120);
                if (friendly) {
                    // 友军被误伤的反馈必须清晰:橙红闪烁 + 头顶提示
                    vfxPool.spawnDamageText(
                        new Vec3(u.pos.x, 1.7, u.pos.z),
                        '误伤 -70',
                        new Color(255, 138, 96, 255),
                        false,
                    );
                }
            }
            // 火药桶:亮金环扩到技能半径,配核心闪光 + 木屑火星
            vfxPool.spawnVfx('vfx_ring_boom', new Vec3(center.x, 0, center.z), 0.8, 1.0, 6.8, 0, 0.42);
            vfxPool.spawnVfx('vfx_keg', center, 0.75, 0.5, 4.2);
            vfxPool.spawnRing(center, 'p_orange', 22, 6.4, 0.3, 0.85);
            vfxPool.spawnFlash(center, 'p_gold', 3.4, 0.55);
            return { ok: true };
        }

        // totem
        let healed = 0;
        vfxPool.spawnVfx('vfx_ring_soul', new Vec3(0, 0, 0), 1.1, 1.0, 8.0, 0, 0.42);
        vfxPool.spawnRing(new Vec3(0, 0, 0), 'p_soul', 24, 5.4, 0.24, 1.0);
        vfxPool.spawnFlash(new Vec3(0, 0.2, 0), 'p_soul', 2.8, 0.6);
        for (const u of units) {
            if (!u.isAlive || u.faction !== ctx.playerFaction) continue;
            const amount = Math.max(12, Math.round(u.maxHp * 0.18));
            if (u.applyHeal(amount) > 0) healed++;
            vfxPool.spawnVfx('vfx_soul', new Vec3(u.pos.x, 0.15, u.pos.z), 0.85, 0.5, 2.2, 0.9);
        }
        return { ok: healed > 0, reason: healed > 0 ? undefined : '友军都是满血' };
    }
}
