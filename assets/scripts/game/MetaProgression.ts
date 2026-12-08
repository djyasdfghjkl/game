import { sys } from 'cc';

export type SkillBranch = 'loot' | 'tribe' | 'war';

export type SkillNodeId =
    | 'shiny'
    | 'hoard'
    | 'warband'
    | 'bounty'
    | 'mushroom'
    | 'shaman'
    | 'banner'
    | 'tyrant'
    | 'teeth'
    | 'swift'
    | 'drum'
    | 'scrap';

export interface SkillRequirement {
    id: SkillNodeId;
    level: number;
}

export interface SkillNodeDefinition {
    id: SkillNodeId;
    name: string;
    icon: string;
    branch: SkillBranch;
    description: string;
    baseCost: number;
    costStep: number;
    maxLevel: number;
    requires: SkillRequirement[];
    column: number;
    row: number;
}

export interface MetaModifiers {
    hpMultiplier: number;
    attackMultiplier: number;
    armorBonus: number;
    moveSpeedMultiplier: number;
    attackIntervalMultiplier: number;
    waveBudgetBonus: number;
    populationBonus: number;
    baseHpMultiplier: number;
    healMultiplier: number;
    tyrantMultiplier: number;
    soulGainMultiplier: number;
    killSoulBonus: number;
    victorySoulBonus: number;
}

export interface SkillUpgradeResult {
    ok: boolean;
    reason?: string;
    cost?: number;
}

interface ProgressionSave {
    version: number;
    souls: number;
    totalSoulsEarned: number;
    nodeLevels: Partial<Record<SkillNodeId, number>>;
    highestStage?: number;
}

const STORAGE_KEY = 'goblin_clash_meta_progression_v1';
const SAVE_VERSION = 1;
const STARTER_SOULS = 18;

export const SKILL_NODES: SkillNodeDefinition[] = [
    {
        id: 'shiny',
        name: '亮晶晶收藏',
        icon: '金',
        branch: 'loot',
        description: '所有灵魂收益 +10%',
        baseCost: 10,
        costStep: 5,
        maxLevel: 3,
        requires: [],
        column: 0,
        row: 0,
    },
    {
        id: 'hoard',
        name: '脏兮兮钱袋',
        icon: '袋',
        branch: 'loot',
        description: '每次击杀额外获得 1 灵魂',
        baseCost: 18,
        costStep: 8,
        maxLevel: 3,
        requires: [{ id: 'shiny', level: 1 }],
        column: 0,
        row: 1,
    },
    {
        id: 'warband',
        name: '更大的窝',
        icon: '窝',
        branch: 'loot',
        description: '战场人口上限 +8',
        baseCost: 24,
        costStep: 10,
        maxLevel: 2,
        requires: [{ id: 'hoard', level: 1 }],
        column: 0,
        row: 2,
    },
    {
        id: 'bounty',
        name: '首级赏金',
        icon: '赏',
        branch: 'loot',
        description: '胜利灵魂 +8，收益再 +8%',
        baseCost: 34,
        costStep: 14,
        maxLevel: 2,
        requires: [{ id: 'warband', level: 1 }],
        column: 0,
        row: 3,
    },
    {
        id: 'mushroom',
        name: '毒蘑菇汤',
        icon: '菇',
        branch: 'tribe',
        description: '所有单位生命 +8%',
        baseCost: 12,
        costStep: 6,
        maxLevel: 3,
        requires: [],
        column: 1,
        row: 0,
    },
    {
        id: 'shaman',
        name: '萨满蘑菇圈',
        icon: '杖',
        branch: 'tribe',
        description: '萨满治疗量 +25%',
        baseCost: 20,
        costStep: 8,
        maxLevel: 3,
        requires: [{ id: 'mushroom', level: 1 }],
        column: 1,
        row: 1,
    },
    {
        id: 'banner',
        name: '破布战旗',
        icon: '旗',
        branch: 'tribe',
        description: '双方营地最大生命 +15%',
        baseCost: 28,
        costStep: 12,
        maxLevel: 2,
        requires: [{ id: 'shaman', level: 1 }],
        column: 1,
        row: 2,
    },
    {
        id: 'tyrant',
        name: '暴君加冕',
        icon: '王',
        branch: 'tribe',
        description: '废料暴君生命与攻击 +15%',
        baseCost: 42,
        costStep: 18,
        maxLevel: 2,
        requires: [{ id: 'banner', level: 1 }],
        column: 1,
        row: 3,
    },
    {
        id: 'teeth',
        name: '尖牙磨刀石',
        icon: '牙',
        branch: 'war',
        description: '所有单位攻击 +7%',
        baseCost: 12,
        costStep: 6,
        maxLevel: 3,
        requires: [],
        column: 2,
        row: 0,
    },
    {
        id: 'swift',
        name: '偷来的靴子',
        icon: '靴',
        branch: 'war',
        description: '移动 +5%，攻击间隔 -3%',
        baseCost: 22,
        costStep: 9,
        maxLevel: 3,
        requires: [{ id: 'teeth', level: 1 }],
        column: 2,
        row: 1,
    },
    {
        id: 'drum',
        name: '震耳战鼓',
        icon: '鼓',
        branch: 'war',
        description: '每波部署额度 +4',
        baseCost: 28,
        costStep: 12,
        maxLevel: 2,
        requires: [{ id: 'swift', level: 1 }],
        column: 2,
        row: 2,
    },
    {
        id: 'scrap',
        name: '废料盔甲',
        icon: '甲',
        branch: 'war',
        description: '所有单位护甲 +2，生命 +4%',
        baseCost: 36,
        costStep: 15,
        maxLevel: 2,
        requires: [{ id: 'drum', level: 1 }],
        column: 2,
        row: 3,
    },
];

export const SKILL_NODE_MAP: Record<SkillNodeId, SkillNodeDefinition> = SKILL_NODES.reduce(
    (result, node) => {
        result[node.id] = node;
        return result;
    },
    {} as Record<SkillNodeId, SkillNodeDefinition>,
);

function createEmptyNodeLevels(): Record<SkillNodeId, number> {
    return {
        shiny: 0, hoard: 0, warband: 0, bounty: 0,
        mushroom: 0, shaman: 0, banner: 0, tyrant: 0,
        teeth: 0, swift: 0, drum: 0, scrap: 0,
    };
}

export class MetaProgression {
    private souls = 0;
    private totalSoulsEarned = 0;
    private nodeLevels = createEmptyNodeLevels();

    constructor() {
        this.load();
    }

    getSouls(): number {
        return this.souls;
    }

    getTotalSoulsEarned(): number {
        return this.totalSoulsEarned;
    }

    getNodeLevel(id: SkillNodeId): number {
        return this.nodeLevels[id];
    }

    getNodeCost(id: SkillNodeId): number {
        const node = SKILL_NODE_MAP[id];
        return node.baseCost + node.costStep * this.nodeLevels[id];
    }

    addSouls(baseAmount: number): number {
        if (baseAmount <= 0) return 0;
        const gained = Math.max(0, Math.round(baseAmount * this.getModifiers().soulGainMultiplier));
        this.souls += gained;
        this.totalSoulsEarned += gained;
        this.save();
        return gained;
    }

    upgrade(id: SkillNodeId): SkillUpgradeResult {
        const node = SKILL_NODE_MAP[id];
        const currentLevel = this.nodeLevels[id];
        if (currentLevel >= node.maxLevel) {
            return { ok: false, reason: `${node.name} 已达到最高等级` };
        }

        for (const requirement of node.requires) {
            if (this.nodeLevels[requirement.id] < requirement.level) {
                return {
                    ok: false,
                    reason: `需要先点亮「${SKILL_NODE_MAP[requirement.id].name}」`,
                };
            }
        }

        const cost = this.getNodeCost(id);
        if (this.souls < cost) {
            return { ok: false, reason: `灵魂不足，还需要 ${cost - this.souls}` };
        }

        this.souls -= cost;
        this.nodeLevels[id] += 1;
        this.save();
        return { ok: true, cost };
    }

    getModifiers(): MetaModifiers {
        const n = this.nodeLevels;
        return {
            hpMultiplier: 1 + n.mushroom * 0.08 + n.scrap * 0.04,
            attackMultiplier: 1 + n.teeth * 0.07,
            armorBonus: n.scrap * 2,
            moveSpeedMultiplier: 1 + n.swift * 0.05,
            attackIntervalMultiplier: Math.max(0.72, 1 - n.swift * 0.03),
            waveBudgetBonus: n.drum * 4,
            populationBonus: n.warband * 8,
            baseHpMultiplier: 1 + n.banner * 0.15,
            healMultiplier: 1 + n.shaman * 0.25,
            tyrantMultiplier: 1 + n.tyrant * 0.15,
            soulGainMultiplier: 1 + n.shiny * 0.1 + n.bounty * 0.08,
            killSoulBonus: n.hoard,
            victorySoulBonus: n.bounty * 8,
        };
    }

    private highestStage = 1;

    getHighestStage(): number {
        return this.highestStage;
    }

    recordStage(stage: number) {
        const next = Math.max(1, Math.floor(stage));
        if (next > this.highestStage) {
            this.highestStage = next;
            this.save();
        }
    }

    private load() {
        try {
            const raw = sys.localStorage.getItem(STORAGE_KEY);
            if (!raw) {
                this.souls = STARTER_SOULS;
                this.totalSoulsEarned = STARTER_SOULS;
                this.save();
                return;
            }

            const saved = JSON.parse(raw) as ProgressionSave;
            if (!saved || saved.version !== SAVE_VERSION) {
                this.souls = STARTER_SOULS;
                this.totalSoulsEarned = STARTER_SOULS;
                this.save();
                return;
            }

            this.souls = Math.max(0, Math.floor(saved.souls || 0));
            this.totalSoulsEarned = Math.max(0, Math.floor(saved.totalSoulsEarned || 0));
            this.highestStage = Math.max(1, Math.floor(saved.highestStage || 1));
            const savedLevels = saved.nodeLevels || {};
            for (const node of SKILL_NODES) {
                const level = Math.max(0, Math.floor(savedLevels[node.id] || 0));
                this.nodeLevels[node.id] = Math.min(node.maxLevel, level);
            }
        } catch (err) {
            console.warn('[MetaProgression] Failed to load save:', err);
            this.souls = STARTER_SOULS;
            this.totalSoulsEarned = STARTER_SOULS;
            this.nodeLevels = createEmptyNodeLevels();
        }
    }

    private save() {
        try {
            const payload: ProgressionSave = {
                version: SAVE_VERSION,
                souls: this.souls,
                totalSoulsEarned: this.totalSoulsEarned,
                nodeLevels: { ...this.nodeLevels },
                highestStage: this.highestStage,
            };
            sys.localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
        } catch (err) {
            console.warn('[MetaProgression] Failed to save:', err);
        }
    }
}
