import { Animation, AnimationClip, Node } from 'cc';
import { UnitAnimationMap } from './UnitConfig';

export type LogicalAnimState =
    | 'idle'
    | 'walk'
    | 'run'
    | 'attack'
    | 'aim'
    | 'shoot'
    | 'defend'
    | 'prepare'
    | 'throw'
    | 'special'
    | 'heal'
    | 'hit'
    | 'death';

export class AnimationController {
    private anim: Animation | null = null;
    private map: UnitAnimationMap;
    private currentClip = '';

    constructor(map: UnitAnimationMap) {
        this.map = map;
    }

    bind(modelRoot: Node) {
        this.anim = modelRoot.getComponent(Animation) || modelRoot.getComponentInChildren(Animation);
        this.currentClip = '';
        this.play('idle', true);
    }

    private resolveClipName(state: LogicalAnimState): string | null {
        if (!this.anim) return null;
        const candidates: (string | undefined)[] = [
            this.map[state],
            state === 'shoot' ? this.map.attack : undefined,
            state === 'throw' ? this.map.attack : undefined,
            state === 'special' ? this.map.attack : undefined,
            state === 'heal' ? this.map.attack : undefined,
            state === 'run' ? this.map.walk : undefined,
            this.map.idle,
        ];
        for (const c of candidates) {
            if (c && this.anim.getState(c)) return c;
        }
        return this.anim.clips.length > 0 ? this.anim.clips[0].name : null;
    }

    play(state: LogicalAnimState, force = false) {
        if (!this.anim) return;
        const clipName = this.resolveClipName(state);
        if (!clipName) return;
        if (!force && this.currentClip === clipName && (state === 'idle' || state === 'walk' || state === 'run')) {
            return;
        }
        const st = this.anim.getState(clipName);
        if (!st) return;
        const isLoop = state === 'idle' || state === 'walk' || state === 'run' || state === 'defend';
        st.wrapMode = isLoop ? AnimationClip.WrapMode.Loop : AnimationClip.WrapMode.Normal;
        this.currentClip = clipName;
        this.anim.play(clipName);
    }
}
