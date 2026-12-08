import { Color, MeshRenderer, Node, Vec3 } from 'cc';
import { AnimationController } from './AnimationController';
import { HealthBarManager } from './HealthBarManager';
import { MetaModifiers } from './MetaProgression';
import { SharedRenderResources } from './SharedRenderResources';
import { Faction, UNIT_CONFIGS, UnitDefinition, UnitId, getScaledStats } from './UnitConfig';
import { UnitIndicatorManager } from './UnitIndicatorManager';

export type UnitAIState = 'move' | 'attack' | 'heal' | 'dead';

// Models read better when slightly smaller than the lane spacing. Keep the
// collision radii unchanged so dense waves still separate cleanly.
const VISUAL_SCALE_BOOST = 1.45;
const HIT_FLASH_COLOR = new Color(255, 245, 210, 220);

export class UnitEntity {
    uid: number;
    readonly unitId: UnitId;
    faction: Faction;
    readonly config: UnitDefinition;
    level: number;
    readonly node: Node;
    readonly animCtrl: AnimationController;

    maxHp: number;
    hp: number;
    attack: number;
    armor: number;
    moveSpeed: number;
    attackInterval: number;
    healAmount: number;
    state: UnitAIState = 'move';

    attackCooldown = 0;
    pendingHitTimer = -1;
    pendingHitCallback: (() => void) | null = null;
    healCooldown = 0;
    retargetTimer = 0;
    hasDoneFirstHit = false;
    soulRewarded = false;
    deathTimer = 0;
    hitFlashTimer = 0;
    targetUnit: UnitEntity | null = null;
    targetingBase = false;

    // 主动技能留下的状态:藤蔓缠绕定身、战鼓冲锋加速加攻
    stunTimer = 0;
    buffTimer = 0;
    private baseAttack = 0;
    private baseMoveSpeed = 0;
    private buffSpeedMult = 1;
    private buffAtkMult = 1;

    private hitFlashNode: Node;
    private modelNode: Node | null = null;
    private hpBars: HealthBarManager;
    private indicators: UnitIndicatorManager;

    constructor(
        uid: number,
        unitId: UnitId,
        faction: Faction,
        level: number,
        spawnPos: Vec3,
        hpBars: HealthBarManager,
        indicators: UnitIndicatorManager,
        modifiers: MetaModifiers,
    ) {
        this.uid = uid;
        this.unitId = unitId;
        this.faction = faction;
        this.config = UNIT_CONFIGS[unitId];
        this.level = level;
        this.hpBars = hpBars;
        this.indicators = indicators;

        this.maxHp = 0;
        this.hp = 0;
        this.attack = 0;
        this.armor = 0;
        this.moveSpeed = 0;
        this.attackInterval = 1;
        this.healAmount = 0;
        this.applyProgressionStats(level, modifiers);
        this.animCtrl = new AnimationController(this.config.animations);

        this.node = new Node(`Unit_${faction}_${unitId}_${uid}`);
        this.node.setPosition(spawnPos);
        this.node.setRotationFromEuler(0, faction === 'left' ? 90 : -90, 0);

        const isBoss = unitId === 'tyrant';

        // Lightweight hit-flash shell (toggled briefly on damage)
        this.hitFlashNode = new Node('HitFlash');
        const hfMr = this.hitFlashNode.addComponent(MeshRenderer);
        hfMr.mesh = SharedRenderResources.getSphereMesh(isBoss ? 0.86 : 0.38, 8);
        hfMr.material = SharedRenderResources.getUnlitMaterial(HIT_FLASH_COLOR, true);
        this.hitFlashNode.setPosition(0, isBoss ? 1.12 : 0.62, 0);
        this.hitFlashNode.active = false;
        this.node.addChild(this.hitFlashNode);

        this.registerVisualOverlays(spawnPos.x, spawnPos.z);
    }

    private registerVisualOverlays(x: number, z: number) {
        const isBoss = this.unitId === 'tyrant';
        const rBase = this.config.collisionRadius * VISUAL_SCALE_BOOST * 0.88;
        this.hpBars.register(this.uid, this.faction, isBoss, x, z, this.hp, this.maxHp);
        // 阵营用脚下细环表达,模型本身保持原色
        this.indicators.register(this.uid, this.faction, rBase, true, x, z);
    }

    syncOverlayPositions() {
        const p = this.node.position;
        this.hpBars.syncPosition(this.uid, p.x, p.z);
        this.indicators.syncPosition(this.uid, p.x, p.z);
    }

    cleanupOverlays() {
        this.hpBars.unregister(this.uid);
        this.indicators.unregister(this.uid);
    }

    hasModel(): boolean {
        return this.modelNode !== null;
    }

    resetForReuse(
        uid: number,
        faction: Faction,
        level: number,
        spawnPos: Vec3,
        modifiers: MetaModifiers,
    ) {
        this.cleanupOverlays();
        this.uid = uid;
        this.faction = faction;
        this.level = level;
        this.applyProgressionStats(level, modifiers);
        this.state = 'move';
        this.attackCooldown = 0;
        this.pendingHitTimer = -1;
        this.pendingHitCallback = null;
        this.healCooldown = 0;
        this.retargetTimer = 0;
        this.hasDoneFirstHit = false;
        this.soulRewarded = false;
        this.deathTimer = 0;
        this.hitFlashTimer = 0;
        this.targetUnit = null;
        this.targetingBase = false;
        this.stunTimer = 0;
        this.buffTimer = 0;
        this.buffSpeedMult = 1;
        this.buffAtkMult = 1;
        this.node.active = true;
        this.node.setPosition(spawnPos);
        this.node.setRotationFromEuler(0, faction === 'left' ? 90 : -90, 0);
        this.hitFlashNode.active = false;
        this.registerVisualOverlays(spawnPos.x, spawnPos.z);
        if (this.modelNode) {
            this.animCtrl.play('run', true);
        }
    }

    attachModel(modelNode: Node) {
        this.modelNode = modelNode;
        const s = this.config.modelScale * VISUAL_SCALE_BOOST;
        modelNode.setScale(s, s, s);
        this.node.addChild(modelNode);
        // 保留模型自身的材质与配色,阵营只用脚下细环 + 血条颜色区分,
        // 避免整只单位被涂成一块纯色剪影(细节全丢,远看像色块)
        this.animCtrl.bind(modelNode);
        this.animCtrl.play('run', true);
    }

    get isAlive(): boolean {
        return this.state !== 'dead' && this.hp > 0;
    }

    get pos(): Vec3 {
        return this.node.position;
    }

    getProjectileOrigin(): Vec3 {
        const p = this.node.position;
        const dir = this.faction === 'left' ? 1 : -1;
        const y = this.unitId === 'tyrant' ? 1.62 : 1.02;
        return new Vec3(p.x + dir * 0.42, y, p.z);
    }

    private applyProgressionStats(level: number, modifiers: MetaModifiers) {
        const scaled = getScaledStats(this.unitId, level);
        const bossMultiplier = this.unitId === 'tyrant' ? modifiers.tyrantMultiplier : 1;
        this.maxHp = Math.round(scaled.maxHp * modifiers.hpMultiplier * bossMultiplier);
        this.hp = this.maxHp;
        this.attack = Math.round(scaled.attack * modifiers.attackMultiplier * bossMultiplier);
        this.armor = this.config.armor + modifiers.armorBonus;
        this.moveSpeed = this.config.moveSpeed * modifiers.moveSpeedMultiplier;
        this.attackInterval = this.config.attackInterval * modifiers.attackIntervalMultiplier;
        this.healAmount = Math.round((this.config.healAmount || 0) * modifiers.healMultiplier);
        this.baseAttack = this.attack;
        this.baseMoveSpeed = this.moveSpeed;
        this.buffSpeedMult = 1;
        this.buffAtkMult = 1;
        this.buffTimer = 0;
    }

    /** 藤蔓缠绕:定身,期间只挨打不移动 */
    applyStun(seconds: number) {
        if (!this.isAlive) return;
        this.stunTimer = Math.max(this.stunTimer, seconds);
    }

    /** 战鼓冲锋:短时间提升移速与攻击 */
    applyBuff(seconds: number, speedMult: number, atkMult: number) {
        if (!this.isAlive) return;
        this.buffTimer = Math.max(this.buffTimer, seconds);
        this.buffSpeedMult = Math.max(this.buffSpeedMult, speedMult);
        this.buffAtkMult = Math.max(this.buffAtkMult, atkMult);
        this.attack = Math.round(this.baseAttack * this.buffAtkMult);
        this.moveSpeed = this.baseMoveSpeed * this.buffSpeedMult;
    }

    tickBuffs(dt: number) {
        if (this.stunTimer > 0) {
            this.stunTimer = Math.max(0, this.stunTimer - dt);
        }
        if (this.buffTimer > 0) {
            this.buffTimer -= dt;
            if (this.buffTimer <= 0) {
                this.buffTimer = 0;
                this.buffSpeedMult = 1;
                this.buffAtkMult = 1;
                this.attack = this.baseAttack;
                this.moveSpeed = this.baseMoveSpeed;
            }
        }
    }


    applyDamage(amount: number): number {
        if (!this.isAlive) return 0;
        const dmg = Math.max(1, Math.round(amount));
        this.hp = Math.max(0, this.hp - dmg);
        this.hitFlashTimer = 0.11;
        this.hitFlashNode.active = true;
        this.hpBars.updateHp(this.uid, this.hp, this.maxHp);
        if (this.hp <= 0) {
            this.state = 'dead';
            this.pendingHitTimer = -1;
            this.pendingHitCallback = null;
            this.targetUnit = null;
            this.targetingBase = false;
            this.deathTimer = 1.4;
            this.hpBars.unregister(this.uid);
            this.animCtrl.play('death', true);
        }
        return dmg;
    }

    tickVisualFeedback(dt: number) {
        if (this.hitFlashTimer > 0) {
            this.hitFlashTimer -= dt;
            if (this.hitFlashTimer <= 0) {
                this.hitFlashNode.active = false;
            }
        }
    }

    applyHeal(amount: number): number {
        if (!this.isAlive || this.hp >= this.maxHp) return 0;
        const before = this.hp;
        this.hp = Math.min(this.maxHp, this.hp + Math.round(amount));
        this.hpBars.updateHp(this.uid, this.hp, this.maxHp);
        return this.hp - before;
    }
}
