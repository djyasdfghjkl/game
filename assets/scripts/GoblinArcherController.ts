import { _decorator, Component, resources, instantiate, Prefab, Animation, AnimationClip, Node, Vec3, Quat } from 'cc';
const { ccclass, property } = _decorator;

enum ArcherState { Idle, Walk, Run, DrawAndNock, Shoot, Hit, Death }

export enum ArcherAnimEvent {
    DRAW_ARROW = 'DRAW_ARROW',
    ATTACH_ARROW = 'ATTACH_ARROW',
    RELEASE_ARROW = 'RELEASE_ARROW',
    RESET = 'RESET',
}

interface ActiveArrow {
    node: Node;
    velocity: Vec3;
    life: number;
}

@ccclass('GoblinArcherController')
export class GoblinArcherController extends Component {
    @property
    maxArrows = 8;

    @property
    arrowSpeed = 12.0;

    @property
    arrowLifetime = 1.6;

    @property
    demoLoop = true;

    private modelNode: Node | null = null;
    private anim: Animation | null = null;
    private arrowPrefab: Prefab | null = null;

    private bowArrowSocket: Node | null = null;
    private drawnArrowMesh: Node | null = null;
    private quiverArrows: Node[] = [];
    private remainingArrows = 8;

    private state = ArcherState.Idle;
    private stateTimer = 0;
    private firedEvents = new Set<ArcherAnimEvent>();
    private demoShotCount = 0;
    private flyingArrows: ActiveArrow[] = [];

    onLoad() {
        this.remainingArrows = this.maxArrows;
        this.loadAssets();
    }

    private findNode(root: Node, name: string): Node | null {
        if (root.name === name) return root;
        for (const c of root.children) {
            const f = this.findNode(c, name);
            if (f) return f;
        }
        return null;
    }

    private loadAssets() {
        resources.load('models/goblin_archer/goblin_archer', Prefab, (err, prefab) => {
            if (err || !prefab) {
                console.warn('[GoblinArcherController] load archer failed:', err);
                return;
            }
            const node = instantiate(prefab);
            node.name = 'GoblinArcherModel';
            this.modelNode = node;
            this.node.addChild(node);

            this.bowArrowSocket = this.findNode(node, 'BowArrowSocket');
            this.drawnArrowMesh = this.findNode(node, 'DrawnArrow');
            if (this.drawnArrowMesh) this.drawnArrowMesh.active = false;

            this.quiverArrows = [];
            for (let i = 0; i < 8; i++) {
                const qa = this.findNode(node, `QuiverArrow_${i}`);
                if (qa) this.quiverArrows.push(qa);
            }
            this.syncQuiver();

            this.anim = node.getComponent(Animation) || node.getComponentInChildren(Animation);
            if (this.anim) {
                this.state = ArcherState.Death;
                if (this.demoLoop) {
                    this.playShoot();
                } else {
                    this.playIdle();
                }
                console.log('[GoblinArcherController] ready | clips:', this.anim.clips.map(c => c.name));
            }
        });

        resources.load('models/goblin_arrow/goblin_arrow', Prefab, (err, prefab) => {
            if (!err && prefab) {
                this.arrowPrefab = prefab;
            }
        });
    }

    private syncQuiver() {
        for (let i = 0; i < this.quiverArrows.length; i++) {
            this.quiverArrows[i].active = i < this.remainingArrows;
        }
    }

    reloadQuiver() {
        this.remainingArrows = this.maxArrows;
        this.syncQuiver();
    }

    getRemainingArrows(): number {
        return this.remainingArrows;
    }

    public onAnimEvent(ev: ArcherAnimEvent) {
        if (this.firedEvents.has(ev)) return;
        this.firedEvents.add(ev);

        switch (ev) {
            case ArcherAnimEvent.DRAW_ARROW:
                // Frame 10: Hand reaches quiver mouth -> consume 1 quiver arrow & reveal DrawnArrow
                if (this.remainingArrows > 0) {
                    this.remainingArrows--;
                    this.syncQuiver();
                    if (this.drawnArrowMesh) this.drawnArrowMesh.active = true;
                }
                break;

            case ArcherAnimEvent.ATTACH_ARROW:
                // Frame 36: Arrow nock seated on BowArrowSocket (already animated continuously by DrawnArrowBone)
                break;

            case ArcherAnimEvent.RELEASE_ARROW:
                // Frame 53: Hide rigged DrawnArrow & launch independent goblin_arrow from BowArrowSocket world pos
                if (this.drawnArrowMesh) this.drawnArrowMesh.active = false;
                this.spawnFlyingArrow();
                break;

            case ArcherAnimEvent.RESET:
                // Frame 66: Complete cycle
                if (this.drawnArrowMesh) this.drawnArrowMesh.active = false;
                if (!this.demoLoop) {
                    this.playIdle();
                    return;
                }
                this.demoShotCount++;
                if (this.demoShotCount < 5 && this.remainingArrows > 0) {
                    this.playShoot();
                } else {
                    this.demoShotCount = 0;
                    if (this.remainingArrows <= 0) this.reloadQuiver();
                    this.playIdle();
                }
                break;
        }
    }

    private spawnFlyingArrow() {
        if (!this.arrowPrefab || !this.node.parent) return;
        const arrow = instantiate(this.arrowPrefab);
        // Exact launch position from BowArrowSocket (never character root/feet!)
        const launchPos = this.bowArrowSocket
            ? this.bowArrowSocket.worldPosition.clone()
            : this.node.worldPosition.clone().add3f(0, 0.62, 0.39);

        // Character forward direction (+Z in Cocos)
        const forward = new Vec3(0, 0, 1);
        Vec3.transformQuat(forward, forward, this.node.worldRotation);
        forward.normalize();

        // Arrow mesh local +X is tip; rotate -90 deg around Y so local +X aligns with +Z forward!
        const rot = new Quat();
        const alignXtoZ = new Quat();
        Quat.fromEuler(alignXtoZ, 0, -90, 0);
        Quat.multiply(rot, this.node.worldRotation, alignXtoZ);

        this.node.parent.addChild(arrow);
        arrow.setWorldPosition(launchPos);
        arrow.setWorldRotation(rot);

        this.flyingArrows.push({
            node: arrow,
            velocity: forward.multiplyScalar(this.arrowSpeed),
            life: this.arrowLifetime,
        });
    }

    playIdle() { if (this.drawnArrowMesh) this.drawnArrowMesh.active = false; this.setState(ArcherState.Idle); }
    playWalk() { if (this.drawnArrowMesh) this.drawnArrowMesh.active = false; this.setState(ArcherState.Walk); }
    playRun()  { if (this.drawnArrowMesh) this.drawnArrowMesh.active = false; this.setState(ArcherState.Run); }
    playHit()  { if (this.drawnArrowMesh) this.drawnArrowMesh.active = false; this.setState(ArcherState.Hit); }
    playDeath(){ if (this.drawnArrowMesh) this.drawnArrowMesh.active = false; this.setState(ArcherState.Death); }

    playShoot(): boolean {
        if (this.remainingArrows <= 0) {
            console.log('[GoblinArcherController] Quiver empty! Call reloadQuiver().');
            return false;
        }
        this.firedEvents.clear();
        if (this.drawnArrowMesh) this.drawnArrowMesh.active = false;
        this.setState(ArcherState.Shoot);
        return true;
    }

    private setState(s: ArcherState) {
        if (this.state === s && s !== ArcherState.Shoot) return;
        this.state = s;
        this.stateTimer = 0;
        const anim = this.anim;
        if (!anim) return;
        const name = ArcherState[s];
        const st = anim.getState(name);
        if (st) {
            st.wrapMode = (s === ArcherState.Idle || s === ArcherState.Walk || s === ArcherState.Run)
                ? AnimationClip.WrapMode.Loop
                : AnimationClip.WrapMode.Normal;
            anim.play(name);
        }
    }

    update(dt: number) {
        for (let i = this.flyingArrows.length - 1; i >= 0; i--) {
            const a = this.flyingArrows[i];
            if (!a.node.isValid) {
                this.flyingArrows.splice(i, 1);
                continue;
            }
            const p = a.node.worldPosition;
            a.node.setWorldPosition(p.x + a.velocity.x * dt, p.y + a.velocity.y * dt, p.z + a.velocity.z * dt);
            a.life -= dt;
            if (a.life <= 0) {
                a.node.destroy();
                this.flyingArrows.splice(i, 1);
            }
        }

        if (!this.anim) return;

        // Shoot clip: 66 frames @ 30fps (2.20s)
        if (this.state === ArcherState.Shoot) {
            this.stateTimer += dt;
            if (this.stateTimer >= 10 / 30) this.onAnimEvent(ArcherAnimEvent.DRAW_ARROW);
            if (this.stateTimer >= 36 / 30) this.onAnimEvent(ArcherAnimEvent.ATTACH_ARROW);
            if (this.stateTimer >= 53 / 30) this.onAnimEvent(ArcherAnimEvent.RELEASE_ARROW);
            if (this.stateTimer >= 66 / 30) this.onAnimEvent(ArcherAnimEvent.RESET);
            return;
        }

        if (!this.demoLoop) return;
        this.stateTimer += dt;
        switch (this.state) {
            case ArcherState.Idle:
                if (this.stateTimer > 1.8) this.playWalk();
                break;
            case ArcherState.Walk:
                if (this.stateTimer > 1.6) this.playRun();
                break;
            case ArcherState.Run:
                if (this.stateTimer > 1.5) this.playShoot();
                break;
            case ArcherState.Hit:
                if (this.stateTimer > 1.0) this.playDeath();
                break;
            case ArcherState.Death:
                if (this.stateTimer > 2.0) this.playIdle();
                break;
        }
    }
}
