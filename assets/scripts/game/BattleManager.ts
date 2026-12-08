import {
    _decorator, Camera, Component, Color, Material, MeshRenderer, Node, Prefab, instantiate, profiler, resources, Vec3,
} from 'cc';
import { ACTIVE_SKILLS, ActiveSkillId, ActiveSkillSystem } from './ActiveSkills';
import { BuildingSystem } from './BuildingSystem';
import { DeploySystem } from './DeploySystem';
import {
    MetaProgression, SKILL_NODES, SKILL_NODE_MAP, SkillNodeId,
} from './MetaProgression';
import { EffectsAndProjectilePool } from './ObjectPool';
import { SharedRenderResources } from './SharedRenderResources';
import { UIManager } from './UIManager';
import { BATTLE_RULES, Faction, UNIT_CONFIGS, UnitId, getUnlockedUnitIds } from './UnitConfig';
import { UnitEntity } from './UnitEntity';
import { UnitManager } from './UnitManager';
const { ccclass } = _decorator;

export type MatchOutcome = 'playing' | 'left_win' | 'right_win' | 'draw';

@ccclass('BattleManager')
export class BattleManager extends Component {
    private worldRoot!: Node;
    private buildings = new BuildingSystem();
    private deploy = new DeploySystem();
    private units!: UnitManager;
    private vfxPool!: EffectsAndProjectilePool;
    private ui = new UIManager();
    private progression = new MetaProgression();
    private activeSkills = new ActiveSkillSystem();

    private matchTimeRemaining = BATTLE_RULES.matchDurationSec;
    private isOvertime = false;
    private waveNumber = 1;
    private stage = 1;
    private waveCountdown = BATTLE_RULES.waveIntervalSec;
    private outcome: MatchOutcome = 'playing';
    private toastMessage = '点击下方兵种卡片排兵，倒计时结束或点击「立即出兵」自动参战！';
    private toastTimer = 4.0;
    private uiRefreshTimer = 0;
    private initialized = false;
    private skillTreeOpen = false;
    private paused = false;
    private menuOpen = true;
    private volumeOn = true;
    private vfxQuality = 2;
    private damageTextOn = true;
    private speedScale = 1;
    private killCount = 0;
    private resultSoulReward = 0;
    private rewardKills = true;
    private lastLeftBaseHp = BATTLE_RULES.baseMaxHp;
    private lastRightBaseHp = BATTLE_RULES.baseMaxHp;
    private wallHitCooldown = 0;

    onLoad() {
        try {
        profiler.hideStats();
        const scene = this.node.scene || this.node.parent!;
        this.worldRoot = new Node('BattleWorldRoot');
        scene.addChild(this.worldRoot);

        this.buildBattlefieldGround();
        this.setupBattleCamera();

        this.buildings.init(this.worldRoot);
        this.buildings.applyMetaModifiers(this.progression.getModifiers());
        this.deploy.applyMetaModifiers(this.progression.getModifiers());
        this.deploy.setStage(this.stage);
        this.units = new UnitManager(
            this.worldRoot,
            () => this.progression.getModifiers(),
            (unit) => this.handleUnitKilled(unit),
        );
        this.vfxPool = new EffectsAndProjectilePool(this.worldRoot);

        this.ui.init(scene, {
            onQueueUnit: (id) => this.handlePlayerQueue(id),
            onUnqueueUnit: (id) => this.handlePlayerUnqueue(id),
            onUpgradeUnit: (id) => this.handlePlayerUpgrade(id),
            onConfirmDeployNow: () => this.triggerWaveSpawn(),
            onRestartMatch: () => this.restartMatch(),
            onNextStage: () => this.advanceStage(),
            onOpenSkillTree: () => this.setSkillTreeOpen(true),
            onCloseSkillTree: () => this.setSkillTreeOpen(false),
            onUpgradeSkill: (id) => this.handleUpgradeSkill(id),
            onCastSkill: (id) => this.handleCastSkill(id),
            onStartBattle: () => this.startBattle(),
            onToggleVolume: () => this.toggleVolume(),
            onCycleVfxQuality: () => this.cycleVfxQuality(),
            onToggleDamageText: () => this.toggleDamageText(),
            onStressSpawn: (count) => this.runStressTest(count),
            onPause: () => {
                this.paused = !this.paused;
                this.showToast(this.paused ? '已暂停 · 编队与技能仍可用' : '继续战斗');
            },
            onSpeed: () => {
                this.speedScale = this.speedScale === 1 ? 2 : this.speedScale === 2 ? 3 : 1;
                this.showToast(`速度 x${this.speedScale}`);
            },
            onSettings: () => this.ui.openSettings(),
            onResume: () => { this.paused = false; },
            onExitToMenu: () => this.returnToMenu(),
        });

        const camNode = scene.getChildByName('Main Camera') || scene.getChildByName('Camera');
        const mainCam = camNode ? camNode.getComponent(Camera) : null;
        const uiCanvas = this.ui.getCanvasNode();
        if (uiCanvas) {
            this.vfxPool.bindFloatingTextLayer(uiCanvas, mainCam);
        }
        // 金币飞行反馈:击杀的金色光点落到顶部金币牌上,落地时计数回弹
        this.vfxPool.setCoinTarget(() => this.ui.getCoinAnchor(), () => this.ui.bumpCoin());

        (globalThis as any).__goblinStressTest = (count: number) => this.runStressTest(count);
        (globalThis as any).__goblinStart = () => this.startBattle();
        (globalThis as any).__goblinCast = (id: string) => this.handleCastSkill(id as ActiveSkillId);
        (globalThis as any).__goblinPause = () => { this.paused = !this.paused; this.refreshUI(); };
        (globalThis as any).__goblinQueue = (id: string) => this.handlePlayerQueue(id as UnitId);
        (globalThis as any).__goblinVfx = () => this.vfxPool.getDebugCounts();
        (globalThis as any).__goblinVfxDump = () => this.vfxPool.dumpVfx();
        (globalThis as any).__goblinFinish = (outcome: string) => { this.finishMatch(outcome as MatchOutcome); };
        (globalThis as any).__goblinCodex = () => this.ui.openCodex();
        (globalThis as any).__goblinSettings = () => this.ui.openSettings();
        (globalThis as any).__goblinMenu = () => this.returnToMenu();
        (globalThis as any).__goblinTree = () => this.setSkillTreeOpen(true);
        (globalThis as any).__goblinBurst = (x: number, y: number, z: number) => {
            this.vfxPool.spawnVfx('vfx_keg', new Vec3(x, y, z), 0.75, 0.5, 4.2);
            this.vfxPool.spawnVfx('vfx_flash', new Vec3(x, y + 0.4, z), 0.3, 0.5, 2.6);
            return this.vfxPool.getDebugCounts();
        };
        (globalThis as any).__goblinMetrics = () => ({
            activeUnits: this.units.getAllUnits().length,
            aliveUnits: this.units.getAllUnits().filter((u) => u.isAlive).length,
            worldChildren: this.worldRoot.children.length,
            souls: this.progression.getSouls(),
            skillTreeOpen: this.skillTreeOpen,
        });
        (globalThis as any).__goblinAddSouls = (amount: number) => this.progression.addSouls(amount);

        this.refreshUI();
        this.initialized = true;
        } catch (err) {
            console.error('[BattleManager] onLoad failed:', err);
        }
    }

    private makeUnlitMat(color: Color): Material {
        return SharedRenderResources.getUnlitMaterial(color, false, true);
    }

    private addEnvBox(name: string, w: number, h: number, l: number, pos: Vec3, color: Color, rotY = 0) {
        const n = new Node(name);
        const mr = n.addComponent(MeshRenderer);
        mr.mesh = SharedRenderResources.getBoxMesh(w, h, l);
        mr.material = this.makeUnlitMat(color);
        n.setPosition(pos);
        if (rotY !== 0) n.setRotationFromEuler(0, rotY, 0);
        this.worldRoot.addChild(n);
        return n;
    }

    private buildBattlefieldGround() {
        // Blender 生成的黄昏哥布林营地战场(tools/map/build_map.py);加载失败时退回程序化草地
        resources.load('models/map/goblin_camp_battlefield/goblin_camp_battlefield', Prefab, (err, prefab) => {
            if (err || !prefab) {
                console.warn('[BattleManager] map prefab load failed, using fallback ground:', err);
                this.buildFallbackGround();
                return;
            }
            const map = instantiate(prefab);
            map.name = 'GoblinCampBattlefield';
            this.worldRoot.addChild(map);
        });
    }

    private buildFallbackGround() {
        // Lush outer meadow
        this.addEnvBox('BattlefieldGrass', 82, 0.4, 38, new Vec3(0, -0.22, -2), new Color(86, 134, 58, 255));
        // Subtle grass striping for depth
        for (let x = -36; x <= 36; x += 8) {
            this.addEnvBox(`GrassStripe_${x}`, 3.8, 0.41, 31, new Vec3(x, -0.215, -1.5), new Color(96, 146, 64, 255));
        }

        // Sandy/dirt battle road with darker curb edges
        this.addEnvBox('RoadCurbTop', 66, 0.44, 0.62, new Vec3(0, -0.18, -6.62), new Color(102, 82, 54, 255));
        this.addEnvBox('RoadCurbBot', 66, 0.44, 0.62, new Vec3(0, -0.18, 6.62), new Color(102, 82, 54, 255));
        this.addEnvBox('BattleLane', 66, 0.43, 12.55, new Vec3(0, -0.185, 0), new Color(172, 142, 96, 255));
        // Center worn track + midfield line
        this.addEnvBox('CenterTrack', 62, 0.435, 6.2, new Vec3(0, -0.182, 0), new Color(188, 158, 108, 255));
        this.addEnvBox('MidLine', 0.3, 0.44, 12.3, new Vec3(0, -0.18, 0), new Color(218, 195, 148, 255));

        // Wooden fence posts & tribal torches along the back road edge
        for (let x = -30; x <= 30; x += 6) {
            this.addEnvBox(`Post_${x}`, 0.26, 0.95, 0.26, new Vec3(x, 0.45, -7.1), new Color(92, 62, 38, 255));
            if (Math.abs(x) < 28) {
                // Glowing tribal torch flame
                const flame = new Node(`Torch_${x}`);
                const fmr = flame.addComponent(MeshRenderer);
                fmr.mesh = SharedRenderResources.getSphereMesh(0.18, 8);
                fmr.material = this.makeUnlitMat(new Color(255, 175, 45, 255));
                flame.setPosition(x, 1.05, -7.1);
                this.worldRoot.addChild(flame);
            }
        }
        // Horizontal fence rail
        this.addEnvBox('FenceRail', 60, 0.14, 0.14, new Vec3(0, 0.65, -7.1), new Color(115, 78, 48, 255));

        // Stylized low-poly pine trees & boulders in the background
        const treeXs = [-36, -31, -26, -21, -16, -11, -6, 0, 6, 11, 16, 21, 26, 31, 36];
        for (let i = 0; i < treeXs.length; i++) {
            const tx = treeXs[i];
            const tz = -9.0 - (i % 3) * 1.35;
            const sc = 0.85 + (i % 3) * 0.22;
            this.addEnvBox(`Trunk_${i}`, 0.35 * sc, 1.1 * sc, 0.35 * sc, new Vec3(tx, 0.55 * sc, tz), new Color(96, 64, 38, 255));
            const cone = new Node(`TreeTop_${i}`);
            const cmr = cone.addComponent(MeshRenderer);
            cmr.mesh = SharedRenderResources.getConeMesh(1.05 * sc, 2.2 * sc, 7);
            cmr.material = this.makeUnlitMat(i % 2 === 0 ? new Color(54, 112, 52, 255) : new Color(66, 126, 58, 255));
            cone.setPosition(tx, 2.0 * sc, tz);
            this.worldRoot.addChild(cone);
        }

        // Distant stylized mountain peaks on the horizon
        const peaks = [
            { x: -34, y: 3.5, z: -21, r: 7.2, h: 9.5, c: new Color(78, 108, 128, 255) },
            { x: -18, y: 4.2, z: -23, r: 8.5, h: 11.5, c: new Color(68, 98, 122, 255) },
            { x: 0, y: 4.5, z: -24, r: 9.2, h: 12.0, c: new Color(64, 94, 118, 255) },
            { x: 18, y: 4.0, z: -22, r: 8.1, h: 10.8, c: new Color(74, 104, 126, 255) },
            { x: 34, y: 4.5, z: -21, r: 7.7, h: 11.0, c: new Color(64, 94, 118, 255) },
        ];
        for (let i = 0; i < peaks.length; i++) {
            const p = peaks[i];
            const m = new Node(`Mountain_${i}`);
            const mr = m.addComponent(MeshRenderer);
            mr.mesh = SharedRenderResources.getConeMesh(p.r, p.h, 6);
            mr.material = this.makeUnlitMat(p.c);
            m.setPosition(p.x, p.y, p.z);
            this.worldRoot.addChild(m);
        }

        // Fluffy cartoon clouds
        const clouds = [
            new Vec3(-27, 8.8, -18),
            new Vec3(-9, 9.6, -19),
            new Vec3(9, 9.2, -19),
            new Vec3(27, 8.7, -18),
        ];
        clouds.forEach((cp, idx) => {
            for (let j = -1; j <= 1; j++) {
                const puff = new Node(`Cloud_${idx}_${j}`);
                const pmr = puff.addComponent(MeshRenderer);
                pmr.mesh = SharedRenderResources.getSphereMesh(j === 0 ? 1.25 : 0.9, 8);
                pmr.material = this.makeUnlitMat(new Color(245, 248, 252, 255));
                puff.setPosition(cp.x + j * 1.05, cp.y + (j === 0 ? 0.25 : 0), cp.z);
                this.worldRoot.addChild(puff);
            }
        });
    }

    runStressTest(totalUnits: number) {
        this.rewardKills = false;
        this.skillTreeOpen = false;
        this.resultSoulReward = 0;
        this.units.clearAll();
        this.vfxPool.clearAll();
        this.buildings.reset();
        this.deploy.reset();
        this.outcome = 'playing';
        this.matchTimeRemaining = BATTLE_RULES.matchDurationSec;
        this.waveCountdown = BATTLE_RULES.waveIntervalSec;

        const pool: UnitId[] = ['melee', 'archer', 'shield', 'pyro', 'spear', 'assassin', 'shaman'];
        const half = Math.floor(totalUnits / 2);
        for (let i = 0; i < totalUnits; i++) {
            const faction: Faction = i < half ? 'left' : 'right';
            const idxInSide = i < half ? i : i - half;
            const unitId: UnitId = idxInSide === 0 ? 'tyrant' : pool[idxInSide % pool.length];
            const laneZ = ((idxInSide % 9) - 4) * 1.35 + (Math.random() - 0.5) * 0.25;
            const u = this.units.spawnUnit(unitId, faction, 1, laneZ);
            // Spread units across each side so combat engages immediately
            const spreadX = faction === 'left'
                ? -20.5 + (idxInSide % 10) * 2.25
                : 20.5 - (idxInSide % 10) * 2.25;
            u.node.setPosition(spreadX, 0, u.pos.z);
            u.syncOverlayPositions();
        }
        this.showToast(`性能压测模式：已同屏生成 ${totalUnits} 个单位（含暴君/远程/治疗/爆破）`);
        this.refreshUI();
    }

    private setupBattleCamera() {
        const scene = this.node.scene;
        if (!scene) return;
        const camNode = scene.getChildByName('Main Camera') || scene.getChildByName('Camera');
        if (!camNode) return;
        const cam = camNode.getComponent(Camera);
        if (cam) {
            // 底色由场景里的黄昏暖橙提供,运行时只做兜底,避免覆盖场景配色
            cam.clearColor = new Color(196, 120, 84, 255);
        }
        // 取景:两侧城墙(±30)都要留在画面内,营地留在上方做背景
        camNode.setWorldPosition(0, 20.6, 38.5);
        camNode.lookAt(new Vec3(0, 0.7, -2.2));
    }

    private startInitialSkirmish() {
        // Queue a balanced starter wave for both sides so battle starts immediately
        for (const id of getUnlockedUnitIds('left', this.deploy.getStage()).slice(0, 2)) {
            this.deploy.queueUnit('left', id);
            this.deploy.queueUnit('left', id);
        }
        this.planEnemyWave();
        this.commitAndSpawnBothSides();
    }

    private handlePlayerQueue(id: UnitId) {
        if (this.outcome !== 'playing') return;
        const res = this.deploy.queueUnit('left', id);
        if (!res.ok) {
            this.showToast(res.reason || '无法部署该兵种');
        }
        this.refreshUI();
    }

    private handlePlayerUnqueue(id: UnitId) {
        if (this.outcome !== 'playing') return;
        this.deploy.unqueueUnit('left', id);
        this.refreshUI();
    }

    private handlePlayerUpgrade(id: UnitId) {
        if (this.outcome !== 'playing') return;
        if (this.deploy.upgradeUnit('left', id)) {
            const lv = this.deploy.getUnitLevel('left', id);
            this.showToast(`${UNIT_CONFIGS[id].name} 升级至 Lv.${lv} (生命+${(lv - 1) * 5}% 攻击+${(lv - 1) * 4}%)`);
        } else {
            this.showToast(`${UNIT_CONFIGS[id].name} 已达最高等级 Lv.10`);
        }
        this.refreshUI();
    }

    private handleUnitKilled(unit: UnitEntity) {
        if (!this.rewardKills || unit.faction !== 'right') return;
        this.killCount++;
        const eliteSouls: Partial<Record<UnitId, number>> = {
            shield: 2,
            spear: 2,
            archer: 2,
            pyro: 3,
            assassin: 3,
            shaman: 3,
            tyrant: 15,
        };
        const modifiers = this.progression.getModifiers();
        const baseSouls = (eliteSouls[unit.unitId] || 1) + modifiers.killSoulBonus;
        const gained = this.progression.addSouls(baseSouls);
        const isBoss = unit.unitId === 'tyrant';
        this.vfxPool.spawnDamageText(
            new Vec3(unit.pos.x, isBoss ? 2.1 : 1.25, unit.pos.z),
            `+${gained} 魂`,
            new Color(105, 244, 184, 255),
            isBoss,
        );
        // 战利品回流:军资 + 金币光点沿弧线飞向顶部计数牌
        this.deploy.addWaveBudget('left', isBoss ? 4 : 1);
        this.vfxPool.spawnCoinTrail(new Vec3(unit.pos.x, isBoss ? 1.4 : 0.7, unit.pos.z), isBoss ? 8 : 4);
    }

    private setSkillTreeOpen(open: boolean) {
        if (this.skillTreeOpen === open) return;
        this.skillTreeOpen = open;
        this.toastMessage = '';
        this.refreshUI();
    }

    private startBattle() {
        if (!this.menuOpen) return;
        this.menuOpen = false;
        this.paused = false;
        this.activeSkills.reset();
        this.lastLeftBaseHp = this.buildings.getBase('left').hp;
        this.lastRightBaseHp = this.buildings.getBase('right').hp;
        this.startInitialSkirmish();
        this.toastMessage = '点下方兵牌编队，倒计时结束或点「立即出兵」推上战场！';
        this.toastTimer = 4.0;
        this.refreshUI();
    }

    private returnToMenu() {
        this.menuOpen = true;
        this.paused = false;
        this.skillTreeOpen = false;
        this.outcome = 'playing';
        this.toastMessage = '';
        this.units.clearAll();
        this.vfxPool.clearAll();
        this.deploy.reset();
        this.buildings.reset();
        this.deploy.applyMetaModifiers(this.progression.getModifiers());
        this.buildings.applyMetaModifiers(this.progression.getModifiers());
        this.deploy.setStage(this.stage);
        this.activeSkills.reset();
        this.killCount = 0;
        this.waveNumber = 1;
        this.waveCountdown = BATTLE_RULES.waveIntervalSec;
        this.matchTimeRemaining = BATTLE_RULES.matchDurationSec;
        this.isOvertime = false;
        this.resultSoulReward = 0;
        // 主界面不摆战斗单位:营地里只留地图与敌潮剪影,点「继续征战」再列阵
        this.refreshUI();
    }

    private cycleVfxQuality() {
        this.vfxQuality = (this.vfxQuality + 2) % 3;
        this.vfxPool.setVfxQuality(this.vfxQuality);
        this.showToast(['特效强度：低', '特效强度：中', '特效强度：高'][this.vfxQuality]);
    }

    private toggleDamageText() {
        this.damageTextOn = !this.damageTextOn;
        this.vfxPool.setDamageTextEnabled(this.damageTextOn);
        this.showToast(this.damageTextOn ? '伤害数字已开启' : '伤害数字已关闭');
    }

    private toggleVolume() {
        this.volumeOn = !this.volumeOn;
        this.showToast(this.volumeOn ? '音量已开启' : '已静音');
        this.refreshUI();
    }

    private handleCastSkill(id: ActiveSkillId) {
        if (this.menuOpen) return;
        const def = ACTIVE_SKILLS.find((s) => s.id === id);
        const result = this.activeSkills.cast(id, {
            units: this.units.getAllUnits(),
            vfxPool: this.vfxPool,
            playerFaction: 'left',
        });
        if (!result.ok) {
            this.showToast(result.reason || '技能暂时无法释放');
            return;
        }
        if (def) this.showToast(`「${def.name}」${def.hint}`);
        this.refreshUI();
    }

    private handleUpgradeSkill(id: SkillNodeId) {
        const result = this.progression.upgrade(id);
        if (!result.ok) {
            this.showToast(result.reason || '暂时无法升级');
            this.refreshUI();
            return;
        }

        const modifiers = this.progression.getModifiers();
        this.deploy.applyMetaModifiers(modifiers);
        this.buildings.applyMetaModifiers(modifiers);
        const node = SKILL_NODE_MAP[id];
        this.showToast(
            `「${node.name}」升至 Lv.${this.progression.getNodeLevel(id)}，消耗 ${result.cost} 灵魂`,
        );
        this.refreshUI();
    }

    private showToast(msg: string) {
        this.toastMessage = msg;
        this.toastTimer = 2.6;
    }

    private planEnemyWave() {
        const unlocked = getUnlockedUnitIds('right', this.deploy.getStage());
        const pool: UnitId[] = this.waveNumber >= 4 && unlocked.indexOf('tyrant') >= 0 && !this.deploy.isTyrantUsed('right')
            ? ['tyrant']
            : unlocked.filter((id) => id !== 'tyrant');

        let safety = 0;
        while (safety < 20) {
            safety++;
            const pick = pool[Math.floor(Math.random() * pool.length)];
            const res = this.deploy.queueUnit('right', pick);
            if (!res.ok) {
                if (!this.deploy.queueUnit('right', 'melee').ok) break;
            }
        }
    }

    private triggerWaveSpawn() {
        if (this.outcome !== 'playing') return;
        this.planPlayerWave();
        this.planEnemyWave();
        this.commitAndSpawnBothSides();
        this.waveNumber += 1;
        this.waveCountdown = BATTLE_RULES.waveIntervalSec;
        this.refreshUI();
    }

    private planPlayerWave() {
        const unlocked = getUnlockedUnitIds('left', this.deploy.getStage()).filter((id) => id !== 'tyrant');
        const mix: UnitId[] = ['melee', 'melee'];
        for (const id of unlocked) if (id !== 'melee') mix.push(id);
        for (let k = 0; k < 12; k++) {
            this.deploy.queueUnit('left', mix[k % mix.length]);
        }
    }

    private commitAndSpawnBothSides() {
        for (const faction of ['left', 'right'] as Faction[]) {
            const list = this.deploy.commitWave(faction);
            list.forEach((id, idx) => {
                const level = this.deploy.getUnitLevel(faction, id);
                const laneZ = ((idx % 9) - 4) * 1.28 + (Math.random() - 0.5) * 0.35;
                this.units.spawnUnit(id, faction, level, laneZ);
            });
        }
    }

    private restartMatch() {
        this.paused = false;
        this.menuOpen = false;
        this.speedScale = 1;
        this.killCount = 0;
        this.activeSkills.reset();
        this.units.clearAll();
        this.vfxPool.clearAll();
        this.buildings.reset();
        this.deploy.reset();
        this.buildings.applyMetaModifiers(this.progression.getModifiers());
        this.deploy.applyMetaModifiers(this.progression.getModifiers());
        this.deploy.setStage(this.stage);
        this.matchTimeRemaining = BATTLE_RULES.matchDurationSec;
        this.isOvertime = false;
        this.waveNumber = 1;
        this.waveCountdown = BATTLE_RULES.waveIntervalSec;
        this.outcome = 'playing';
        this.rewardKills = true;
        this.skillTreeOpen = false;
        this.resultSoulReward = 0;
        this.showToast('新对局开始！');
        this.startInitialSkirmish();
        this.refreshUI();
    }

    update(dt: number) {
        if (!this.initialized) return;
        if (this.toastTimer > 0) {
            this.toastTimer -= dt;
            if (this.toastTimer <= 0) this.toastMessage = '';
        }

        if (this.menuOpen) {
            // 主界面:战场静止,只刷新灵魂余额等静态信息
            this.uiRefreshTimer += dt;
            if (this.uiRefreshTimer >= 0.2) {
                this.uiRefreshTimer = 0;
                this.refreshUI();
            }
            return;
        }

        if (this.wallHitCooldown > 0) this.wallHitCooldown -= dt;

        if (this.outcome === 'playing' && !this.skillTreeOpen && !this.paused) {
            dt *= this.speedScale;
            this.matchTimeRemaining -= dt;
            this.waveCountdown -= dt;
            this.activeSkills.update(dt);

            if (this.waveCountdown <= 0) {
                this.triggerWaveSpawn();
            }

            this.units.update(dt, this.buildings, this.deploy, this.vfxPool);
            this.vfxPool.update(dt);
            this.vfxPool.setUnitBudget(this.units.getAllUnits().length);
            this.evaluateWinConditions();
        }

        this.checkWallHits();

        this.uiRefreshTimer += dt;
        if (this.uiRefreshTimer >= 0.1) {
            this.uiRefreshTimer = 0;
            this.refreshUI();
        }
    }

    /** 城墙受击反馈:耐久掉一截就抖一次灰 + 木屑 */
    private checkWallHits() {
        const left = this.buildings.getBase('left');
        const right = this.buildings.getBase('right');
        if (left && left.hp < this.lastLeftBaseHp && this.wallHitCooldown <= 0) {
            this.wallHitCooldown = 0.25;
            this.vfxPool.spawnWallHit(new Vec3(left.x, 1.6, 0));
        }
        if (right && right.hp < this.lastRightBaseHp && this.wallHitCooldown <= 0) {
            this.wallHitCooldown = 0.25;
            this.vfxPool.spawnWallHit(new Vec3(right.x, 1.6, 0));
        }
        this.lastLeftBaseHp = left ? left.hp : 0;
        this.lastRightBaseHp = right ? right.hp : 0;
    }

    private evaluateWinConditions() {
        const leftHp = this.buildings.getBase('left').hp;
        const rightHp = this.buildings.getBase('right').hp;

        if (leftHp <= 0 && rightHp <= 0) {
            this.finishMatch('draw');
            return;
        }
        if (rightHp <= 0) {
            this.finishMatch('left_win');
            return;
        }
        if (leftHp <= 0) {
            this.finishMatch('right_win');
            return;
        }

        if (this.matchTimeRemaining <= 0) {
            const lPct = this.buildings.getHpPercent('left');
            const rPct = this.buildings.getHpPercent('right');
            if (Math.abs(lPct - rPct) > 0.0001) {
                this.finishMatch(lPct > rPct ? 'left_win' : 'right_win');
            } else if (!this.isOvertime) {
                this.isOvertime = true;
                this.matchTimeRemaining = BATTLE_RULES.overtimeDurationSec;
                this.showToast('双方基地血量相同，进入 30 秒加时赛！');
            } else {
                this.finishMatch('draw');
            }
        }
    }

    private finishMatch(outcome: MatchOutcome) {
        if (this.outcome !== 'playing') return;
        this.outcome = outcome;
        this.resultSoulReward = 0;
        if (outcome === 'left_win') {
            const modifiers = this.progression.getModifiers();
            const victorySouls = 26 + this.waveNumber * 4 + modifiers.victorySoulBonus;
            this.resultSoulReward = this.progression.addSouls(victorySouls);
        }
        this.refreshUI();
    }

    /** 结算点"下一关":推进关卡并开新局 */
    private advanceStage() {
        if (this.outcome === 'left_win') {
            this.stage += 1;
            this.progression.recordStage(this.stage);
        }
        this.restartMatch();
        this.showToast(`第 ${this.stage} 关 · 营地推进`);
    }

    private refreshUI() {
        const leftState = this.deploy.getState('left');
        const leftBase = this.buildings.getBase('left');
        const rightBase = this.buildings.getBase('right');
        const resultText =
            this.outcome === 'left_win'
                ? `胜利！第 ${this.waveNumber} 波击穿了敌方营地`
                : this.outcome === 'right_win'
                    ? '失败！我方基地被摧毁'
                    : this.outcome === 'draw'
                        ? '平局！加时赛势均力敌'
                        : '';

        this.ui.render({
            leftBaseHp: leftBase.hp,
            leftBaseMaxHp: leftBase.maxHp,
            rightBaseHp: rightBase.hp,
            rightBaseMaxHp: rightBase.maxHp,
            matchTimeRemaining: this.matchTimeRemaining,
            isOvertime: this.isOvertime,
            waveNumber: this.waveNumber,
            waveCountdown: this.waveCountdown,
            currentPopulation: leftState.currentPopulation,
            queuedPopulation: this.deploy.getQueuedPopulation('left'),
            waveBudgetRemaining: leftState.waveBudgetRemaining,
            waveBudgetMax: this.deploy.getMaxWaveBudget(),
            maxPopulation: this.deploy.getMaxPopulation(),
            tyrantUsed: this.deploy.isTyrantUsed('left'),
            souls: this.progression.getSouls(),
            totalSoulsEarned: this.progression.getTotalSoulsEarned(),
            kills: this.killCount,
            skillTreeOpen: this.skillTreeOpen,
            resultSoulReward: this.resultSoulReward,
            paused: this.paused,
            outcome: this.outcome === 'playing' ? 'none' : this.outcome,
            resultText,
            toastMessage: this.toastMessage,
            menuOpen: this.menuOpen,
            stage: this.stage,
            volumeOn: this.volumeOn,
            vfxQuality: this.vfxQuality,
            damageTextOn: this.damageTextOn,
            skills: this.activeSkills.getStates(),
            skillNodes: SKILL_NODES.map((node) => {
                const level = this.progression.getNodeLevel(node.id);
                const missingRequirement = node.requires.find(
                    (requirement) => this.progression.getNodeLevel(requirement.id) < requirement.level,
                );
                const requirementNode = missingRequirement ? SKILL_NODE_MAP[missingRequirement.id] : null;
                const cost = this.progression.getNodeCost(node.id);
                return {
                    id: node.id,
                    name: node.name,
                    icon: node.icon,
                    branch: node.branch,
                    description: node.description,
                    cost,
                    level,
                    maxLevel: node.maxLevel,
                    locked: Boolean(missingRequirement),
                    requirementText: missingRequirement && requirementNode
                        ? `需要 ${requirementNode.name} Lv.${missingRequirement.level}`
                        : '',
                    canBuy: !missingRequirement
                        && level < node.maxLevel
                        && this.progression.getSouls() >= cost,
                };
            }),
            cards: getUnlockedUnitIds('left', this.deploy.getStage()).map((id) => ({
                id,
                name: UNIT_CONFIGS[id].name,
                pop: UNIT_CONFIGS[id].population,
                level: leftState.unitLevels[id],
                queued: leftState.queuedCounts[id],
                remaining: this.deploy.getRemainingDeployableCount('left', id),
                canDeploy: this.deploy.canQueueUnit('left', id).ok,
            })),
        });
    }
}
