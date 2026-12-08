export type UnitId =
    | 'melee'
    | 'archer'
    | 'shield'
    | 'pyro'
    | 'tyrant'
    | 'spear'
    | 'assassin'
    | 'shaman'
    | 'siege';

export type Faction = 'left' | 'right';

export type UnitRoleTag =
    | 'infantry'
    | 'ranged'
    | 'heavy'
    | 'support'
    | 'assassin'
    | 'boss'
    | 'siege'
    | 'building';

export type AttackType = 'melee' | 'ranged' | 'aoe_ranged' | 'heal';
export type DamageType = 'physical' | 'explosive' | 'magic' | 'siege';
export type TargetPriority = 'nearest' | 'ranged_support' | 'lowest_hp_ally' | 'building_first' | 'heavy_first';

export interface UnitAnimationMap {
    idle: string;
    walk: string;
    run: string;
    attack: string;
    hit: string;
    death: string;
    aim?: string;
    shoot?: string;
    defend?: string;
    prepare?: string;
    throw?: string;
    special?: string;
    heal?: string;
}

export interface UnitDefinition {
    id: UnitId;
    name: string;
    shortLabel: string;
    enabled: boolean;
    modelPath: string;
    modelScale: number;
    collisionRadius: number;
    hp: number;
    attack: number;
    attackInterval: number;
    hitDelay: number;
    range: number;
    moveSpeed: number;
    population: number;
    armor: number;
    maxPerWave: number;
    maxPerMatch: number; // 0 = unlimited
    attackType: AttackType;
    damageType: DamageType;
    targetPriority: TargetPriority;
    tags: UnitRoleTag[];
    projectileType?: 'arrow' | 'bomb' | 'toxic_bolt';
    aoeRadius?: number;
    healAmount?: number;
    healInterval?: number;
    healRadius?: number;
    firstHitMultiplier?: number;
    rangedFrontReduction?: number;
    cardColor: string;
    animations: UnitAnimationMap;
}

export interface UpgradeConfig {
    minLevel: number;
    maxLevel: number;
    hpGrowthPerLevel: number;     // +5% per level
    attackGrowthPerLevel: number; // +4% per level
}

export interface BattleRulesConfig {
    maxPopulation: number;
    waveBudget: number;
    waveIntervalSec: number;
    baseMaxHp: number;
    matchDurationSec: number;
    overtimeDurationSec: number;
    battlefieldHalfWidth: number;
    laneHalfDepth: number;
}

export const UPGRADE_CONFIG: UpgradeConfig = {
    minLevel: 1,
    maxLevel: 10,
    hpGrowthPerLevel: 0.05,
    attackGrowthPerLevel: 0.04,
};

export const BATTLE_RULES: BattleRulesConfig = {
    maxPopulation: 150,
    waveBudget: 48,
    waveIntervalSec: 12,
    baseMaxHp: 10000,
    matchDurationSec: 240,
    overtimeDurationSec: 30,
    battlefieldHalfWidth: 30,
    laneHalfDepth: 6.2,
};

export const UNIT_CONFIGS: Record<UnitId, UnitDefinition> = {
    melee: {
        id: 'melee',
        name: '近战哥布林',
        shortLabel: '近战',
        enabled: true,
        modelPath: 'models/goblin_melee/goblin_melee',
        modelScale: 0.66,
        collisionRadius: 0.55,
        hp: 320,
        attack: 45,
        attackInterval: 1.1,
        hitDelay: 0.35,
        range: 1.2,
        moveSpeed: 2.8,
        population: 4,
        armor: 2,
        maxPerWave: 6,
        maxPerMatch: 0,
        attackType: 'melee',
        damageType: 'physical',
        targetPriority: 'nearest',
        tags: ['infantry'],
        cardColor: '#4e8a42',
        animations: {
            idle: 'Idle', walk: 'Walk', run: 'Run',
            attack: 'Attack', hit: 'Hit', death: 'Death',
        },
    },
    archer: {
        id: 'archer',
        name: '弓箭手',
        shortLabel: '弓手',
        enabled: true,
        modelPath: 'models/goblin_archer/goblin_archer',
        modelScale: 0.65,
        collisionRadius: 0.5,
        hp: 190,
        attack: 32,
        attackInterval: 1.4,
        hitDelay: 0.45,
        range: 7.0,
        moveSpeed: 2.6,
        population: 4,
        armor: 0,
        maxPerWave: 6,
        maxPerMatch: 0,
        attackType: 'ranged',
        damageType: 'physical',
        targetPriority: 'nearest',
        tags: ['ranged', 'infantry'],
        projectileType: 'arrow',
        cardColor: '#3f7c8c',
        animations: {
            idle: 'Idle', walk: 'Walk', run: 'Run',
            attack: 'Shoot', aim: 'Aim', shoot: 'Shoot',
            hit: 'Hit', death: 'Death',
        },
    },
    shield: {
        id: 'shield',
        name: '废料盾卫',
        shortLabel: '盾卫',
        enabled: true,
        modelPath: 'models/goblin_scrap_guard/goblin_scrap_guard',
        modelScale: 0.72,
        collisionRadius: 0.68,
        hp: 850,
        attack: 22,
        attackInterval: 1.5,
        hitDelay: 0.45,
        range: 1.2,
        moveSpeed: 1.7,
        population: 10,
        armor: 6,
        maxPerWave: 2,
        maxPerMatch: 0,
        attackType: 'melee',
        damageType: 'physical',
        targetPriority: 'nearest',
        tags: ['heavy', 'infantry'],
        rangedFrontReduction: 0.4,
        cardColor: '#6d6b5e',
        animations: {
            idle: 'Idle', walk: 'Walk', run: 'Run',
            attack: 'Attack', defend: 'Defend', hit: 'Hit', death: 'Death',
        },
    },
    pyro: {
        id: 'pyro',
        name: '废料纵火狂',
        shortLabel: '纵火',
        enabled: true,
        modelPath: 'models/goblin_pyromaniac/goblin_pyromaniac',
        modelScale: 0.68,
        collisionRadius: 0.55,
        hp: 260,
        attack: 85,
        attackInterval: 3.0,
        hitDelay: 0.65,
        range: 5.5,
        moveSpeed: 2.0,
        population: 8,
        armor: 1,
        maxPerWave: 2,
        maxPerMatch: 0,
        attackType: 'aoe_ranged',
        damageType: 'explosive',
        targetPriority: 'nearest',
        tags: ['ranged'],
        projectileType: 'bomb',
        aoeRadius: 2.2,
        cardColor: '#b5522a',
        animations: {
            idle: 'Idle', walk: 'Walk', run: 'Run',
            attack: 'Throw', prepare: 'Prepare', throw: 'Throw',
            hit: 'Hit', death: 'Death',
        },
    },
    tyrant: {
        id: 'tyrant',
        name: '废料暴君',
        shortLabel: '暴君',
        enabled: true,
        modelPath: 'models/goblin_scrap_tyrant/goblin_scrap_tyrant',
        modelScale: 0.56,
        collisionRadius: 1.15,
        hp: 4200,
        attack: 150,
        attackInterval: 2.2,
        hitDelay: 0.7,
        range: 1.8,
        moveSpeed: 1.2,
        population: 30,
        armor: 10,
        maxPerWave: 1,
        maxPerMatch: 1,
        attackType: 'melee',
        damageType: 'physical',
        targetPriority: 'nearest',
        tags: ['heavy', 'boss'],
        aoeRadius: 1.6,
        cardColor: '#8e2d2d',
        animations: {
            idle: 'Idle', walk: 'Walk', run: 'Run',
            attack: 'Attack', special: 'SpecialAttack',
            hit: 'Hit', death: 'Death',
        },
    },
    spear: {
        id: 'spear',
        name: '哥布林长矛手',
        shortLabel: '长矛',
        enabled: true,
        modelPath: 'models/goblin_spearman/goblin_spearman',
        modelScale: 0.7,
        collisionRadius: 0.52,
        hp: 380,
        attack: 75,
        attackInterval: 1.6,
        hitDelay: 0.4,
        range: 2.2,
        moveSpeed: 2.7,
        population: 5,
        armor: 2,
        maxPerWave: 4,
        maxPerMatch: 0,
        attackType: 'melee',
        damageType: 'physical',
        targetPriority: 'heavy_first',
        tags: ['infantry'],
        cardColor: '#8c6e32',
        animations: {
            idle: 'Idle', walk: 'Walk', run: 'Run',
            attack: 'Attack', special: 'HeavyAttack',
            hit: 'Hit', death: 'Death',
        },
    },
    assassin: {
        id: 'assassin',
        name: '哥布林刺客',
        shortLabel: '刺客',
        enabled: true,
        modelPath: 'models/goblin_spearman/goblin_spearman',
        modelScale: 0.62,
        collisionRadius: 0.46,
        hp: 220,
        attack: 95,
        attackInterval: 1.2,
        hitDelay: 0.3,
        range: 1.2,
        moveSpeed: 3.6,
        population: 6,
        armor: 1,
        maxPerWave: 3,
        maxPerMatch: 0,
        attackType: 'melee',
        damageType: 'physical',
        targetPriority: 'ranged_support',
        tags: ['assassin', 'infantry'],
        firstHitMultiplier: 1.5,
        cardColor: '#56397a',
        animations: {
            idle: 'Idle', walk: 'Walk', run: 'Run',
            attack: 'Attack', hit: 'Hit', death: 'Death',
        },
    },
    shaman: {
        id: 'shaman',
        name: '哥布林萨满',
        shortLabel: '萨满',
        enabled: true,
        modelPath: 'models/goblin_shaman/goblin_shaman',
        modelScale: 0.69,
        collisionRadius: 0.52,
        hp: 280,
        attack: 18,
        attackInterval: 1.5,
        hitDelay: 0.45,
        range: 5.0,
        moveSpeed: 2.0,
        population: 8,
        armor: 1,
        maxPerWave: 2,
        maxPerMatch: 4,
        attackType: 'ranged',
        damageType: 'magic',
        targetPriority: 'lowest_hp_ally',
        tags: ['support', 'ranged'],
        projectileType: 'toxic_bolt',
        healAmount: 55,
        healInterval: 2.0,
        healRadius: 5.2,
        cardColor: '#2e8a6b',
        animations: {
            idle: 'Idle', walk: 'Walk', run: 'Run',
            attack: 'Attack', heal: 'Heal', special: 'Buff',
            hit: 'Hit', death: 'Death',
        },
    },
    siege: {
        id: 'siege',
        name: '废料攻城兵',
        shortLabel: '攻城',
        enabled: false, // 用户指定：目前暂不需要废料攻城兵，保留完整配置方便后续一键启用
        modelPath: 'models/goblin_scrap_guard/goblin_scrap_guard',
        modelScale: 0.8,
        collisionRadius: 0.78,
        hp: 650,
        attack: 120,
        attackInterval: 2.8,
        hitDelay: 0.65,
        range: 1.5,
        moveSpeed: 1.5,
        population: 10,
        armor: 4,
        maxPerWave: 2,
        maxPerMatch: 0,
        attackType: 'melee',
        damageType: 'siege',
        targetPriority: 'building_first',
        tags: ['siege', 'heavy'],
        cardColor: '#7a4d2c',
        animations: {
            idle: 'Idle', walk: 'Walk', run: 'Run',
            attack: 'Attack', hit: 'Hit', death: 'Death',
        },
    },
};

export const UNIT_ORDER: UnitId[] = [
    'melee', 'archer', 'shield', 'pyro', 'tyrant', 'spear', 'assassin', 'shaman', 'siege',
];

export function getEnabledUnitIds(): UnitId[] {
    return UNIT_ORDER.filter((id) => UNIT_CONFIGS[id].enabled);
}

export function getScaledStats(id: UnitId, level: number): { maxHp: number; attack: number } {
    const cfg = UNIT_CONFIGS[id];
    const clampedLevel = Math.max(UPGRADE_CONFIG.minLevel, Math.min(UPGRADE_CONFIG.maxLevel, Math.floor(level)));
    const steps = clampedLevel - 1;
    const maxHp = Math.round(cfg.hp * (1 + steps * UPGRADE_CONFIG.hpGrowthPerLevel));
    const attack = Math.round(cfg.attack * (1 + steps * UPGRADE_CONFIG.attackGrowthPerLevel));
    return { maxHp, attack };
}

/** 兵种解锁关卡表:left=我方,right=敌方(敌方更早解锁) */
export const UNLOCK_SCHEDULE: Record<UnitId, { left: number; right: number }> = {
    melee: { left: 1, right: 1 },
    archer: { left: 2, right: 1 },
    spear: { left: 3, right: 2 },
    shield: { left: 4, right: 3 },
    shaman: { left: 5, right: 4 },
    pyro: { left: 6, right: 5 },
    assassin: { left: 7, right: 5 },
    tyrant: { left: 9, right: 7 },
    siege: { left: 99, right: 99 },
};

export function isUnitUnlocked(faction: Faction, id: UnitId, stage: number): boolean {
    return UNIT_CONFIGS[id].enabled && stage >= UNLOCK_SCHEDULE[id][faction];
}

export function getUnlockedUnitIds(faction: Faction, stage: number): UnitId[] {
    return UNIT_ORDER.filter((id) => isUnitUnlocked(faction, id, stage));
}
