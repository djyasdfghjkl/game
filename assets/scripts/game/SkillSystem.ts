import { Color, Vec3 } from 'cc';
import { EffectsAndProjectilePool } from './ObjectPool';
import { TargetSystem } from './TargetSystem';
import { UnitEntity } from './UnitEntity';

export class SkillSystem {
    /**
     * Compute skill-based damage multiplier (Assassin first-strike 1.5x, Shield frontal ranged -40%).
     */
    static getSkillDamageMultiplier(attacker: UnitEntity, defender: UnitEntity | null): number {
        let mult = 1.0;

        // Assassin: first attack deals 1.5x damage
        if (attacker.unitId === 'assassin' && !attacker.hasDoneFirstHit) {
            mult *= attacker.config.firstHitMultiplier || 1.5;
            attacker.hasDoneFirstHit = true;
        }

        // Shield guard: frontal ranged attacks deal 40% less damage
        if (defender && defender.unitId === 'shield' && attacker.config.attackType !== 'melee') {
            const attackerInFront =
                (defender.faction === 'left' && attacker.pos.x >= defender.pos.x) ||
                (defender.faction === 'right' && attacker.pos.x <= defender.pos.x);
            if (attackerInFront) {
                mult *= 1 - (defender.config.rangedFrontReduction || 0.4);
            }
        }

        return mult;
    }

    /**
     * Trigger AoE splash for Pyromaniac (radius 2.2) or Tyrant heavy shockwave (radius 1.6).
     */
    static collectAoeTargets(
        attacker: UnitEntity,
        center: Vec3,
        radius: number,
        allUnits: UnitEntity[],
    ): UnitEntity[] {
        const hits: UnitEntity[] = [];
        for (const u of allUnits) {
            if (!u.isAlive || u.faction === attacker.faction) continue;
            if (TargetSystem.distanceXZ(center, u.pos) <= radius + u.config.collisionRadius) {
                hits.push(u);
            }
        }
        return hits;
    }

    /**
     * Shaman heal skill: heals nearest lowest-HP ally by 55 HP every 2 seconds (clamped to maxHp).
     */
    static tryShamanHeal(
        shaman: UnitEntity,
        allUnits: UnitEntity[],
        vfxPool: EffectsAndProjectilePool,
    ): boolean {
        if (shaman.unitId !== 'shaman' || shaman.healCooldown > 0) return false;
        const ally = TargetSystem.findLowestHpAlly(shaman, allUnits);
        if (!ally) return false;

        shaman.healCooldown = shaman.config.healInterval || 2.0;
        shaman.animCtrl.play('heal', true);
        const healed = ally.applyHeal(shaman.healAmount || 55);
        if (healed > 0) {
            vfxPool.spawnVfx('vfx_heal', new Vec3(ally.pos.x, 0.15, ally.pos.z), 0.65, 0.5, 2.2, 0.4);
            vfxPool.spawnDamageText(
                new Vec3(ally.pos.x, 1.85, ally.pos.z),
                `+${healed}`,
                new Color(95, 255, 140, 255),
                false,
            );
        }
        return true;
    }
}
