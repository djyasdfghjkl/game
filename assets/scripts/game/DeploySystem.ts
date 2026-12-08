import { MetaModifiers } from './MetaProgression';
import { BATTLE_RULES, Faction, UNIT_CONFIGS, UPGRADE_CONFIG, UnitId, getEnabledUnitIds, isUnitUnlocked, UNLOCK_SCHEDULE } from './UnitConfig';

export interface DeployValidationResult {
    ok: boolean;
    reason?: string;
}

export interface FactionDeployState {
    faction: Faction;
    currentPopulation: number;
    waveBudgetRemaining: number;
    queuedCounts: Record<UnitId, number>;
    matchDeployedCounts: Record<UnitId, number>;
    unitLevels: Record<UnitId, number>;
}

function createZeroRecord(): Record<UnitId, number> {
    return {
        melee: 0, archer: 0, shield: 0, pyro: 0, tyrant: 0,
        spear: 0, assassin: 0, shaman: 0, siege: 0,
    };
}

function createLevelRecord(): Record<UnitId, number> {
    return {
        melee: 1, archer: 1, shield: 1, pyro: 1, tyrant: 1,
        spear: 1, assassin: 1, shaman: 1, siege: 1,
    };
}

export class DeploySystem {
    private states: Record<Faction, FactionDeployState>;
    private waveBudgetBonus = 0;
    private populationBonus = 0;

    constructor() {
        this.states = {
            left: this.createFactionState('left'),
            right: this.createFactionState('right'),
        };
    }

    private createFactionState(faction: Faction): FactionDeployState {
        return {
            faction,
            currentPopulation: 0,
            waveBudgetRemaining: this.getMaxWaveBudget(),
            queuedCounts: createZeroRecord(),
            matchDeployedCounts: createZeroRecord(),
            unitLevels: createLevelRecord(),
        };
    }

    reset() {
        this.states.left = this.createFactionState('left');
        this.states.right = this.createFactionState('right');
    }

    applyMetaModifiers(modifiers: MetaModifiers) {
        const previousMax = this.getMaxWaveBudget();
        this.waveBudgetBonus = modifiers.waveBudgetBonus;
        this.populationBonus = modifiers.populationBonus;
        const newMax = this.getMaxWaveBudget();
        const delta = newMax - previousMax;
        for (const faction of ['left', 'right'] as Faction[]) {
            const st = this.states[faction];
            if (!st) continue;
            st.waveBudgetRemaining = Math.max(0, Math.min(newMax, st.waveBudgetRemaining + delta));
        }
    }

    getMaxWaveBudget(): number {
        return BATTLE_RULES.waveBudget + this.waveBudgetBonus;
    }

    getMaxPopulation(): number {
        return BATTLE_RULES.maxPopulation + this.populationBonus;
    }

    getState(faction: Faction): FactionDeployState {
        return this.states[faction];
    }

    getUnitLevel(faction: Faction, unitId: UnitId): number {
        return this.states[faction].unitLevels[unitId];
    }

    upgradeUnit(faction: Faction, unitId: UnitId): boolean {
        const st = this.states[faction];
        if (st.unitLevels[unitId] >= UPGRADE_CONFIG.maxLevel) return false;
        st.unitLevels[unitId] += 1;
        return true;
    }

    private stage = 1;
    setStage(stage: number) { this.stage = Math.max(1, Math.floor(stage)); }
    getStage(): number { return this.stage; }

    getQueuedPopulation(faction: Faction): number {
        const st = this.states[faction];
        let total = 0;
        for (const id of getEnabledUnitIds()) {
            total += st.queuedCounts[id] * UNIT_CONFIGS[id].population;
        }
        return total;
    }

    getRemainingDeployableCount(faction: Faction, unitId: UnitId): number {
        const cfg = UNIT_CONFIGS[unitId];
        if (!isUnitUnlocked(faction, unitId, this.stage)) return 0;
        const st = this.states[faction];
        const byWave = cfg.maxPerWave - st.queuedCounts[unitId];
        const byMatch = cfg.maxPerMatch > 0
            ? cfg.maxPerMatch - (st.matchDeployedCounts[unitId] + st.queuedCounts[unitId])
            : 999;
        const byBudget = Math.floor(st.waveBudgetRemaining / cfg.population);
        const byCap = Math.floor((this.getMaxPopulation() - (st.currentPopulation + this.getQueuedPopulation(faction))) / cfg.population);
        return Math.max(0, Math.min(byWave, byMatch, byBudget, byCap));
    }

    canQueueUnit(faction: Faction, unitId: UnitId): DeployValidationResult {
        const cfg = UNIT_CONFIGS[unitId];
        if (!cfg.enabled) {
            return { ok: false, reason: `${cfg.name} 当前版本暂未启用` };
        }
        if (!isUnitUnlocked(faction, unitId, this.stage)) {
            return { ok: false, reason: `${cfg.name} 第 ${UNLOCK_SCHEDULE[unitId][faction]} 关解锁` };
        }
        const st = this.states[faction];
        if (cfg.maxPerMatch > 0 && st.matchDeployedCounts[unitId] + st.queuedCounts[unitId] >= cfg.maxPerMatch) {
            return { ok: false, reason: `${cfg.name} 每场最多部署 ${cfg.maxPerMatch} 只` };
        }
        if (st.queuedCounts[unitId] >= cfg.maxPerWave) {
            return { ok: false, reason: `${cfg.name} 本波已达上限 (${cfg.maxPerWave}只)` };
        }
        if (st.waveBudgetRemaining < cfg.population) {
            return { ok: false, reason: `本波部署额度不足 (需 ${cfg.population}，剩余 ${st.waveBudgetRemaining})` };
        }
        const projectedPop = st.currentPopulation + this.getQueuedPopulation(faction) + cfg.population;
        if (projectedPop > this.getMaxPopulation()) {
            return { ok: false, reason: `战场总人口已满 (${this.getMaxPopulation()})` };
        }
        return { ok: true };
    }

    queueUnit(faction: Faction, unitId: UnitId): DeployValidationResult {
        const check = this.canQueueUnit(faction, unitId);
        if (!check.ok) return check;
        const st = this.states[faction];
        st.queuedCounts[unitId] += 1;
        st.waveBudgetRemaining -= UNIT_CONFIGS[unitId].population;
        return { ok: true };
    }

    unqueueUnit(faction: Faction, unitId: UnitId): boolean {
        const st = this.states[faction];
        if (st.queuedCounts[unitId] <= 0) return false;
        st.queuedCounts[unitId] -= 1;
        st.waveBudgetRemaining = Math.min(
            this.getMaxWaveBudget(),
            st.waveBudgetRemaining + UNIT_CONFIGS[unitId].population,
        );
        return true;
    }

    /**
     * Commit current wave queue to spawn list.
     * Unused wave budget does NOT carry over to the next wave.
     */
    commitWave(faction: Faction): UnitId[] {
        const st = this.states[faction];
        const spawnList: UnitId[] = [];
        for (const id of getEnabledUnitIds()) {
            const count = st.queuedCounts[id];
            for (let i = 0; i < count; i++) {
                const pop = UNIT_CONFIGS[id].population;
                if (st.currentPopulation + pop <= this.getMaxPopulation()) {
                    spawnList.push(id);
                    st.currentPopulation += pop;
                    st.matchDeployedCounts[id] += 1;
                }
            }
            st.queuedCounts[id] = 0;
        }
        st.waveBudgetRemaining = this.getMaxWaveBudget();
        return spawnList;
    }

    releasePopulation(faction: Faction, unitId: UnitId) {        const st = this.states[faction];
        st.currentPopulation = Math.max(0, st.currentPopulation - UNIT_CONFIGS[unitId].population);
    }

    isTyrantUsed(faction: Faction): boolean {
        const st = this.states[faction];
        return st.matchDeployedCounts.tyrant + st.queuedCounts.tyrant >= UNIT_CONFIGS.tyrant.maxPerMatch;
    }

    /**
     * 击杀战利品回流:每只敌人被击杀后返还少量军资,上限为本波额度的两倍,
     * 让「杀得越快→建得越多」的正反馈成立,但不会无限滚雪球。
     */
    addWaveBudget(faction: Faction, amount: number) {
        const st = this.states[faction];
        const cap = this.getMaxWaveBudget() * 2;
        st.waveBudgetRemaining = Math.min(cap, st.waveBudgetRemaining + Math.max(0, amount));
    }
}
