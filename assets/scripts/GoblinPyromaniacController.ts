import {
    _decorator, Component, resources, instantiate, Prefab, Animation,
    AnimationClip, Node, Vec3, MeshRenderer, Material, Color, utils, primitives
} from 'cc';
const { ccclass, property } = _decorator;

enum PyromaniacState { Idle, Walk, Run, Prepare, Throw, Hit, Death }

interface FlyingBomb {
    node: Node;
    velocity: Vec3;
    life: number;
}

interface PuffVfx {
    node: Node;
    velocity: Vec3;
    age: number;
    maxAge: number;
    startScale: number;
    endScale: number;
}

@ccclass('GoblinPyromaniacController')
export class GoblinPyromaniacController extends Component {
    @property
    demoLoop = true;

    @property
    throwSpeed = 6.2;

    @property
    throwUpward = 3.8;

    @property
    gravity = 11.5;

    private modelNode: Node | null = null;
    private anim: Animation | null = null;
    private bombPrefab: Prefab | null = null;

    private torchFlameSocket: Node | null = null;
    private tankSmokeSocket: Node | null = null;
    private bombHandSocket: Node | null = null;
    private beltBombs: Node[] = [];

    private torchFlameNode: Node | null = null;
    private state = PyromaniacState.Idle;
    private stateTimer = 0;
    private throwReleased = false;
    private smokeTimer = 0;
    private flameTime = 0;

    private flyingBombs: FlyingBomb[] = [];
    private puffs: PuffVfx[] = [];
    private sphereMesh: any = null;

    onLoad() {
        this.sphereMesh = utils.createMesh(primitives.sphere(0.06, { segments: 8 }));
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

    private makeVfxNode(name: string, color: Color, scale: number): Node {
        const n = new Node(name);
        const mr = n.addComponent(MeshRenderer);
        mr.mesh = this.sphereMesh;
        const mat = new Material();
        mat.initialize({ effectName: 'builtin-unlit' });
        mat.setProperty('mainColor', color);
        mr.setMaterial(mat, 0);
        n.setScale(scale, scale, scale);
        return n;
    }

    private loadAssets() {
        resources.load('models/goblin_pyromaniac/goblin_pyromaniac', Prefab, (err, prefab) => {
            if (err || !prefab) {
                console.warn('[GoblinPyromaniacController] load model failed:', err);
                return;
            }
            const node = instantiate(prefab);
            node.name = 'GoblinPyromaniacModel';
            this.modelNode = node;
            this.node.addChild(node);

            this.torchFlameSocket = this.findNode(node, 'TorchFlameSocket');
            this.tankSmokeSocket = this.findNode(node, 'TankSmokeSocket');
            this.bombHandSocket = this.findNode(node, 'BombHandSocket');

            this.beltBombs = [];
            for (let i = 0; i < 4; i++) {
                const bb = this.findNode(node, `BeltBomb_${i}`);
                if (bb) this.beltBombs.push(bb);
            }

            // Independent torch flame VFX attached to TorchFlameSocket
            if (this.torchFlameSocket) {
                const flame = this.makeVfxNode('TorchFlameVFX', new Color(255, 130, 20, 255), 0.9);
                const inner = this.makeVfxNode('TorchFlameCore', new Color(255, 230, 110, 255), 0.55);
                inner.setPosition(0, 0.02, 0);
                flame.addChild(inner);
                this.torchFlameSocket.addChild(flame);
                this.torchFlameNode = flame;
            }

            this.anim = node.getComponent(Animation) || node.getComponentInChildren(Animation);
            if (this.anim) {
                this.state = PyromaniacState.Death;
                this.playIdle();
                console.log('[GoblinPyromaniacController] ready, clips:', this.anim.clips.map(c => c.name));
            }
        });

        resources.load('models/goblin_bomb/goblin_bomb', Prefab, (err, prefab) => {
            if (!err && prefab) {
                this.bombPrefab = prefab;
            }
        });
    }

    playIdle()    { this.setState(PyromaniacState.Idle); }
    playWalk()    { this.setState(PyromaniacState.Walk); }
    playRun()     { this.setState(PyromaniacState.Run); }
    playPrepare() { this.setState(PyromaniacState.Prepare); }
    playThrow()   { this.setState(PyromaniacState.Throw); }
    playHit()     { this.setState(PyromaniacState.Hit); }
    playDeath()   { this.setState(PyromaniacState.Death); }

    private setState(s: PyromaniacState) {
        if (this.state === s) return;
        this.state = s;
        this.stateTimer = 0;
        this.throwReleased = false;
        const anim = this.anim;
        if (!anim) return;
        const name = PyromaniacState[s];
        const st = anim.getState(name);
        if (st) {
            st.wrapMode = (s === PyromaniacState.Idle || s === PyromaniacState.Walk || s === PyromaniacState.Run)
                ? AnimationClip.WrapMode.Loop
                : AnimationClip.WrapMode.Normal;
            anim.play(name);
        } else {
            console.warn('[GoblinPyromaniacController] clip not found:', name, anim.clips.map(c => c.name));
        }
    }

    private spawnThrownBomb() {
        const parent = this.node.parent || this.node;
        const spawnPos = new Vec3();
        if (this.bombHandSocket) {
            this.bombHandSocket.getWorldPosition(spawnPos);
        } else {
            this.node.getWorldPosition(spawnPos);
            spawnPos.y += 0.7;
        }

        let bombNode: Node;
        if (this.bombPrefab) {
            bombNode = instantiate(this.bombPrefab);
        } else {
            bombNode = this.makeVfxNode('ThrownBombFallback', new Color(40, 40, 45, 255), 1.0);
        }
        bombNode.name = 'FlyingGoblinBomb';
        parent.addChild(bombNode);
        bombNode.setWorldPosition(spawnPos);

        const fwd = new Vec3(0, 0, 1);
        Vec3.transformQuat(fwd, fwd, this.node.worldRotation);
        fwd.normalize();
        const vel = new Vec3(fwd.x * this.throwSpeed, this.throwUpward, fwd.z * this.throwSpeed);
        this.flyingBombs.push({ node: bombNode, velocity: vel, life: 2.5 });
    }

    private spawnSmokePuff() {
        if (!this.tankSmokeSocket) return;
        const parent = this.node.parent || this.node;
        const pos = new Vec3();
        this.tankSmokeSocket.getWorldPosition(pos);
        const puff = this.makeVfxNode('TankBlackSmoke', new Color(28, 28, 30, 220), 0.55);
        parent.addChild(puff);
        puff.setWorldPosition(pos);
        this.puffs.push({
            node: puff,
            velocity: new Vec3((Math.random() - 0.5) * 0.22, 0.75 + Math.random() * 0.35, (Math.random() - 0.5) * 0.22),
            age: 0,
            maxAge: 1.15,
            startScale: 0.45,
            endScale: 1.65,
        });
    }

    private spawnExplosionVfx(pos: Vec3) {
        const parent = this.node.parent || this.node;
        // Central AoE fireball
        const core = this.makeVfxNode('BombExplosionCore', new Color(255, 110, 15, 255), 1.2);
        parent.addChild(core);
        core.setWorldPosition(pos);
        this.puffs.push({
            node: core, velocity: new Vec3(0, 0.6, 0), age: 0, maxAge: 0.45, startScale: 1.0, endScale: 5.5,
        });
        // Residual black smoke burst
        for (let i = 0; i < 4; i++) {
            const ang = (i / 4) * Math.PI * 2;
            const sm = this.makeVfxNode('ExplosionSmoke', new Color(35, 30, 28, 230), 0.9);
            parent.addChild(sm);
            sm.setWorldPosition(pos);
            this.puffs.push({
                node: sm,
                velocity: new Vec3(Math.cos(ang) * 0.8, 1.0 + Math.random() * 0.4, Math.sin(ang) * 0.8),
                age: 0, maxAge: 0.85, startScale: 0.8, endScale: 2.6,
            });
        }
    }

    update(dt: number) {
        // 1. Animate independent torch flame flicker
        this.flameTime += dt;
        if (this.torchFlameNode) {
            const flick = 0.85 + Math.sin(this.flameTime * 22.0) * 0.16 + Math.cos(this.flameTime * 37.0) * 0.08;
            this.torchFlameNode.setScale(flick * 0.85, flick * 1.25, flick * 0.85);
        }

        // 2. Occasional black smoke puffs from back fuel tank
        this.smokeTimer += dt;
        if (this.smokeTimer > 0.65 && this.state !== PyromaniacState.Death) {
            this.smokeTimer = 0;
            this.spawnSmokePuff();
        }

        // 3. Update flying bombs & ground explosion AoE
        for (let i = this.flyingBombs.length - 1; i >= 0; i--) {
            const b = this.flyingBombs[i];
            b.life -= dt;
            b.velocity.y -= this.gravity * dt;
            const p = b.node.worldPosition.clone();
            p.x += b.velocity.x * dt;
            p.y += b.velocity.y * dt;
            p.z += b.velocity.z * dt;
            b.node.setWorldPosition(p);
            if (p.y <= 0.08 || b.life <= 0) {
                p.y = 0.08;
                this.spawnExplosionVfx(p);
                b.node.destroy();
                this.flyingBombs.splice(i, 1);
            }
        }

        // 4. Update smoke & explosion puffs
        for (let i = this.puffs.length - 1; i >= 0; i--) {
            const pf = this.puffs[i];
            pf.age += dt;
            if (pf.age >= pf.maxAge) {
                pf.node.destroy();
                this.puffs.splice(i, 1);
                continue;
            }
            const t = pf.age / pf.maxAge;
            const p = pf.node.worldPosition.clone();
            p.x += pf.velocity.x * dt;
            p.y += pf.velocity.y * dt;
            p.z += pf.velocity.z * dt;
            pf.node.setWorldPosition(p);
            const sc = pf.startScale + (pf.endScale - pf.startScale) * t;
            pf.node.setScale(sc, sc, sc);
        }

        if (!this.anim) return;
        this.stateTimer += dt;

        // Release bomb at frame ~30/52 (~1.0s at 30fps) of Throw animation
        if (this.state === PyromaniacState.Throw && !this.throwReleased && this.stateTimer >= 0.96) {
            this.throwReleased = true;
            this.spawnThrownBomb();
        }

        if (!this.demoLoop) return;
        switch (this.state) {
            case PyromaniacState.Idle:
                if (this.stateTimer > 2.0) this.playWalk();
                break;
            case PyromaniacState.Walk:
                if (this.stateTimer > 1.8) this.playRun();
                break;
            case PyromaniacState.Run:
                if (this.stateTimer > 1.5) this.playPrepare();
                break;
            case PyromaniacState.Prepare:
                if (this.stateTimer > 1.2) this.playThrow();
                break;
            case PyromaniacState.Throw:
                if (this.stateTimer > 2.1) this.playHit();
                break;
            case PyromaniacState.Hit:
                if (this.stateTimer > 1.0) this.playDeath();
                break;
            case PyromaniacState.Death:
                if (this.stateTimer > 2.0) this.playIdle();
                break;
        }
    }
}
