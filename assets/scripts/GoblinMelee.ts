import { _decorator, Component, resources, instantiate, Prefab, Animation, AnimationClip, Node } from 'cc';
import { GoblinArcherController } from './GoblinArcherController';
import { GoblinScrapGuardController } from './GoblinScrapGuardController';
import { GoblinPyromaniacController } from './GoblinPyromaniacController';
import { GoblinScrapTyrantController } from './GoblinScrapTyrantController';
import { GoblinSpearmanController } from './GoblinSpearmanController';
import { GoblinShamanController } from './GoblinShamanController';
import { BattleManager } from './game/BattleManager';
const { ccclass, property } = _decorator;

enum GoblinState { Idle, Walk, Run, Attack, Hit, Death }

@ccclass('GoblinMelee')
export class GoblinMelee extends Component {
    @property
    moveSpeed = 2.2;

    @property
    attackRange = 1.1;

    @property
    attackCooldown = 1.4;

    /*
     * 演示模式：自动循环演出 Idle -> Walk -> Run -> Attack -> Hit -> Death，
     * 关闭后可通过 playIdle() / playWalk() / playRun() / playAttack() / playHit() / playDeath() 手动控制。
     */
    @property
    demoLoop = true;

    @property
    battleMode = true;

    private modelNode: Node | null = null;
    private anim: Animation | null = null;
    private state = GoblinState.Idle;
    private stateTimer = 0;
    private loading = false;

    onLoad() {
        if (this.battleMode) {
            // 隐藏旧静态演示节点，直接启动《哥布林部落战争》完整实时对战
            const body = this.node.getChildByName('GoblinBody');
            const club = this.node.getChildByName('GoblinClub');
            if (body) body.active = false;
            if (club) club.active = false;
            const parent = this.node.parent || this.node.scene;
            if (parent && !parent.getChildByName('BattleManagerRoot')) {
                const bmNode = new Node('BattleManagerRoot');
                bmNode.addComponent(BattleManager);
                parent.addChild(bmNode);
            }
            return;
        }

        const center = this.node.position.clone();
        // 将原有近战哥布林移到右侧，把正中 C 位留给新创建的废料暴君 Boss
        this.node.setPosition(center.x + 2.8, center.y, center.z - 0.6);
        this.loadModel();
        this.spawnScrapTyrantDemo(center);
        this.spawnSpearmanDemo(center);
        this.spawnShamanDemo(center);
        this.spawnArcherDemo(center);
        this.spawnScrapGuardDemo(center);
        this.spawnPyromaniacDemo(center);
    }

    private spawnShamanDemo(center: { x: number; y: number; z: number }) {
        const parent = this.node.parent;
        if (!parent || parent.getChildByName('GoblinShaman')) return;
        const shamanNode = new Node('GoblinShaman');
        shamanNode.setPosition(center.x - 1.8, center.y, center.z + 0.9);
        shamanNode.addComponent(GoblinShamanController);
        parent.addChild(shamanNode);
    }

    private spawnSpearmanDemo(center: { x: number; y: number; z: number }) {
        const parent = this.node.parent;
        if (!parent || parent.getChildByName('GoblinSpearman')) return;
        const spearmanNode = new Node('GoblinSpearman');
        spearmanNode.setPosition(center.x + 1.8, center.y, center.z + 0.9);
        spearmanNode.addComponent(GoblinSpearmanController);
        parent.addChild(spearmanNode);
    }

    private spawnScrapTyrantDemo(center: { x: number; y: number; z: number }) {
        const parent = this.node.parent;
        if (!parent || parent.getChildByName('GoblinScrapTyrant')) return;
        const tyrantNode = new Node('GoblinScrapTyrant');
        tyrantNode.setPosition(center.x, center.y, center.z);
        tyrantNode.addComponent(GoblinScrapTyrantController);
        parent.addChild(tyrantNode);
    }

    private spawnArcherDemo(center: { x: number; y: number; z: number }) {
        const parent = this.node.parent;
        if (!parent || parent.getChildByName('GoblinArcher')) return;
        const archerNode = new Node('GoblinArcher');
        archerNode.setPosition(center.x + 4.3, center.y, center.z - 0.8);
        archerNode.addComponent(GoblinArcherController);
        parent.addChild(archerNode);
    }

    private spawnScrapGuardDemo(center: { x: number; y: number; z: number }) {
        const parent = this.node.parent;
        if (!parent || parent.getChildByName('GoblinScrapGuard')) return;
        const guardNode = new Node('GoblinScrapGuard');
        guardNode.setPosition(center.x - 2.9, center.y, center.z - 0.6);
        guardNode.addComponent(GoblinScrapGuardController);
        parent.addChild(guardNode);
    }

    private spawnPyromaniacDemo(center: { x: number; y: number; z: number }) {
        const parent = this.node.parent;
        if (!parent || parent.getChildByName('GoblinPyromaniac')) return;
        const pyroNode = new Node('GoblinPyromaniac');
        pyroNode.setPosition(center.x - 4.5, center.y, center.z - 0.8);
        pyroNode.addComponent(GoblinPyromaniacController);
        parent.addChild(pyroNode);
    }

    private loadModel() {
        if (this.loading) return;
        this.loading = true;
        resources.load('models/goblin_melee/goblin_melee', Prefab, (err, prefab) => {
            this.loading = false;
            if (err || !prefab) {
                console.warn('[GoblinMelee] load animated model failed, keep static mesh:', err);
                return;
            }
            // 隐藏场景中预置的静态模型，使用带动画的版本
            const body = this.node.getChildByName('GoblinBody');
            const club = this.node.getChildByName('GoblinClub');
            if (body) body.active = false;
            if (club) club.active = false;

            const node = instantiate(prefab);
            node.name = 'GoblinModel';
            this.modelNode = node;
            this.node.addChild(node);

            this.anim = node.getComponent(Animation) || node.getComponentInChildren(Animation);
            if (this.anim) {
                this.playIdle();
                console.log('[GoblinMelee] animated model ready, clips:', this.anim.clips.map(c => c.name));
            } else {
                console.warn('[GoblinMelee] no Animation component on model prefab');
            }
        });
    }

    playIdle() { this.setState(GoblinState.Idle); }
    playWalk() { this.setState(GoblinState.Walk); }
    playRun() { this.setState(GoblinState.Run); }
    playAttack() { this.setState(GoblinState.Attack); }
    playHit() { this.setState(GoblinState.Hit); }
    playHurt() { this.setState(GoblinState.Hit); }
    playDeath() { this.setState(GoblinState.Death); }

    private setState(s: GoblinState) {
        if (this.state === s) return;
        this.state = s;
        const anim = this.anim;
        if (!anim) return;
        const name = GoblinState[s];
        const state = anim.getState(name);
        if (state) {
            state.wrapMode = s === GoblinState.Attack || s === GoblinState.Hit || s === GoblinState.Death
                ? AnimationClip.WrapMode.Normal
                : AnimationClip.WrapMode.Loop;
            anim.play(name);
        } else {
            console.warn('[GoblinMelee] clip not found:', name, anim.clips.map(c => c.name));
        }
    }

    update(deltaTime: number) {
        if (!this.demoLoop) return;
        this.stateTimer += deltaTime;
        switch (this.state) {
            case GoblinState.Idle:
                if (this.stateTimer > 2.5) { this.playWalk(); this.stateTimer = 0; }
                break;
            case GoblinState.Walk:
                if (this.stateTimer > 2.0) { this.playRun(); this.stateTimer = 0; }
                break;
            case GoblinState.Run:
                if (this.stateTimer > 1.8) { this.playAttack(); this.stateTimer = 0; }
                break;
            case GoblinState.Attack:
                if (this.stateTimer > 1.4) { this.playHit(); this.stateTimer = 0; }
                break;
            case GoblinState.Hit:
                if (this.stateTimer > 1.0) { this.playDeath(); this.stateTimer = 0; }
                break;
            case GoblinState.Death:
                if (this.stateTimer > 2.0) { this.playIdle(); this.stateTimer = 0; }
                break;
        }
    }
}
