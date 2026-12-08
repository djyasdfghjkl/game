import { _decorator, Component, resources, instantiate, Prefab, Animation, AnimationClip, Node, Vec3 } from 'cc';
const { ccclass, property } = _decorator;

enum ScrapTyrantState { Idle, Walk, Run, Attack, SpecialAttack, Hit, Death }

@ccclass('GoblinScrapTyrantController')
export class GoblinScrapTyrantController extends Component {
    @property
    demoLoop = true;

    private modelNode: Node | null = null;
    private anim: Animation | null = null;
    private state = ScrapTyrantState.Idle;
    private stateTimer = 0;

    onLoad() {
        this.loadModel();
        this.frameShowcaseCamera();
    }

    private frameShowcaseCamera() {
        const scene = this.node.scene;
        if (!scene) return;
        const camNode = scene.getChildByName('Main Camera') || scene.getChildByName('Camera');
        if (!camNode) return;
        const center = this.node.worldPosition;
        // Pull camera back & up so the 3.2m Scrap Tyrant + all 4 flanking goblins are 100% visible
        camNode.setWorldPosition(center.x, center.y + 2.6, center.z + 8.8);
        camNode.lookAt(new Vec3(center.x, center.y + 1.55, center.z));
    }

    private loadModel() {
        resources.load('models/goblin_scrap_tyrant/goblin_scrap_tyrant', Prefab, (err, prefab) => {
            if (err || !prefab) {
                console.warn('[GoblinScrapTyrantController] load model failed:', err);
                return;
            }
            const node = instantiate(prefab);
            node.name = 'GoblinScrapTyrantModel';
            this.modelNode = node;
            this.node.addChild(node);

            this.anim = node.getComponent(Animation) || node.getComponentInChildren(Animation);
            if (this.anim) {
                this.state = ScrapTyrantState.Death; // force initial Idle play
                this.playIdle();
                console.log('[GoblinScrapTyrantController] ready, clips:', this.anim.clips.map(c => c.name));
            }
        });
    }

    playIdle()          { this.setState(ScrapTyrantState.Idle); }
    playWalk()          { this.setState(ScrapTyrantState.Walk); }
    playRun()           { this.setState(ScrapTyrantState.Run); }
    playAttack()        { this.setState(ScrapTyrantState.Attack); }
    playSpecialAttack() { this.setState(ScrapTyrantState.SpecialAttack); }
    playHit()           { this.setState(ScrapTyrantState.Hit); }
    playDeath()         { this.setState(ScrapTyrantState.Death); }

    private setState(s: ScrapTyrantState) {
        if (this.state === s) return;
        this.state = s;
        this.stateTimer = 0;
        const anim = this.anim;
        if (!anim) return;
        const name = ScrapTyrantState[s];
        const st = anim.getState(name);
        if (st) {
            st.wrapMode = (s === ScrapTyrantState.Idle || s === ScrapTyrantState.Walk || s === ScrapTyrantState.Run)
                ? AnimationClip.WrapMode.Loop
                : AnimationClip.WrapMode.Normal;
            anim.play(name);
        } else {
            console.warn('[GoblinScrapTyrantController] clip not found:', name, anim.clips.map(c => c.name));
        }
    }

    update(dt: number) {
        if (!this.demoLoop || !this.anim) return;
        this.stateTimer += dt;

        switch (this.state) {
            case ScrapTyrantState.Idle:
                if (this.stateTimer > 2.4) this.playWalk();
                break;
            case ScrapTyrantState.Walk:
                if (this.stateTimer > 2.0) this.playRun();
                break;
            case ScrapTyrantState.Run:
                if (this.stateTimer > 1.8) this.playAttack();
                break;
            case ScrapTyrantState.Attack:
                if (this.stateTimer > 1.8) this.playSpecialAttack();
                break;
            case ScrapTyrantState.SpecialAttack:
                if (this.stateTimer > 1.8) this.playHit();
                break;
            case ScrapTyrantState.Hit:
                if (this.stateTimer > 1.0) this.playDeath();
                break;
            case ScrapTyrantState.Death:
                if (this.stateTimer > 2.2) this.playIdle();
                break;
        }
    }
}
