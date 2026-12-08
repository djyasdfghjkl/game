import { Color, MeshRenderer, Node } from 'cc';
import { SharedRenderResources } from './SharedRenderResources';
import { Faction } from './UnitConfig';

const LEFT_RING_COLOR = new Color(55, 235, 118, 255);
const RIGHT_RING_COLOR = new Color(242, 68, 68, 255);
const SHADOW_COLOR = new Color(36, 30, 24, 255);

interface IndicatorEntry {
    uid: number;
    shadowNode: Node;
    ringNode: Node | null;
    ringMr: MeshRenderer | null;
    lastX: number;
    lastZ: number;
}

/**
 * Centralized, pooled, GPU-instanced unit ground shadow & faction indicator manager.
 * Removes solid red/green foot rings from regular units by default, showing faction rings
 * only when needed (e.g. Boss units), while keeping a lightweight instanced shadow disc.
 */
export class UnitIndicatorManager {
    private root: Node;
    private activeMap: Map<number, IndicatorEntry> = new Map();
    private pool: IndicatorEntry[] = [];
    private ringPool: Node[] = [];

    constructor(worldRoot: Node) {
        this.root = new Node('UnitIndicatorLayer');
        worldRoot.addChild(this.root);
    }

    private acquireShadow(): Node {
        const n = new Node('UnitShadow');
        const mr = n.addComponent(MeshRenderer);
        mr.mesh = SharedRenderResources.getCylinderMesh(1.0, 0.02, 10);
        mr.material = SharedRenderResources.getUnlitMaterial(SHADOW_COLOR, false, true);
        this.root.addChild(n);
        return n;
    }

    private acquireRing(faction: Faction, radius: number): { node: Node; mr: MeshRenderer } {
        let node = this.ringPool.pop();
        let mr: MeshRenderer;
        if (!node) {
            node = new Node('BossFactionRing');
            mr = node.addComponent(MeshRenderer);
            mr.mesh = SharedRenderResources.getTorusMesh(1.0, 0.035, 6, 14);
            this.root.addChild(node);
        } else {
            mr = node.getComponent(MeshRenderer)!;
            node.active = true;
        }
        mr.material = SharedRenderResources.getUnlitMaterial(
            faction === 'left' ? LEFT_RING_COLOR : RIGHT_RING_COLOR,
            false,
            true,
        );
        node.setScale(radius, 1, radius);
        return { node, mr };
    }

    register(uid: number, faction: Faction, radius: number, showRing: boolean, x: number, z: number) {
        this.unregister(uid);
        let entry = this.pool.pop();
        if (!entry) {
            entry = {
                uid,
                shadowNode: this.acquireShadow(),
                ringNode: null,
                ringMr: null,
                lastX: NaN,
                lastZ: NaN,
            };
        }
        entry.uid = uid;
        entry.lastX = x;
        entry.lastZ = z;
        entry.shadowNode.active = true;
        entry.shadowNode.setScale(radius, 1, radius);
        entry.shadowNode.setPosition(x, 0.015, z);

        if (showRing) {
            const ring = this.acquireRing(faction, radius * 0.9);
            entry.ringNode = ring.node;
            entry.ringMr = ring.mr;
            entry.ringNode.setPosition(x, 0.04, z);
        } else {
            entry.ringNode = null;
            entry.ringMr = null;
        }

        this.activeMap.set(uid, entry);
    }

    syncPosition(uid: number, x: number, z: number) {
        const entry = this.activeMap.get(uid);
        if (!entry) return;
        if (Math.abs(x - entry.lastX) < 0.005 && Math.abs(z - entry.lastZ) < 0.005) return;
        entry.lastX = x;
        entry.lastZ = z;
        entry.shadowNode.setPosition(x, 0.015, z);
        if (entry.ringNode) {
            entry.ringNode.setPosition(x, 0.04, z);
        }
    }

    unregister(uid: number) {
        const entry = this.activeMap.get(uid);
        if (!entry) return;
        this.activeMap.delete(uid);
        entry.uid = -1;
        entry.shadowNode.active = false;
        if (entry.ringNode) {
            entry.ringNode.active = false;
            this.ringPool.push(entry.ringNode);
            entry.ringNode = null;
            entry.ringMr = null;
        }
        this.pool.push(entry);
    }

    clearAll() {
        this.activeMap.forEach((entry) => {
            entry.uid = -1;
            entry.shadowNode.active = false;
            if (entry.ringNode) {
                entry.ringNode.active = false;
                this.ringPool.push(entry.ringNode);
                entry.ringNode = null;
                entry.ringMr = null;
            }
            this.pool.push(entry);
        });
        this.activeMap.clear();
    }
}
