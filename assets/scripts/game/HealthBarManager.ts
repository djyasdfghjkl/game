import { Color, MeshRenderer, Node } from 'cc';
import { SharedRenderResources } from './SharedRenderResources';
import { Faction } from './UnitConfig';

const LEFT_HP_COLOR = new Color(72, 242, 122, 255);
const RIGHT_HP_COLOR = new Color(250, 74, 74, 255);
const BOSS_HP_COLOR = new Color(255, 198, 45, 255);
const HP_BG_COLOR = new Color(20, 22, 26, 255);
const BOSS_FRAME_COLOR = new Color(240, 190, 58, 255);

interface HealthBarEntry {
    uid: number;
    isBoss: boolean;
    pivot: Node;
    fillNode: Node;
    fillMr: MeshRenderer;
    frameNode: Node | null;
    halfW: number;
    offsetY: number;
    lastRatio: number;
    lastX: number;
    lastZ: number;
}

/**
 * Centralized, pooled, GPU-instanced health bar manager.
 * Decouples HP bar nodes from unit prefabs, updates fill only on HP changes,
 * and cleans up / recycles cleanly on unit death and pool reuse.
 */
export class HealthBarManager {
    private root: Node;
    private activeMap: Map<number, HealthBarEntry> = new Map();
    private normalPool: HealthBarEntry[] = [];
    private bossPool: HealthBarEntry[] = [];

    constructor(worldRoot: Node) {
        this.root = new Node('HealthBarLayer');
        worldRoot.addChild(this.root);
    }

    private createEntry(isBoss: boolean): HealthBarEntry {
        const barW = isBoss ? 1.7 : 0.88;
        const barH = isBoss ? 0.24 : 0.15;
        const halfW = (barW - 0.08) * 0.5;
        const offsetY = isBoss ? 3.2 : 1.55;

        const pivot = new Node(isBoss ? 'BossHpBar' : 'UnitHpBar');
        this.root.addChild(pivot);

        let frameNode: Node | null = null;
        if (isBoss) {
            frameNode = new Node('BossHpFrame');
            const fmr = frameNode.addComponent(MeshRenderer);
            fmr.mesh = SharedRenderResources.getBoxMesh(barW + 0.12, barH + 0.1, 0.03);
            fmr.material = SharedRenderResources.getUnlitMaterial(BOSS_FRAME_COLOR, false, true);
            pivot.addChild(frameNode);
        }

        const bg = new Node('HpBg');
        const bgMr = bg.addComponent(MeshRenderer);
        bgMr.mesh = SharedRenderResources.getBoxMesh(barW, barH, 0.04);
        bgMr.material = SharedRenderResources.getUnlitMaterial(HP_BG_COLOR, false, true);
        pivot.addChild(bg);

        const fillNode = new Node('HpFill');
        const fillMr = fillNode.addComponent(MeshRenderer);
        fillMr.mesh = SharedRenderResources.getBoxMesh(barW - 0.08, barH - 0.05, 0.06);
        fillMr.material = SharedRenderResources.getUnlitMaterial(
            isBoss ? BOSS_HP_COLOR : LEFT_HP_COLOR,
            false,
            true,
        );
        pivot.addChild(fillNode);

        return {
            uid: -1,
            isBoss,
            pivot,
            fillNode,
            fillMr,
            frameNode,
            halfW,
            offsetY,
            lastRatio: -1,
            lastX: NaN,
            lastZ: NaN,
        };
    }

    register(uid: number, faction: Faction, isBoss: boolean, x: number, z: number, hp: number, maxHp: number) {
        this.unregister(uid);
        const pool = isBoss ? this.bossPool : this.normalPool;
        const entry = pool.length > 0 ? pool.pop()! : this.createEntry(isBoss);
        entry.uid = uid;
        entry.lastRatio = -1;
        entry.lastX = x;
        entry.lastZ = z;
        entry.pivot.active = true;
        entry.pivot.setPosition(x, entry.offsetY, z);
        entry.fillMr.material = SharedRenderResources.getUnlitMaterial(
            isBoss ? BOSS_HP_COLOR : faction === 'left' ? LEFT_HP_COLOR : RIGHT_HP_COLOR,
            false,
            true,
        );
        this.activeMap.set(uid, entry);
        this.updateHp(uid, hp, maxHp);
    }

    updateHp(uid: number, hp: number, maxHp: number) {
        const entry = this.activeMap.get(uid);
        if (!entry) return;
        if (hp <= 0) {
            entry.pivot.active = false;
            return;
        }
        const ratio = Math.max(0.001, Math.min(1, hp / maxHp));
        if (Math.abs(ratio - entry.lastRatio) < 0.002) return;
        entry.lastRatio = ratio;
        entry.fillNode.setScale(ratio, 1, 1);
        entry.fillNode.setPosition((ratio - 1) * entry.halfW, 0, 0);
    }

    syncPosition(uid: number, x: number, z: number) {
        const entry = this.activeMap.get(uid);
        if (!entry || !entry.pivot.active) return;
        if (Math.abs(x - entry.lastX) < 0.005 && Math.abs(z - entry.lastZ) < 0.005) return;
        entry.lastX = x;
        entry.lastZ = z;
        entry.pivot.setPosition(x, entry.offsetY, z);
    }

    unregister(uid: number) {
        const entry = this.activeMap.get(uid);
        if (!entry) return;
        this.activeMap.delete(uid);
        entry.uid = -1;
        entry.pivot.active = false;
        const pool = entry.isBoss ? this.bossPool : this.normalPool;
        pool.push(entry);
    }

    clearAll() {
        this.activeMap.forEach((entry) => {
            entry.uid = -1;
            entry.pivot.active = false;
            const pool = entry.isBoss ? this.bossPool : this.normalPool;
            pool.push(entry);
        });
        this.activeMap.clear();
    }
}
