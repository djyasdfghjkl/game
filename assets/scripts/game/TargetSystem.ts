import { Vec3 } from 'cc';
import { BaseBuilding } from './BuildingSystem';
import { UnitEntity } from './UnitEntity';

export interface TargetResult {
    unit: UnitEntity | null;
    base: BaseBuilding | null;
    distance: number;
}

export class TargetSystem {
    static distanceXZ(a: Vec3, b: Vec3): number {
        const dx = a.x - b.x;
        const dz = a.z - b.z;
        return Math.sqrt(dx * dx + dz * dz);
    }

    static findLowestHpAlly(shaman: UnitEntity, allUnits: UnitEntity[]): UnitEntity | null {
        const radius = shaman.config.healRadius || 5.2;
        let best: UnitEntity | null = null;
        let lowestRatio = 0.999;
        for (const u of allUnits) {
            if (!u.isAlive || u.faction !== shaman.faction) continue;
            if (u.hp >= u.maxHp) continue;
            const dist = this.distanceXZ(shaman.pos, u.pos);
            if (dist > radius) continue;
            const ratio = u.hp / u.maxHp;
            if (ratio < lowestRatio) {
                lowestRatio = ratio;
                best = u;
            }
        }
        return best;
    }

    static findEnemyTarget(
        unit: UnitEntity,
        allUnits: UnitEntity[],
        enemyBase: BaseBuilding,
    ): TargetResult {
        const baseDist = Math.abs(unit.pos.x - enemyBase.x) - enemyBase.radius;

        // Siege units always prioritize enemy base
        if (unit.config.targetPriority === 'building_first') {
            return { unit: null, base: enemyBase, distance: Math.max(0, baseDist) };
        }

        let bestPreferred: UnitEntity | null = null;
        let bestPreferredDist = 999;
        let nearest: UnitEntity | null = null;
        let nearestDist = 999;

        const visionRange = Math.max(unit.config.range + 4.5, 9.0);

        for (const other of allUnits) {
            if (!other.isAlive || other.faction === unit.faction) continue;
            const d = this.distanceXZ(unit.pos, other.pos) - other.config.collisionRadius;
            if (d > visionRange) continue;

            if (d < nearestDist) {
                nearestDist = d;
                nearest = other;
            }

            if (unit.config.targetPriority === 'ranged_support') {
                const isRangedOrSupport =
                    other.config.tags.indexOf('ranged') >= 0 ||
                    other.config.tags.indexOf('support') >= 0;
                if (isRangedOrSupport && d < bestPreferredDist) {
                    bestPreferredDist = d;
                    bestPreferred = other;
                }
            } else if (unit.config.targetPriority === 'heavy_first') {
                const isHeavy =
                    other.config.tags.indexOf('heavy') >= 0 ||
                    other.config.tags.indexOf('boss') >= 0;
                if (isHeavy && d < bestPreferredDist) {
                    bestPreferredDist = d;
                    bestPreferred = other;
                }
            }
        }

        if (bestPreferred && bestPreferredDist <= unit.config.range + 4.0) {
            return { unit: bestPreferred, base: null, distance: Math.max(0, bestPreferredDist) };
        }
        if (nearest && nearestDist <= baseDist + 1.5) {
            return { unit: nearest, base: null, distance: Math.max(0, nearestDist) };
        }
        return { unit: null, base: enemyBase, distance: Math.max(0, baseDist) };
    }
}
