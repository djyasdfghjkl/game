import { Camera, Color, Graphics, Label, Layers, MeshRenderer, Node, UITransform, Vec3 } from 'cc';
import { DepthSortable, DepthSortManager } from './DepthSortManager';
import { SharedRenderResources } from './SharedRenderResources';

export class SimpleNodePool {
    private pool: Node[] = [];
    private factory: () => Node;

    constructor(factory: () => Node) {
        this.factory = factory;
    }

    acquire(parent: Node): Node {
        const node = this.pool.length > 0 ? this.pool.pop()! : this.factory();
        node.active = true;
        if (node.parent !== parent) {
            parent.addChild(node);
        }
        return node;
    }

    release(node: Node) {
        node.active = false;
        this.pool.push(node);
    }
}

export interface ActiveProjectile {
    kind: 'arrow' | 'bomb' | 'toxic_bolt';
    node: Node;
    startPos: Vec3;
    targetPos: Vec3;
    elapsed: number;
    duration: number;
    arcHeight: number;
    onImpact: () => void;
}

export interface ActiveVfx {
    node: Node;
    poolKey: string;
    elapsed: number;
    duration: number;
    startScale: number;
    endScale: number;
    riseSpeed: number;
}

export interface ActiveDamageText extends DepthSortable {
    node: Node;
    label: Label;
    worldPos: Vec3;
    elapsed: number;
    duration: number;
    riseSpeed: number;
    isCrit: boolean;
    depthKey: number;
    lastSortedDepth: number;
}

interface Particle {
    node: Node;
    poolKey: string;
    vx: number;
    vy: number;
    vz: number;
    g: number;
    elapsed: number;
    life: number;
    s0: number;
    spin: number;
}

interface FlyingCoin {
    node: Node;
    sx: number;
    sy: number;
    tx: number;
    ty: number;
    cx: number;
    cy: number;
    elapsed: number;
    duration: number;
    delay: number;
    scale: number;
}

// 统一色板:只允许营地主色 + 荧光绿 / 橙红两种强调色,禁止彩虹色
const PCOLORS: Record<string, Color> = {
    p_orange: new Color(255, 158, 68, 255),
    p_bone: new Color(238, 230, 206, 255),
    p_soul: new Color(126, 255, 150, 240),
    p_gold: new Color(248, 206, 92, 255),
    p_wood: new Color(122, 86, 54, 255),
    p_ember: new Color(236, 92, 48, 255),
    p_leaf: new Color(72, 128, 62, 255),
    p_smoke: new Color(74, 64, 52, 145),
    p_dust: new Color(168, 152, 122, 130),
};

// 软粒子(球)与硬粒子(碎块)分开:烟尘用软球,骨片木屑用硬块
const SOFT_KEYS = new Set(['p_orange', 'p_ember', 'p_smoke', 'p_dust', 'p_soul', 'p_gold']);

// kind -> [colorKey, count, speed, upBoost, gravity, size, life]
// 原则:命中短促、技能高对比低数量、不用默认圆形过曝粒子
const BURSTS: Record<string, Array<[string, number, number, number, number, number, number]>> = {
    // 命中:几片骨屑 + 一点火星,短促不铺屏
    vfx_hit: [['p_bone', 3, 2.0, 1.4, 11, 0.09, 0.26], ['p_ember', 1, 2.4, 1.6, 11, 0.1, 0.22]],
    vfx_explosion: [['p_orange', 8, 4.0, 3.0, 9, 0.2, 0.5], ['p_wood', 5, 3.0, 3.4, 13, 0.14, 0.55], ['p_ember', 5, 3.4, 2.6, 9, 0.12, 0.45]],
    vfx_shockwave: [['p_dust', 7, 3.4, 1.2, 9, 0.45, 0.6], ['p_bone', 3, 2.8, 1.8, 10, 0.08, 0.38]],
    vfx_kill: [['p_bone', 4, 2.6, 2.6, 11, 0.1, 0.45], ['p_ember', 3, 2.4, 2.2, 11, 0.11, 0.4]],
    vfx_crit: [['p_gold', 6, 3.4, 2.2, 8, 0.12, 0.4]],
    vfx_heal: [['p_soul', 5, 0.7, 2.0, -1.4, 0.16, 0.7]],
    vfx_poison: [['p_leaf', 4, 0.9, 1.6, -0.8, 0.12, 0.65], ['p_smoke', 3, 0.7, 1.2, -0.5, 0.32, 0.75]],
    // 技能层:高对比低数量
    vfx_vine: [['p_leaf', 6, 1.8, 2.4, 7, 0.14, 0.55], ['p_soul', 2, 1.2, 2.0, 5, 0.12, 0.45]],
    vfx_keg: [['p_orange', 10, 4.6, 3.2, 8, 0.2, 0.6], ['p_smoke', 8, 2.2, 3.6, -0.6, 0.62, 0.95], ['p_ember', 6, 3.6, 2.8, 8, 0.13, 0.55]],
    vfx_soul: [['p_soul', 4, 0.6, 2.4, -1.2, 0.16, 0.8]],
    vfx_wall: [['p_dust', 6, 2.2, 1.6, 9, 0.5, 0.65], ['p_wood', 3, 2.6, 2.2, 12, 0.13, 0.5]],
};

const MAX_PARTICLES = 150;
const MAX_COINS = 40;

export class EffectsAndProjectilePool {
    private particles: Particle[] = [];
    private root: Node;
    private uiRoot: Node | null = null;
    private mainCam: Camera | null = null;
    private pools: Record<string, SimpleNodePool> = {};
    private textPool: SimpleNodePool | null = null;
    private coinPool: SimpleNodePool | null = null;
    private projectiles: ActiveProjectile[] = [];
    private vfxList: ActiveVfx[] = [];
    private damageTexts: ActiveDamageText[] = [];
    private coins: FlyingCoin[] = [];
    private textDepthSorter = new DepthSortManager(0.35);
    private readonly tmpScreen = new Vec3();
    private coinTargetProvider: (() => { x: number; y: number }) | null = null;
    private coinArriveHandler: (() => void) | null = null;
    /** 同屏单位越多,粒子越省:1 = 全量,越小越省 */
    private budgetScale = 1;
    /** 玩家手动选择的特效强度 0/1/2 = 低/中/高,乘在自动降级之上 */
    private qualityScale = 1;
    private autoBudget = 1;
    private damageTextOn = true;

    constructor(root: Node) {
        this.root = root;
        this.pools['arrow'] = new SimpleNodePool(() => this.createShardNode('ProjArrow', 0.12, new Color(240, 224, 150, 255)));
        this.pools['bomb'] = new SimpleNodePool(() => this.createShardNode('ProjBomb', 0.2, new Color(226, 108, 40, 255)));
        this.pools['toxic_bolt'] = new SimpleNodePool(() => this.createShardNode('ProjToxic', 0.16, new Color(126, 226, 108, 255)));
        for (const k of Object.keys(PCOLORS)) {
            this.pools[k] = new SimpleNodePool(() => (SOFT_KEYS.has(k)
                ? this.createSphereNode(k, 0.5, PCOLORS[k])
                : this.createShardNode(k, 1, PCOLORS[k])));
        }
        this.pools['vfx_vine_ring'] = new SimpleNodePool(() => this.createTorusNode('VfxVineRing', 0.6, 0.08, new Color(104, 196, 82, 255)));
        this.pools['vfx_wind'] = new SimpleNodePool(() => this.createTorusNode('VfxWind', 0.5, 0.06, new Color(152, 244, 128, 255)));
        this.pools['vfx_explosion'] = new SimpleNodePool(() => this.createTorusNode('VfxBoomRing', 0.6, 0.11, new Color(252, 148, 62, 255)));
        this.pools['vfx_heal'] = new SimpleNodePool(() => this.createTorusNode('VfxHeal', 0.55, 0.06, new Color(134, 255, 176, 255)));
        this.pools['vfx_shockwave'] = new SimpleNodePool(() => this.createTorusNode('VfxShock', 0.6, 0.08, new Color(206, 176, 104, 255)));
        this.pools['vfx_poison'] = new SimpleNodePool(() => this.createTorusNode('VfxPoison', 0.4, 0.06, new Color(104, 204, 90, 255)));
        this.pools['vfx_hit'] = new SimpleNodePool(() => this.createShardNode('VfxHit', 0.18, new Color(252, 242, 210, 255)));
        this.pools['vfx_crit'] = new SimpleNodePool(() => this.createTorusNode('VfxCrit', 0.42, 0.08, new Color(250, 208, 92, 255)));
        this.pools['vfx_kill'] = new SimpleNodePool(() => this.createTorusNode('VfxKill', 0.5, 0.09, new Color(232, 102, 78, 255)));
        this.pools['vfx_flash'] = new SimpleNodePool(() => this.createSphereNode('VfxFlash', 0.5, new Color(255, 242, 208, 255)));
        this.pools['vfx_soulflash'] = new SimpleNodePool(() => this.createSphereNode('VfxSoulFlash', 0.5, new Color(136, 255, 158, 255)));
        // 技能地面冲击环:不透明 torus,靠放大而非淡出表达范围,截图和实战都稳
        this.pools['vfx_ring_boom'] = new SimpleNodePool(() => this.createTorusNode('VfxRingBoom', 0.62, 0.12, new Color(255, 230, 168, 255)));
        this.pools['vfx_ring_soul'] = new SimpleNodePool(() => this.createTorusNode('VfxRingSoul', 0.62, 0.11, new Color(178, 255, 196, 255)));
        this.pools['vfx_ring_gold'] = new SimpleNodePool(() => this.createTorusNode('VfxRingGold', 0.6, 0.1, new Color(255, 238, 176, 255)));
    }

    bindFloatingTextLayer(uiRoot: Node, mainCam: Camera | null) {
        this.uiRoot = uiRoot;
        this.mainCam = mainCam;
        if (!this.textPool) {
            this.textPool = new SimpleNodePool(() => {
                const n = new Node('DmgText');
                n.layer = Layers.Enum.UI_2D;
                const tf = n.addComponent(UITransform);
                tf.setContentSize(160, 34);
                const lbl = n.addComponent(Label);
                lbl.fontSize = 20;
                lbl.lineHeight = 24;
                lbl.isBold = true;
                lbl.enableOutline = true;
                lbl.outlineColor = new Color(18, 16, 14, 240);
                lbl.outlineWidth = 2;
                lbl.useSystemFont = true;
                lbl.fontFamily = 'Arial';
                return n;
            });
        }
        if (!this.coinPool) {
            this.coinPool = new SimpleNodePool(() => {
                const n = new Node('CoinMote');
                n.layer = Layers.Enum.UI_2D;
                n.addComponent(UITransform).setContentSize(12, 12);
                const g = n.addComponent(Graphics);
                g.fillColor = new Color(246, 202, 84, 255);
                g.circle(0, 0, 4.2);
                g.fill();
                g.strokeColor = new Color(132, 92, 32, 230);
                g.lineWidth = 1.4;
                g.circle(0, 0, 4.2);
                g.stroke();
                g.fillColor = new Color(255, 244, 200, 210);
                g.circle(-1.2, 1.2, 1.3);
                g.fill();
                return n;
            });
        }
    }

    /** 金币 HUD 的落点(UI 坐标),由 UIManager 提供 */
    setCoinTarget(provider: () => { x: number; y: number }, onArrive: () => void) {
        this.coinTargetProvider = provider;
        this.coinArriveHandler = onArrive;
    }

    /** 同屏单位数量驱动的粒子预算:极多时优先保留金币与技能反馈 */
    setUnitBudget(unitCount: number) {
        if (unitCount > 110) this.autoBudget = 0.3;
        else if (unitCount > 70) this.autoBudget = 0.55;
        else if (unitCount > 40) this.autoBudget = 0.8;
        else this.autoBudget = 1;
        this.budgetScale = this.autoBudget * this.qualityScale;
    }

    /** 0/1/2 = 低/中/高,叠加在自动降级之上 */
    setVfxQuality(level: number) {
        this.qualityScale = level <= 0 ? 0.45 : level === 1 ? 0.8 : 1;
        this.budgetScale = this.autoBudget * this.qualityScale;
    }

    setDamageTextEnabled(on: boolean) {
        this.damageTextOn = on;
        if (!on) {
            if (this.textPool) for (const d of this.damageTexts) this.textPool.release(d.node);
            this.damageTexts.length = 0;
        }
    }

    private createShardNode(name: string, size: number, color: Color): Node {
        const n = new Node(name);
        const mr = n.addComponent(MeshRenderer);
        mr.mesh = SharedRenderResources.getBoxMesh(size, size, size * 0.6);
        mr.material = SharedRenderResources.getUnlitMaterial(color, color.a < 255, true);
        return n;
    }

    private createSphereNode(name: string, radius: number, color: Color): Node {
        const n = new Node(name);
        const mr = n.addComponent(MeshRenderer);
        mr.mesh = SharedRenderResources.getSphereMesh(radius, 8);
        mr.material = SharedRenderResources.getUnlitMaterial(color, color.a < 255, true);
        return n;
    }

    private createTorusNode(name: string, outerR: number, tubeR: number, color: Color): Node {
        const n = new Node(name);
        const mr = n.addComponent(MeshRenderer);
        mr.mesh = SharedRenderResources.getTorusMesh(outerR, tubeR, 8, 32);
        mr.material = SharedRenderResources.getUnlitMaterial(color, color.a < 255, true);
        return n;
    }

    spawnDamageText(worldPos: Vec3, text: string, color: Color, isCrit = false) {
        if (!this.uiRoot || !this.textPool || !this.mainCam || !this.damageTextOn) return;
        if (this.damageTexts.length >= 24) return;
        const node = this.textPool.acquire(this.uiRoot);
        const lbl = node.getComponent(Label)!;
        lbl.string = text;
        lbl.color = color;
        lbl.fontSize = isCrit ? 26 : 19;
        this.damageTexts.push({
            node,
            label: lbl,
            worldPos: worldPos.clone(),
            elapsed: 0,
            duration: isCrit ? 0.85 : 0.65,
            riseSpeed: isCrit ? 2.1 : 1.5,
            isCrit,
            depthKey: worldPos.z,
            lastSortedDepth: worldPos.z,
        });
        this.textDepthSorter.markDirty();
    }

    /** 击杀后的金币反馈:少量金色光点沿弧线飞向顶部金币牌,到达时计数牌回弹 */
    spawnCoinTrail(worldPos: Vec3, count = 4) {
        if (!this.uiRoot || !this.mainCam || !this.coinPool || !this.coinTargetProvider) return;
        if (this.coins.length >= MAX_COINS) return;
        this.mainCam.convertToUINode(worldPos, this.uiRoot, this.tmpScreen);
        const start = { x: this.tmpScreen.x, y: this.tmpScreen.y };
        const target = this.coinTargetProvider();
        const n = Math.max(1, Math.round(count * Math.max(0.5, this.budgetScale)));
        for (let i = 0; i < n; i++) {
            const node = this.coinPool.acquire(this.uiRoot);
            const sx = start.x + (Math.random() - 0.5) * 26;
            const sy = start.y + (Math.random() - 0.5) * 20;
            const tx = target.x + (Math.random() - 0.5) * 16;
            const ty = target.y + (Math.random() - 0.5) * 8;
            const cxp = (sx + tx) / 2 + (Math.random() - 0.5) * 90;
            const cyp = Math.max(sy, ty) + 90 + Math.random() * 70;
            node.setPosition(sx, sy, 0);
            const sc = 0.75 + Math.random() * 0.5;
            node.setScale(sc, sc, 1);
            this.coins.push({
                node,
                sx, sy, tx, ty,
                cx: cxp, cy: cyp,
                elapsed: 0,
                duration: 0.5 + Math.random() * 0.22,
                delay: i * 0.045,
                scale: sc,
            });
        }
    }

    /** 城墙受击:灰尘 + 木屑,耐久越低越频繁(由调用方控制频率) */
    spawnWallHit(worldPos: Vec3) {
        const pos = new Vec3(worldPos.x, worldPos.y + 0.4, worldPos.z);
        this.spawnVfx('vfx_wall', pos, 0.6, 1, 1.4);
        this.spawnVfx('vfx_shockwave', new Vec3(worldPos.x, 0.1, worldPos.z), 0.45, 0.5, 1.8);
    }

    spawnProjectile(
        kind: 'arrow' | 'bomb' | 'toxic_bolt',
        startPos: Vec3,
        targetPos: Vec3,
        speed: number,
        arcHeight: number,
        onImpact: () => void,
    ) {
        const node = this.pools[kind].acquire(this.root);
        node.setPosition(startPos);
        const dist = Math.max(0.5, Vec3.distance(startPos, targetPos));
        const duration = Math.max(0.18, dist / speed);
        this.projectiles.push({
            kind,
            node,
            startPos: startPos.clone(),
            targetPos: targetPos.clone(),
            elapsed: 0,
            duration,
            arcHeight,
            onImpact,
        });
    }

    /** 环形爆开:一圈粒子同时向外扩散,形状一眼能看出技能范围 */
    spawnRing(pos: Vec3, colorKey: string, count: number, speed: number, size: number, life: number, yOffset = 0.18) {
        const pool = this.pools[colorKey];
        if (!pool) return;
        const n = Math.max(8, Math.round(count * Math.max(0.5, this.budgetScale)));
        for (let i = 0; i < n; i++) {
            if (this.particles.length >= MAX_PARTICLES) return;
            const a = (i / n) * Math.PI * 2;
            const node = pool.acquire(this.root);
            node.setPosition(pos.x + Math.cos(a) * 0.35, pos.y + yOffset, pos.z + Math.sin(a) * 0.35);
            node.setScale(size, size, size);
            this.particles.push({
                node,
                poolKey: colorKey,
                vx: Math.cos(a) * speed,
                vy: 0.5,
                vz: Math.sin(a) * speed,
                g: 2.4,
                elapsed: 0,
                life,
                s0: size,
                spin: 0,
            });
        }
    }

    /** 技能核心闪光:一颗大亮球,存在很短但对比极高 */
    spawnFlash(pos: Vec3, colorKey: string, size: number, life: number) {
        const pool = this.pools[colorKey];
        if (!pool) return;
        if (this.particles.length >= MAX_PARTICLES) return;
        const node = pool.acquire(this.root);
        node.setPosition(pos.x, pos.y + 0.5, pos.z);
        node.setScale(size, size, size);
        this.particles.push({
            node,
            poolKey: colorKey,
            vx: 0,
            vy: 0,
            vz: 0,
            g: 0,
            elapsed: 0,
            life,
            s0: size,
            spin: 0,
        });
    }

    spawnVfx(poolKey: string, pos: Vec3, duration: number, startScale: number, endScale: number, riseSpeed = 0, yOffset = 0.14) {
        const burst = BURSTS[poolKey];
        if (burst) {
            for (const [ck, cnt, spd, up, g, size, life] of burst) {
                const scaled = Math.max(1, Math.round(cnt * this.budgetScale));
                for (let i = 0; i < scaled; i++) {
                    if (this.particles.length >= MAX_PARTICLES) return;
                    const a = Math.random() * Math.PI * 2;
                    const sp = spd * (0.4 + Math.random() * 0.8);
                    const n = this.pools[ck].acquire(this.root);
                    n.setPosition(pos.x, pos.y + 0.1, pos.z);
                    n.setRotationFromEuler(Math.random() * 360, Math.random() * 360, 0);
                    const s0 = size * (0.6 + Math.random() * 0.8);
                    n.setScale(s0, s0, s0);
                    this.particles.push({
                        node: n,
                        poolKey: ck,
                        vx: Math.cos(a) * sp,
                        vy: up * (0.5 + Math.random()),
                        vz: Math.sin(a) * sp,
                        g,
                        elapsed: 0,
                        life: life * (0.7 + Math.random() * 0.6),
                        s0,
                        spin: (Math.random() - 0.5) * 540,
                    });
                }
            }
            return;
        }
        const pool = this.pools[poolKey];
        if (!pool) return;
        if (this.vfxList.length >= 40) return;
        const node = pool.acquire(this.root);
        node.setPosition(pos.x, pos.y + yOffset, pos.z);
        node.setScale(startScale, startScale, startScale);
        this.vfxList.push({ node, poolKey, elapsed: 0, duration, startScale, endScale, riseSpeed });
    }

    update(dt: number) {
        for (let i = this.projectiles.length - 1; i >= 0; i--) {
            const p = this.projectiles[i];
            p.elapsed += dt;
            const t = Math.min(1, p.elapsed / p.duration);
            const x = p.startPos.x + (p.targetPos.x - p.startPos.x) * t;
            const z = p.startPos.z + (p.targetPos.z - p.startPos.z) * t;
            const y = p.startPos.y + (p.targetPos.y - p.startPos.y) * t + Math.sin(t * Math.PI) * p.arcHeight;
            p.node.setPosition(x, y, z);
            if (t >= 1) {
                this.pools[p.kind].release(p.node);
                this.projectiles.splice(i, 1);
                p.onImpact();
            }
        }

        for (let i = this.particles.length - 1; i >= 0; i--) {
            const q = this.particles[i];
            q.elapsed += dt;
            const t = q.elapsed / q.life;
            if (t >= 1) {
                this.pools[q.poolKey].release(q.node);
                this.particles.splice(i, 1);
                continue;
            }
            q.vy -= q.g * dt;
            const c = q.node.position;
            let ny = c.y + q.vy * dt;
            if (ny < 0.04) { ny = 0.04; q.vy = 0; q.vx *= 0.8; q.vz *= 0.8; }
            q.node.setPosition(c.x + q.vx * dt, ny, c.z + q.vz * dt);
            const sc = q.s0 * (1 - t * t);
            q.node.setScale(sc, sc, sc);
            const e = q.node.eulerAngles;
            q.node.setRotationFromEuler(e.x + q.spin * dt, e.y + q.spin * dt * 0.6, e.z);
        }

        for (let i = this.vfxList.length - 1; i >= 0; i--) {
            const v = this.vfxList[i];
            v.elapsed += dt;
            const t = Math.min(1, v.elapsed / v.duration);
            const s = v.startScale + (v.endScale - v.startScale) * t;
            v.node.setScale(s, s, s);
            if (v.riseSpeed !== 0) {
                const cur = v.node.position;
                v.node.setPosition(cur.x, cur.y + v.riseSpeed * dt, cur.z);
            }
            if (t >= 1) {
                this.pools[v.poolKey].release(v.node);
                this.vfxList.splice(i, 1);
            }
        }

        // 金币光点:二次贝塞尔弧线飞向 HUD,到达后触发计数回弹
        for (let i = this.coins.length - 1; i >= 0; i--) {
            const c = this.coins[i];
            if (c.delay > 0) {
                c.delay -= dt;
                continue;
            }
            c.elapsed += dt;
            const t = Math.min(1, c.elapsed / c.duration);
            const ease = t * t * (3 - 2 * t);
            const inv = 1 - ease;
            const x = inv * inv * c.sx + 2 * inv * ease * c.cx + ease * ease * c.tx;
            const y = inv * inv * c.sy + 2 * inv * ease * c.cy + ease * ease * c.ty;
            c.node.setPosition(x, y, 0);
            const sc = c.scale * (1 - 0.35 * t);
            c.node.setScale(sc, sc, 1);
            if (t >= 1) {
                this.coinPool!.release(c.node);
                this.coins.splice(i, 1);
                this.coinArriveHandler?.();
            }
        }

        if (this.mainCam && this.uiRoot) {
            for (let i = this.damageTexts.length - 1; i >= 0; i--) {
                const d = this.damageTexts[i];
                d.elapsed += dt;
                d.worldPos.y += d.riseSpeed * dt;
                this.mainCam.convertToUINode(d.worldPos, this.uiRoot, this.tmpScreen);
                d.node.setPosition(this.tmpScreen.x, this.tmpScreen.y, 0);
                const t = d.elapsed / d.duration;
                const sc = d.isCrit ? (t < 0.2 ? 1.35 : 1.05 - t * 0.25) : 1.0 - t * 0.15;
                d.node.setScale(sc, sc, 1);
                if (d.elapsed >= d.duration) {
                    this.textPool!.release(d.node);
                    this.damageTexts.splice(i, 1);
                    this.textDepthSorter.markDirty();
                } else {
                    d.depthKey = d.worldPos.z;
                    this.textDepthSorter.checkItem(d);
                }
            }
            this.textDepthSorter.applyIfDirty(this.damageTexts);
        }
    }

    getDebugCounts() {
        return {
            particles: this.particles.length,
            vfx: this.vfxList.length,
            coins: this.coins.length,
            projectiles: this.projectiles.length,
            budgetScale: this.budgetScale,
        };
    }

    /** 调试:导出当前特效节点状态,排查"特效跑了但看不见" */
    dumpVfx() {
        const items = this.vfxList.map((v) => {
            const wp = v.node.worldPosition;
            return {
                key: v.poolKey,
                active: v.node.active,
                inHierarchy: v.node.activeInHierarchy,
                pos: [+wp.x.toFixed(2), +wp.y.toFixed(2), +wp.z.toFixed(2)],
                scale: +v.node.scale.x.toFixed(2),
                t: +(v.elapsed / v.duration).toFixed(2),
            };
        });
        const ps = this.particles.slice(0, 6).map((p) => {
            const wp = p.node.worldPosition;
            return {
                key: p.poolKey,
                pos: [+wp.x.toFixed(2), +wp.y.toFixed(2), +wp.z.toFixed(2)],
                scale: +p.node.scale.x.toFixed(2),
                t: +(p.elapsed / p.life).toFixed(2),
            };
        });
        return {
            rootName: this.root.name,
            rootActive: this.root.activeInHierarchy,
            rootPos: [+this.root.worldPosition.x.toFixed(2), +this.root.worldPosition.y.toFixed(2), +this.root.worldPosition.z.toFixed(2)],
            items,
            particles: ps,
        };
    }

    clearAll() {
        for (const q of this.particles) this.pools[q.poolKey].release(q.node);
        this.particles.length = 0;
        for (const p of this.projectiles) {
            this.pools[p.kind].release(p.node);
        }
        this.projectiles.length = 0;
        for (const v of this.vfxList) {
            this.pools[v.poolKey].release(v.node);
        }
        this.vfxList.length = 0;
        if (this.textPool) {
            for (const d of this.damageTexts) {
                this.textPool.release(d.node);
            }
        }
        this.damageTexts.length = 0;
        if (this.coinPool) {
            for (const c of this.coins) this.coinPool.release(c.node);
        }
        this.coins.length = 0;
    }
}
