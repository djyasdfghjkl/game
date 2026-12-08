import { Node } from 'cc';

export interface DepthSortable {
    node: Node;
    depthKey: number;
    lastSortedDepth: number;
}

/**
 * Threshold-based Y/Z depth sorting manager.
 * Avoids sorting all nodes every frame by only re-sorting when an item crosses
 * the configured depth threshold or when items are added/removed.
 */
export class DepthSortManager {
    private readonly threshold: number;
    private dirty = false;

    constructor(threshold = 0.25) {
        this.threshold = threshold;
    }

    markDirty() {
        this.dirty = true;
    }

    checkItem(item: DepthSortable) {
        if (Math.abs(item.depthKey - item.lastSortedDepth) >= this.threshold) {
            this.dirty = true;
        }
    }

    applyIfDirty(items: DepthSortable[]) {
        if (!this.dirty || items.length <= 1) {
            this.dirty = false;
            return;
        }
        this.dirty = false;
        items.sort((a, b) => a.depthKey - b.depthKey);
        for (let i = 0; i < items.length; i++) {
            const it = items[i];
            it.lastSortedDepth = it.depthKey;
            if (it.node.isValid) {
                it.node.setSiblingIndex(i);
            }
        }
    }
}
