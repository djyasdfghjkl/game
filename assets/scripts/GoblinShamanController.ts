import {
    _decorator, Component, resources, instantiate, Prefab, Animation, AnimationClip,
    Node, MeshRenderer, primitives, utils, Material, Color, Vec3, tween
} from 'cc';
const { ccclass, property } = _decorator;

enum ShamanState { Idle, Walk, Run, Attack, Heal, Buff, Hit, Death }

@ccclass('GoblinShamanController')
export class GoblinShamanController extends Component {
    @property
    demoLoop = true;

    private modelNode: Node | null = null;
    private anim: Animation | null = null;
    private state = ShamanState.Idle;
    private stateTimer = 0;
    private vfxTriggered = false;

    onLoad() {
        this.loadModel();
    }

    private loadModel() {
        resources.load('models/goblin_shaman/goblin_shaman', Prefab, (err, prefab) => {
            if (err || !prefab) {
                console.warn('[GoblinShamanController] load model failed:', err);
                return;
            }
            const node = instantiate(prefab);
            node.name = 'GoblinShamanModel';
            this.modelNode = node;
            this.node.addChild(node);

            this.anim = node.getComponent(Animation) || node.getComponentInChildren(Animation);
            if (this.anim) {
                this.state = ShamanState.Death;
                this.playIdle();
                console.log('[GoblinShamanController] ready, clips:', this.anim.clips.map(c => c.name));
            }
        });
    }

    playIdle()   { this.setState(ShamanState.Idle); }
    playWalk()   { this.setState(ShamanState.Walk); }
    playRun()    { this.setState(ShamanState.Run); }
    playAttack() { this.setState(ShamanState.Attack); }
    playHeal()   { this.setState(ShamanState.Heal); }
    playBuff()   { this.setState(ShamanState.Buff); }
    playHit()    { this.setState(ShamanState.Hit); }
    playDeath()  { this.setState(ShamanState.Death); }

    private setState(s: ShamanState) {
        if (this.state === s) return;
        this.state = s;
        this.stateTimer = 0;
        this.vfxTriggered = false;
        const anim = this.anim;
        if (!anim) return;
        const name = ShamanState[s];
        const st = anim.getState(name);
        if (st) {
            st.wrapMode = (s === ShamanState.Idle || s === ShamanState.Walk || s === ShamanState.Run)
                ? AnimationClip.WrapMode.Loop
                : AnimationClip.WrapMode.Normal;
            anim.play(name);
        } else {
            console.warn('[GoblinShamanController] clip not found:', name, anim.clips.map(c => c.name));
        }
    }

    // --- Lightweight Mobile VFX (WeChat Minigame friendly) ---
    private makeUnlitMat(color: Color): Material {
        const mat = new Material();
        mat.initialize({ effectName: 'builtin-unlit', states: { blendState: { targets: [{ blend: true }] } } });
        mat.setProperty('mainColor', color);
        return mat;
    }

    /** 1. Heal VFX: Green expanding translucent ring + rising green particles */
    public spawnHealVfx() {
        const ring = new Node('ShamanHealRing');
        const mr = ring.addComponent(MeshRenderer);
        mr.mesh = utils.MeshUtils.createMesh(primitives.torus(0.45, 0.045, { radialSegments: 8, tubularSegments: 20 }));
        mr.material = this.makeUnlitMat(new Color(45, 245, 115, 190));
        ring.setPosition(0, 0.08, 0);
        ring.setRotationFromEuler(90, 0, 0);
        ring.setScale(0.4, 0.4, 0.4);
        this.node.addChild(ring);

        tween(ring)
            .to(0.75, { scale: new Vec3(3.2, 3.2, 3.2), position: new Vec3(0, 0.16, 0) })
            .call(() => ring.destroy())
            .start();

        for (let i = 0; i < 6; i++) {
            const p = new Node(`HealParticle_${i}`);
            const pmr = p.addComponent(MeshRenderer);
            pmr.mesh = utils.MeshUtils.createMesh(primitives.sphere(0.05, { segments: 6 }));
            pmr.material = this.makeUnlitMat(new Color(90, 255, 145, 220));
            const a = (Math.PI * 2 * i) / 6;
            p.setPosition(Math.cos(a) * 0.5, 0.25, Math.sin(a) * 0.5);
            this.node.addChild(p);
            tween(p)
                .to(0.7, { position: new Vec3(Math.cos(a) * 0.9, 1.35, Math.sin(a) * 0.9), scale: new Vec3(0.1, 0.1, 0.1) })
                .call(() => p.destroy())
                .start();
        }
    }

    /** 2. Buff VFX: Purple-green tribal blessing ring rising around caster/allies */
    public spawnBuffVfx() {
        const ring = new Node('ShamanBuffRing');
        const mr = ring.addComponent(MeshRenderer);
        mr.mesh = utils.MeshUtils.createMesh(primitives.torus(0.55, 0.055, { radialSegments: 8, tubularSegments: 20 }));
        mr.material = this.makeUnlitMat(new Color(175, 75, 255, 200));
        ring.setPosition(0, 0.12, 0);
        ring.setRotationFromEuler(90, 0, 0);
        this.node.addChild(ring);

        tween(ring)
            .to(0.65, { position: new Vec3(0, 1.15, 0), scale: new Vec3(1.8, 1.8, 1.8) })
            .call(() => ring.destroy())
            .start();
    }

    /** 3. Toxic Mushroom Bolt VFX: Purple-green spore bolt + brief poison mist on impact */
    public spawnToxicBoltVfx() {
        const bolt = new Node('ShamanToxicBolt');
        const mr = bolt.addComponent(MeshRenderer);
        mr.mesh = utils.MeshUtils.createMesh(primitives.sphere(0.09, { segments: 8 }));
        mr.material = this.makeUnlitMat(new Color(145, 55, 240, 240));
        bolt.setPosition(-0.24, 1.25, 0.25);
        this.node.addChild(bolt);

        tween(bolt)
            .to(0.45, { position: new Vec3(-0.24, 0.65, 2.8) })
            .call(() => {
                const mist = new Node('ShamanPoisonMist');
                const mmr = mist.addComponent(MeshRenderer);
                mmr.mesh = utils.MeshUtils.createMesh(primitives.sphere(0.28, { segments: 8 }));
                mmr.material = this.makeUnlitMat(new Color(80, 225, 105, 160));
                mist.setPosition(bolt.position);
                this.node.addChild(mist);
                bolt.destroy();
                tween(mist)
                    .to(0.45, { scale: new Vec3(2.2, 1.4, 2.2) })
                    .call(() => mist.destroy())
                    .start();
            })
            .start();
    }

    update(dt: number) {
        if (!this.demoLoop || !this.anim) return;
        this.stateTimer += dt;

        if (!this.vfxTriggered && this.stateTimer > 0.45) {
            if (this.state === ShamanState.Attack) { this.vfxTriggered = true; this.spawnToxicBoltVfx(); }
            else if (this.state === ShamanState.Heal) { this.vfxTriggered = true; this.spawnHealVfx(); }
            else if (this.state === ShamanState.Buff) { this.vfxTriggered = true; this.spawnBuffVfx(); }
        }

        switch (this.state) {
            case ShamanState.Idle:
                if (this.stateTimer > 2.0) this.playWalk();
                break;
            case ShamanState.Walk:
                if (this.stateTimer > 1.8) this.playRun();
                break;
            case ShamanState.Run:
                if (this.stateTimer > 1.6) this.playAttack();
                break;
            case ShamanState.Attack:
                if (this.stateTimer > 1.4) this.playHeal();
                break;
            case ShamanState.Heal:
                if (this.stateTimer > 1.6) this.playBuff();
                break;
            case ShamanState.Buff:
                if (this.stateTimer > 1.5) this.playHit();
                break;
            case ShamanState.Hit:
                if (this.stateTimer > 1.0) this.playDeath();
                break;
            case ShamanState.Death:
                if (this.stateTimer > 2.0) this.playIdle();
                break;
        }
    }
}
