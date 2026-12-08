import { Node, Prefab, Vec3, instantiate, resources } from 'cc';
import { BuildingSystem } from './BuildingSystem';
import { CombatSystem } from './CombatSystem';
import { DeploySystem } from './DeploySystem';
import { HealthBarManager } from './HealthBarManager';
import { MetaModifiers } from './MetaProgression';
import { EffectsAndProjectilePool } from './ObjectPool';
import { SkillSystem } from './SkillSystem';
import { TargetSystem } from './TargetSystem';
import { BATTLE_RULES, Faction, UNIT_CONFIGS, UnitId } from './UnitConfig';
import { UnitEntity } from './UnitEntity';
import { UnitIndicatorManager } from './UnitIndicatorManager';

const SPATIAL_CELL_SIZE = 2.2;

function getFormationRank(unitId: UnitId): number {
    if (unitId === 'shield' || unitId === 'tyrant') return 0; // Frontline tank
    if (unitId === 'archer' || unitId === 'shaman' || unitId === 'pyro') return 2; // Backline ranged/support
    return 1; // Standard melee/spear/assassin
}

export class UnitManager {
    private root: Node;
    private units: UnitEntity[] = [];
    private unitPools: Record<string, UnitEntity[]> = {};
    private nextUid = 1;
    private prefabCache: Record<string, Prefab> = {};
    private pendingLoad: Record<string, ((p: Prefab | null) => void)[]> = {};
    private hpBars: HealthBarManager;
    private indicators: UnitIndicatorManager;
    private spatialBuckets: Map<number, UnitEntity[]> = new Map();
    private bucketPool: UnitEntity[][] = [];
    private modifiersProvider: () => MetaModifiers;
    private onUnitKilled?: (unit: UnitEntity) => void;

    constructor(
        root: Node,
        modifiersProvider: () => MetaModifiers,
        onUnitKilled?: (unit: UnitEntity) => void,
    ) {
        this.root = root;
        this.hpBars = new HealthBarManager(root);
        this.indicators = new UnitIndicatorManager(root);
        this.modifiersProvider = modifiersProvider;
        this.onUnitKilled = onUnitKilled;
    }

    getAllUnits(): UnitEntity[] {
        return this.units;
    }

    spawnUnit(unitId: UnitId, faction: Faction, level: number, laneOffsetZ: number): UnitEntity {
        const spawnX = faction === 'left'
            ? -BATTLE_RULES.battlefieldHalfWidth + 2.4
            : BATTLE_RULES.battlefieldHalfWidth - 2.4;
        const clampedZ = Math.max(-BATTLE_RULES.laneHalfDepth, Math.min(BATTLE_RULES.laneHalfDepth, laneOffsetZ));
        const spawnPos = new Vec3(spawnX, 0, clampedZ);

        const pool = this.unitPools[unitId];
        let unit: UnitEntity;
        if (pool && pool.length > 0) {
            unit = pool.pop()!;
            unit.resetForReuse(this.nextUid++, faction, level, spawnPos, this.modifiersProvider());
        } else {
            unit = new UnitEntity(
                this.nextUid++,
                unitId,
                faction,
                level,
                spawnPos,
                this.hpBars,
                this.indicators,
                this.modifiersProvider(),
            );
            this.root.addChild(unit.node);
        }
        this.units.push(unit);

        if (!unit.hasModel()) {
            this.loadModelPrefab(UNIT_CONFIGS[unitId].modelPath, (prefab) => {
                if (!prefab || !unit.node.isValid || unit.hasModel()) return;
                const modelNode = instantiate(prefab);
                unit.attachModel(modelNode);
            });
        }
        return unit;
    }

    private recycleUnit(unit: UnitEntity) {
        unit.pendingHitTimer = -1;
        unit.pendingHitCallback = null;
        unit.targetUnit = null;
        unit.targetingBase = false;
        unit.cleanupOverlays();
        unit.node.active = false;
        if (!this.unitPools[unit.unitId]) {
            this.unitPools[unit.unitId] = [];
        }
        this.unitPools[unit.unitId].push(unit);
    }

    private loadModelPrefab(path: string, cb: (p: Prefab | null) => void) {
        if (this.prefabCache[path]) {
            cb(this.prefabCache[path]);
            return;
        }
        if (this.pendingLoad[path]) {
            this.pendingLoad[path].push(cb);
            return;
        }
        this.pendingLoad[path] = [cb];
        resources.load(path, Prefab, (err, prefab) => {
            const callbacks = this.pendingLoad[path] || [];
            delete this.pendingLoad[path];
            if (!err && prefab) {
                this.prefabCache[path] = prefab;
                for (const fn of callbacks) fn(prefab);
            } else {
                console.warn('[UnitManager] Failed to load model:', path, err);
                for (const fn of callbacks) fn(null);
            }
        });
    }

    update(
        dt: number,
        buildings: BuildingSystem,
        deploy: DeploySystem,
        vfxPool: EffectsAndProjectilePool,
    ) {
        // Compute live frontline anchor per faction so shield/frontline lead and archer/shaman stay behind
        let leftFrontX = -BATTLE_RULES.battlefieldHalfWidth;
        let hasLeftFront = false;
        let rightFrontX = BATTLE_RULES.battlefieldHalfWidth;
        let hasRightFront = false;
        for (let i = 0; i < this.units.length; i++) {
            const u = this.units[i];
            if (!u.isAlive) continue;
            const rank = getFormationRank(u.unitId);
            if (rank <= 1) {
                if (u.faction === 'left') {
                    if (!hasLeftFront || u.pos.x > leftFrontX) leftFrontX = u.pos.x;
                    hasLeftFront = true;
                } else {
                    if (!hasRightFront || u.pos.x < rightFrontX) rightFrontX = u.pos.x;
                    hasRightFront = true;
                }
            }
        }

        // 1. Update timers, AI, movement, and combat
        for (let i = this.units.length - 1; i >= 0; i--) {
            const u = this.units[i];
            u.tickVisualFeedback(dt);
            u.tickBuffs(dt);
            if (!u.isAlive) {
                if (!u.soulRewarded) {
                    u.soulRewarded = true;
                    this.onUnitKilled?.(u);
                }
                u.deathTimer -= dt;
                if (u.deathTimer <= 0) {
                    deploy.releasePopulation(u.faction, u.unitId);
                    this.recycleUnit(u);
                    this.units.splice(i, 1);
                }
                continue;
            }

            if (u.attackCooldown > 0) u.attackCooldown -= dt;
            if (u.healCooldown > 0) u.healCooldown -= dt;
            if (u.retargetTimer > 0) u.retargetTimer -= dt;

            // Pending hit-frame callback
            if (u.pendingHitTimer >= 0) {
                u.pendingHitTimer -= dt;
                if (u.pendingHitTimer <= 0) {
                    u.pendingHitTimer = -1;
                    const fn = u.pendingHitCallback;
                    u.pendingHitCallback = null;
                    if (fn) fn();
                }
            }

            // Shaman priority: heal wounded allies every 2s
            if (u.unitId === 'shaman' && SkillSystem.tryShamanHeal(u, this.units, vfxPool)) {
                u.state = 'heal';
                continue;
            }

            const enemyBase = buildings.getEnemyBase(u.faction);
            // Throttled retargeting: re-query every 0.2s or when current target dies/missing
            let targetDist = Infinity;
            let targetUnit = u.targetUnit;
            let targetBase = u.targetingBase ? enemyBase : null;
            if (targetUnit && !targetUnit.isAlive) {
                targetUnit = null;
                u.targetUnit = null;
            }
            if (u.retargetTimer <= 0 || (!targetUnit && !targetBase)) {
                u.retargetTimer = 0.2;
                const found = TargetSystem.findEnemyTarget(u, this.units, enemyBase);
                targetUnit = found.unit;
                targetBase = found.base;
                targetDist = found.distance;
                u.targetUnit = targetUnit;
                u.targetingBase = targetBase !== null;
            } else if (targetUnit) {
                const dx = targetUnit.pos.x - u.pos.x;
                const dz = targetUnit.pos.z - u.pos.z;
                targetDist = Math.sqrt(dx * dx + dz * dz);
            } else if (targetBase) {
                targetDist = Math.max(0, Math.abs(targetBase.x - u.pos.x) - targetBase.radius);
            }

            if (targetDist <= u.config.range) {
                u.state = 'attack';
                if (u.attackCooldown <= 0) {
                    u.attackCooldown = u.attackInterval;
                    const animState = u.unitId === 'archer'
                        ? 'shoot'
                        : u.unitId === 'pyro'
                            ? 'throw'
                            : 'attack';
                    u.animCtrl.play(animState, true);
                    const snapUnit = targetUnit;
                    const snapBase = targetBase;
                    u.pendingHitTimer = u.config.hitDelay;
                    u.pendingHitCallback = () => {
                        CombatSystem.executeAttackImpact(u, snapUnit, snapBase, this.units, buildings, vfxPool);
                    };
                }
            } else {
                u.state = 'move';
                if (u.stunTimer > 0) {
                    // 被藤蔓缠住:原地挣扎,不推进
                    u.animCtrl.play('idle', true);
                    continue;
                }
                u.animCtrl.play('run');
                const dirX = targetUnit
                    ? targetUnit.pos.x - u.pos.x
                    : enemyBase.x - u.pos.x;
                const dirZ = targetUnit ? targetUnit.pos.z - u.pos.z : 0;
                const len = Math.sqrt(dirX * dirX + dirZ * dirZ) || 1;
                const step = u.moveSpeed * dt;
                let nx = u.pos.x + (dirX / len) * step;
                // Backline formation discipline: archers/shamans/pyros avoid overtaking live frontline
                const rank = getFormationRank(u.unitId);
                if (rank === 2) {
                    const backlineGap = 1.8;
                    if (u.faction === 'left' && hasLeftFront && nx > leftFrontX - backlineGap) {
                        nx = Math.max(u.pos.x, leftFrontX - backlineGap);
                    } else if (u.faction === 'right' && hasRightFront && nx < rightFrontX + backlineGap) {
                        nx = Math.min(u.pos.x, rightFrontX + backlineGap);
                    }
                }
                const nz = Math.max(
                    -BATTLE_RULES.laneHalfDepth,
                    Math.min(BATTLE_RULES.laneHalfDepth, u.pos.z + (dirZ / len) * step * 0.65),
                );
                u.node.setPosition(nx, 0, nz);
            }
        }

        // 2. Spatial-bucketed soft separation (O(N) average instead of O(N^2))
        this.spatialBuckets.forEach((arr) => {
            arr.length = 0;
            this.bucketPool.push(arr);
        });
        this.spatialBuckets.clear();

        for (let i = 0; i < this.units.length; i++) {
            const u = this.units[i];
            if (!u.isAlive) continue;
            const cell = Math.floor(u.pos.x / SPATIAL_CELL_SIZE);
            let bucket = this.spatialBuckets.get(cell);
            if (!bucket) {
                bucket = this.bucketPool.length > 0 ? this.bucketPool.pop()! : [];
                this.spatialBuckets.set(cell, bucket);
            }
            bucket.push(u);
        }

        const laneLimit = BATTLE_RULES.laneHalfDepth;
        this.spatialBuckets.forEach((bucket, cell) => {
            // Pairwise within same cell
            for (let i = 0; i < bucket.length; i++) {
                const a = bucket[i];
                for (let j = i + 1; j < bucket.length; j++) {
                    this.separatePair(a, bucket[j], laneLimit);
                }
            }
            // Pairwise with right neighbor cell (cell + 1)
            const nextBucket = this.spatialBuckets.get(cell + 1);
            if (nextBucket) {
                for (let i = 0; i < bucket.length; i++) {
                    const a = bucket[i];
                    for (let j = 0; j < nextBucket.length; j++) {
                        this.separatePair(a, nextBucket[j], laneLimit);
                    }
                }
            }
        });

        // 3. Sync decoupled HP bar and ground indicator positions
        for (let i = 0; i < this.units.length; i++) {
            const u = this.units[i];
            if (u.isAlive) {
                u.syncOverlayPositions();
            }
        }
    }

    private separatePair(a: UnitEntity, b: UnitEntity, laneLimit: number) {
        const sameFaction = a.faction === b.faction;
        const spacingFactor = sameFaction ? 1.05 : 0.92;
        const minDist = (a.config.collisionRadius + b.config.collisionRadius) * spacingFactor;
        const dx = b.pos.x - a.pos.x;
        if (Math.abs(dx) >= minDist) return;
        const dz = b.pos.z - a.pos.z;
        if (Math.abs(dz) >= minDist) return;
        const distSq = dx * dx + dz * dz;
        if (distSq < minDist * minDist) {
            const dist = distSq > 0.0001 ? Math.sqrt(distSq) : 0.01;
            const push = (minDist - dist) * 0.35;
            const nx = distSq > 0.0001 ? dx / dist : (a.uid < b.uid ? 1 : -1);
            const nz = distSq > 0.0001 ? dz / dist : 0;
            const px = nx * push;
            const pz = nz * push;
            const az = Math.max(-laneLimit, Math.min(laneLimit, a.pos.z - pz));
            const bz = Math.max(-laneLimit, Math.min(laneLimit, b.pos.z + pz));
            a.node.setPosition(a.pos.x - px, 0, az);
            b.node.setPosition(b.pos.x + px, 0, bz);
        }
    }

    clearAll() {
        for (const u of this.units) {
            this.recycleUnit(u);
        }
        this.units.length = 0;
        this.hpBars.clearAll();
        this.indicators.clearAll();
    }
}
