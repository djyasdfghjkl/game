import { Color, Material, MeshRenderer, Node, Vec3 } from 'cc';
import { MetaModifiers } from './MetaProgression';
import { SharedRenderResources } from './SharedRenderResources';
import { BATTLE_RULES, Faction } from './UnitConfig';

export interface BaseBuilding {
    faction: Faction;
    node: Node;
    x: number;
    radius: number;
    maxHp: number;
    hp: number;
    hpFillNode: Node;
}

export class BuildingSystem {
    private bases: Record<Faction, BaseBuilding> = {} as Record<Faction, BaseBuilding>;

    init(parent: Node) {
        this.bases.left = this.createBase(parent, 'left', -BATTLE_RULES.battlefieldHalfWidth, new Color(55, 165, 95, 255));
        this.bases.right = this.createBase(parent, 'right', BATTLE_RULES.battlefieldHalfWidth, new Color(195, 65, 55, 255));
    }

    private makeMat(color: Color, unlit = false): Material {
        return SharedRenderResources.getUnlitMaterial(color, false, true);
    }

    private createBase(parent: Node, faction: Faction, x: number, bannerColor: Color): BaseBuilding {
        const root = new Node(`Base_${faction}`);
        root.setPosition(x, 0, 0);
        parent.addChild(root);

        const frontDir = faction === 'left' ? 1 : -1;
        const stoneDark = new Color(92, 86, 80, 255);
        const stoneMid = new Color(122, 114, 104, 255);
        const woodDark = new Color(102, 68, 42, 255);
        const roofColor = faction === 'left' ? new Color(42, 128, 86, 255) : new Color(168, 48, 44, 255);

        const addBox = (name: string, w: number, h: number, l: number, pos: Vec3, col: Color) => {
            const n = new Node(name);
            const mr = n.addComponent(MeshRenderer);
            mr.mesh = SharedRenderResources.getBoxMesh(w, h, l);
            mr.material = this.makeMat(col);
            n.setPosition(pos);
            root.addChild(n);
            return n;
        };

        // Stone foundation plinth
        addBox('Foundation', 3.4, 0.7, 5.2, new Vec3(0, 0.35, 0), stoneDark);
        // Main fortress keep
        addBox('KeepBody', 2.8, 3.1, 4.4, new Vec3(0, 2.2, 0), stoneMid);
        // Reinforced timber gatehouse frame & dark gate
        addBox('GateFrame', 0.45, 2.1, 2.0, new Vec3(frontDir * 1.42, 1.35, 0), woodDark);
        addBox('GateDoor', 0.52, 1.75, 1.45, new Vec3(frontDir * 1.44, 1.15, 0), new Color(46, 32, 24, 255));

        // Two front corner watchtowers with pointed roofs
        for (const tz of [-2.1, 2.1]) {
            addBox(`Tower_${tz}`, 1.25, 4.2, 1.25, new Vec3(frontDir * 0.75, 2.1, tz), stoneDark);
            const spire = new Node(`Spire_${tz}`);
            const smr = spire.addComponent(MeshRenderer);
            smr.mesh = SharedRenderResources.getConeMesh(0.95, 1.6, 6);
            smr.material = this.makeMat(roofColor);
            spire.setPosition(frontDir * 0.75, 4.9, tz);
            root.addChild(spire);
        }

        // Upper battlements & flagpole
        addBox('RoofDeck', 3.1, 0.45, 4.6, new Vec3(0, 3.95, 0), woodDark);
        for (const bz of [-1.8, -0.6, 0.6, 1.8]) {
            addBox(`Merlon_${bz}`, 0.45, 0.48, 0.6, new Vec3(frontDir * 1.32, 4.4, bz), stoneMid);
        }
        addBox('FlagPole', 0.14, 2.2, 0.14, new Vec3(0, 5.2, 0), woodDark);
        addBox('FlagCloth', 1.35, 0.8, 0.1, new Vec3(frontDir * 0.68, 5.85, 0), bannerColor);

        // Faction shield emblem above gate
        addBox('Banner', 0.25, 1.1, 1.0, new Vec3(frontDir * 1.5, 3.05, 0), bannerColor);

        // World-space HP bar above fortress
        const hpBg = addBox('BaseHpBg', 3.6, 0.3, 0.12, new Vec3(0, 6.7, 0), new Color(22, 24, 28, 255));
        hpBg.setRotationFromEuler(0, 0, 0);
        const hpFill = addBox('BaseHpFill', 3.48, 0.22, 0.14, new Vec3(0, 6.7, 0), bannerColor);

        return {
            faction,
            node: root,
            x,
            radius: 1.7,
            maxHp: BATTLE_RULES.baseMaxHp,
            hp: BATTLE_RULES.baseMaxHp,
            hpFillNode: hpFill,
        };
    }

    reset() {
        for (const f of ['left', 'right'] as Faction[]) {
            const b = this.bases[f];
            if (!b) continue;
            b.hp = b.maxHp;
            this.refreshHpBar(b);
        }
    }

    applyMetaModifiers(modifiers: MetaModifiers) {
        const nextMaxHp = Math.round(BATTLE_RULES.baseMaxHp * modifiers.baseHpMultiplier);
        for (const faction of ['left', 'right'] as Faction[]) {
            const b = this.bases[faction];
            if (!b) continue;
            const delta = nextMaxHp - b.maxHp;
            b.maxHp = nextMaxHp;
            b.hp = Math.max(1, Math.min(b.maxHp, b.hp + Math.max(0, delta)));
            this.refreshHpBar(b);
        }
    }

    getBase(faction: Faction): BaseBuilding {
        return this.bases[faction];
    }

    getEnemyBase(faction: Faction): BaseBuilding {
        return faction === 'left' ? this.bases.right : this.bases.left;
    }

    applyDamage(faction: Faction, amount: number): number {
        const b = this.bases[faction];
        if (!b || b.hp <= 0) return 0;
        const dmg = Math.max(1, Math.round(amount));
        b.hp = Math.max(0, b.hp - dmg);
        this.refreshHpBar(b);
        return dmg;
    }

    getHpPercent(faction: Faction): number {
        const b = this.bases[faction];
        return b ? b.hp / b.maxHp : 0;
    }

    getBaseWorldPos(faction: Faction): Vec3 {
        const b = this.bases[faction];
        return new Vec3(b.x, 1.4, 0);
    }

    private refreshHpBar(b: BaseBuilding) {
        const ratio = Math.max(0.001, b.hp / b.maxHp);
        b.hpFillNode.setScale(ratio, 1, 1);
        b.hpFillNode.setPosition((ratio - 1) * 1.74, 6.7, 0);
    }
}
