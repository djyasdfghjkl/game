import { _decorator, Component, resources, instantiate, Prefab, Animation, AnimationClip, Node } from 'cc';
const { ccclass, property } = _decorator;

enum SpearmanState { Idle, Walk, Run, Attack, HeavyAttack, Hit, Death }

@ccclass('GoblinSpearmanController')
export class GoblinSpearmanController extends Component {
    @property
    demoLoop = true;

    private modelNode: Node | null = null;
    private anim: Animation | null = null;
    private state = SpearmanState.Idle;
    private stateTimer = 0;

    onLoad() {
        this.loadModel();
    }

    private loadModel() {
        resources.load('models/goblin_spearman/goblin_spearman', Prefab, (err, prefab) => {
            if (err || !prefab) {
                console.warn('[GoblinSpearmanController] load model failed:', err);
                return;
            }
            const node = instantiate(prefab);
            node.name = 'GoblinSpearmanModel';
            this.modelNode = node;
            this.node.addChild(node);

            this.anim = node.getComponent(Animation) || node.getComponentInChildren(Animation);
            if (this.anim) {
                this.state = SpearmanState.Death;
                this.playIdle();
                console.log('[GoblinSpearmanController] ready, clips:', this.anim.clips.map(c => c.name));
            }
        });
    }

    playIdle()        { this.setState(SpearmanState.Idle); }
    playWalk()        { this.setState(SpearmanState.Walk); }
    playRun()         { this.setState(SpearmanState.Run); }
    playAttack()      { this.setState(SpearmanState.Attack); }
    playHeavyAttack() { this.setState(SpearmanState.HeavyAttack); }
    playHit()         { this.setState(SpearmanState.Hit); }
    playDeath()       { this.setState(SpearmanState.Death); }

    private setState(s: SpearmanState) {
        if (this.state === s) return;
        this.state = s;
        this.stateTimer = 0;
        const anim = this.anim;
        if (!anim) return;
        const name = SpearmanState[s];
        const st = anim.getState(name);
        if (st) {
            st.wrapMode = (s === SpearmanState.Idle || s === SpearmanState.Walk || s === SpearmanState.Run)
                ? AnimationClip.WrapMode.Loop
                : AnimationClip.WrapMode.Normal;
            anim.play(name);
        } else {
            console.warn('[GoblinSpearmanController] clip not found:', name, anim.clips.map(c => c.name));
        }
    }

    update(dt: number) {
        if (!this.demoLoop || !this.anim) return;
        this.stateTimer += dt;

        switch (this.state) {
            case SpearmanState.Idle:
                if (this.stateTimer > 2.0) this.playWalk();
                break;
            case SpearmanState.Walk:
                if (this.stateTimer > 1.8) this.playRun();
                break;
            case SpearmanState.Run:
                if (this.stateTimer > 1.6) this.playAttack();
                break;
            case SpearmanState.Attack:
                if (this.stateTimer > 1.4) this.playHeavyAttack();
                break;
            case SpearmanState.HeavyAttack:
                if (this.stateTimer > 1.6) this.playHit();
                break;
            case SpearmanState.Hit:
                if (this.stateTimer > 1.0) this.playDeath();
                break;
            case SpearmanState.Death:
                if (this.stateTimer > 2.0) this.playIdle();
                break;
        }
    }
}
