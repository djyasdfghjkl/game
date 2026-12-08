import { Color, Vec3 } from 'cc';
import { BaseBuilding, BuildingSystem } from './BuildingSystem';
import { CounterSystem } from './CounterSystem';
import { EffectsAndProjectilePool } from './ObjectPool';
import { SkillSystem } from './SkillSystem';
import { UnitEntity } from './UnitEntity';

const DMG_NORMAL_COLOR = new Color(255, 245, 225, 255);
const DMG_CRIT_COLOR = new Color(255, 208, 52, 255);
const DMG_KILL_COLOR = new Color(255, 92, 78, 255);

export class CombatSystem {
    static calculateDamageDetail(attacker: UnitEntity, defender: UnitEntity | null, isBuilding: boolean): { dmg: number; isHeavy: boolean } {
        const targetKey = isBuilding ? 'building' : defender!.unitId;
        const counterMult = CounterSystem.getDamageMultiplier(attacker.unitId, targetKey);
        const skillMult = SkillSystem.getSkillDamageMultiplier(attacker, isBuilding ? null : defender);
        const armor = isBuilding ? 0 : defender!.armor;
        const raw = attacker.attack * counterMult * skillMult;
        return {
            dmg: Math.max(1, Math.round(raw - armor)),
            isHeavy: counterMult >= 1.3 || skillMult >= 1.4 || attacker.unitId === 'tyrant',
        };
    }

    static calculateDamage(attacker: UnitEntity, defender: UnitEntity | null, isBuilding: boolean): number {
        return this.calculateDamageDetail(attacker, defender, isBuilding).dmg;
    }

    private static applyUnitDamageWithFeedback(
        attacker: UnitEntity,
        victim: UnitEntity,
        vfxPool: EffectsAndProjectilePool,
    ) {
        const { dmg, isHeavy } = this.calculateDamageDetail(attacker, victim, false);
        const dealt = victim.applyDamage(dmg);
        if (dealt <= 0) return;
        const popPos = new Vec3(victim.pos.x, victim.unitId === 'tyrant' ? 3.2 : 1.75, victim.pos.z);
        if (!victim.isAlive) {
            vfxPool.spawnVfx('vfx_kill', new Vec3(victim.pos.x, 0.25, victim.pos.z), 0.42, 0.45, 2.0, 0.35);
            vfxPool.spawnDamageText(popPos, `-${dealt} 击杀`, DMG_KILL_COLOR, true);
        } else if (isHeavy) {
            vfxPool.spawnVfx('vfx_crit', new Vec3(victim.pos.x, 0.9, victim.pos.z), 0.3, 0.4, 1.5);
            vfxPool.spawnDamageText(popPos, `-${dealt}!`, DMG_CRIT_COLOR, true);
        } else {
            vfxPool.spawnDamageText(popPos, `-${dealt}`, DMG_NORMAL_COLOR, false);
        }
    }

    static executeAttackImpact(
        attacker: UnitEntity,
        targetUnit: UnitEntity | null,
        targetBase: BaseBuilding | null,
        allUnits: UnitEntity[],
        buildings: BuildingSystem,
        vfxPool: EffectsAndProjectilePool,
    ) {
        if (!attacker.isAlive) return;

        // Ranged / Projectile attacks
        if (attacker.config.projectileType) {
            const startPos = attacker.getProjectileOrigin();
            const impactPos = targetUnit && targetUnit.isAlive
                ? new Vec3(targetUnit.pos.x, 0.9, targetUnit.pos.z)
                : targetBase
                    ? buildings.getBaseWorldPos(targetBase.faction)
                    : startPos.clone();

            const projKind = attacker.config.projectileType;
            const speed = projKind === 'arrow' ? 16 : projKind === 'bomb' ? 10 : 12;
            const arc = projKind === 'bomb' ? 2.4 : projKind === 'arrow' ? 0.7 : 0.4;

            vfxPool.spawnProjectile(projKind, startPos, impactPos, speed, arc, () => {
                if (projKind === 'bomb' && attacker.config.aoeRadius) {
                    vfxPool.spawnVfx('vfx_explosion', impactPos, 0.45, 0.5, 2.6, 0.2);
                    const aoeHits = SkillSystem.collectAoeTargets(attacker, impactPos, attacker.config.aoeRadius, allUnits);
                    for (const victim of aoeHits) {
                        this.applyUnitDamageWithFeedback(attacker, victim, vfxPool);
                    }
                    if (targetBase && Math.abs(impactPos.x - targetBase.x) <= attacker.config.aoeRadius + targetBase.radius) {
                        const dmg = this.calculateDamage(attacker, null, true);
                        buildings.applyDamage(targetBase.faction, dmg);
                        vfxPool.spawnDamageText(buildings.getBaseWorldPos(targetBase.faction), `-${dmg}`, DMG_CRIT_COLOR, true);
                    }
                } else {
                    if (projKind === 'toxic_bolt') {
                        vfxPool.spawnVfx('vfx_poison', impactPos, 0.45, 0.6, 1.8, 0.25);
                    } else {
                        vfxPool.spawnVfx('vfx_hit', impactPos, 0.2, 0.8, 1.3);
                    }
                    if (targetUnit && targetUnit.isAlive) {
                        this.applyUnitDamageWithFeedback(attacker, targetUnit, vfxPool);
                    } else if (targetBase && targetBase.hp > 0) {
                        const dmg = this.calculateDamage(attacker, null, true);
                        buildings.applyDamage(targetBase.faction, dmg);
                        vfxPool.spawnDamageText(buildings.getBaseWorldPos(targetBase.faction), `-${dmg}`, DMG_NORMAL_COLOR, false);
                    }
                }
            });
            return;
        }

        // Melee attacks (including Tyrant shockwave AoE)
        if (targetUnit && targetUnit.isAlive) {
            const hitPos = new Vec3(targetUnit.pos.x, 0.9, targetUnit.pos.z);
            if (attacker.unitId === 'tyrant' && attacker.config.aoeRadius) {
                vfxPool.spawnVfx('vfx_shockwave', new Vec3(hitPos.x, 0.15, hitPos.z), 0.4, 0.6, 2.4);
                const victims = SkillSystem.collectAoeTargets(attacker, targetUnit.pos, attacker.config.aoeRadius, allUnits);
                for (const v of victims) {
                    this.applyUnitDamageWithFeedback(attacker, v, vfxPool);
                }
            } else {
                this.applyUnitDamageWithFeedback(attacker, targetUnit, vfxPool);
                vfxPool.spawnVfx('vfx_hit', hitPos, 0.18, 0.7, 1.2);
            }
        } else if (targetBase && targetBase.hp > 0) {
            const dmg = this.calculateDamage(attacker, null, true);
            buildings.applyDamage(targetBase.faction, dmg);
            vfxPool.spawnVfx('vfx_hit', buildings.getBaseWorldPos(targetBase.faction), 0.22, 1.0, 1.6);
            vfxPool.spawnDamageText(buildings.getBaseWorldPos(targetBase.faction), `-${dmg}`, DMG_NORMAL_COLOR, false);
        }
    }
}
