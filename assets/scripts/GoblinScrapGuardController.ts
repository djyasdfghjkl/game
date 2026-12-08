import { _decorator, Component, resources, instantiate, Prefab, Animation, AnimationClip, Node } from 'cc';
const { ccclass, property } = _decorator;

enum ScrapGuardState { Idle, Walk, Run, Defend, Attack, Hit, Death }

@ccclass('GoblinScrapGuardController')
export class GoblinScrapGuardController extends Component {
    @property
    demoLoop = true;

    private modelNode: Node | null = null;
    private anim: Animation | null = null;
    private state = ScrapGuardState.Idle;
    private stateTimer = 0;

    onLoad() {
        this.loadModel();
    }

    private loadModel() {
        resources.load('models/goblin_scrap_guard/goblin_scrap_guard', Prefab, (err, prefab) => {
            if (err || !prefab) {
                console.warn('[GoblinScrapGuardController] load model failed:', err);
                return;
            }
            const node = instantiate(prefab);
            node.name = 'GoblinScrapGuardModel';
            this.modelNode = node;
            this.node.addChild(node);

            this.anim = node.getComponent(Animation) || node.getComponentInChildren(Animation);
            if (this.anim) {
                this.state = ScrapGuardState.Death; // force initial Idle play
                this.playIdle();
                console.log('[GoblinScrapGuardController] ready, clips:', this.anim.clips.map(c => c.name));
            }
        });
    }

    playIdle()   { this.setState(ScrapGuardState.Idle); }
    playWalk()   { this.setState(ScrapGuardState.Walk); }
    playRun()    { this.setState(ScrapGuardState.Run); }
    playDefend() { this.setState(ScrapGuardState.Defend); }
    playAttack() { this.setState(ScrapGuardState.Attack); }
    playHit()    { this.setState(ScrapGuardState.Hit); }
    playDeath()  { this.setState(ScrapGuardState.Death); }

    private setState(s: ScrapGuardState) {
        if (this.state === s) return;
        this.state = s;
        this.stateTimer = 0;
        const anim = this.anim;
        if (!anim) return;
        const name = ScrapGuardState[s];
        const st = anim.getState(name);
        if (st) {
            st.wrapMode = (s === ScrapGuardState.Idle || s === ScrapGuardState.Walk || s === ScrapGuardState.Run)
                ? AnimationClip.WrapMode.Loop
                : AnimationClip.WrapMode.Normal;
            anim.play(name);
        } else {
            console.warn('[GoblinScrapGuardController] clip not found:', name, anim.clips.map(c => c.name));
        }
    }

    update(dt: number) {
        if (!this.demoLoop || !this.anim) return;
        this.stateTimer += dt;

        switch (this.state) {
            case ScrapGuardState.Idle:
                if (this.stateTimer > 2.0) this.playWalk();
                break;
            case ScrapGuardState.Walk:
                if (this.stateTimer > 1.8) this.playRun();
                break;
            case ScrapGuardState.Run:
                if (this.stateTimer > 1.6) this.playDefend();
                break;
            case ScrapGuardState.Defend:
                if (this.stateTimer > 1.5) this.playAttack();
                break;
            case ScrapGuardState.Attack:
                if (this.stateTimer > 1.4) this.playHit();
                break;
            case ScrapGuardState.Hit:
                if (this.stateTimer > 1.0) this.playDeath();
                break;
            case ScrapGuardState.Death:
                if (this.stateTimer > 2.0) this.playIdle();
                break;
        }
    }
}
