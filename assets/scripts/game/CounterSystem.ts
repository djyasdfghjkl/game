import { UNIT_CONFIGS, UnitId, UnitRoleTag } from './UnitConfig';

export interface CounterRule {
    attacker: UnitId;
    targetUnitIds?: UnitId[];
    targetTags?: UnitRoleTag[];
    multiplier: number;
    description: string;
}

export const COUNTER_RULES: CounterRule[] = [
    { attacker: 'archer', targetUnitIds: ['pyro', 'shaman'], multiplier: 1.35, description: '弓箭手克制纵火狂/萨满' },
    { attacker: 'assassin', targetUnitIds: ['archer', 'shaman'], multiplier: 1.4, description: '刺客克制弓箭手/萨满' },
    { attacker: 'assassin', targetUnitIds: ['shield'], multiplier: 0.75, description: '盾卫抵抗刺客' },
    { attacker: 'melee', targetUnitIds: ['shield'], multiplier: 0.75, description: '盾卫抵抗近战哥布林' },
    { attacker: 'pyro', targetUnitIds: ['shield'], multiplier: 1.35, description: '纵火狂克制盾卫' },
    { attacker: 'pyro', targetTags: ['infantry'], multiplier: 1.35, description: '纵火狂克制密集步兵' },
    { attacker: 'spear', targetTags: ['heavy', 'boss'], multiplier: 1.5, description: '长矛手克制暴君与重型单位' },
    { attacker: 'tyrant', targetTags: ['infantry'], multiplier: 1.2, description: '暴君压制普通步兵' },
    { attacker: 'siege', targetTags: ['building'], multiplier: 2.0, description: '攻城兵对建筑双倍伤害' },
    { attacker: 'melee', targetUnitIds: ['archer', 'pyro'], multiplier: 1.2, description: '近战哥布林克制弓箭手/纵火狂' },
];

export class CounterSystem {
    static getDamageMultiplier(attackerId: UnitId, targetId: UnitId | 'building'): number {
        let multiplier = 1.0;
        const targetTags: UnitRoleTag[] = targetId === 'building'
            ? ['building']
            : UNIT_CONFIGS[targetId].tags;

        for (const rule of COUNTER_RULES) {
            if (rule.attacker !== attackerId) continue;
            const matchId = targetId !== 'building' && rule.targetUnitIds && rule.targetUnitIds.indexOf(targetId) >= 0;
            const matchTag = rule.targetTags && rule.targetTags.some((t) => targetTags.indexOf(t) >= 0);
            if (matchId || matchTag) {
                multiplier = rule.multiplier;
                break;
            }
        }
        return multiplier;
    }
}
