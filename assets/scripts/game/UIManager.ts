import { tween as ccTween, UIOpacity as CcUIOpacity } from 'cc';
import {
    Camera, Canvas, Color, Graphics, Label, Layers, Node, UITransform, view,
} from 'cc';
import { ACTIVE_SKILLS, ActiveSkillId, ActiveSkillRuntimeState } from './ActiveSkills';
import {
    SKILL_NODES, SKILL_NODE_MAP, SkillBranch, SkillNodeId,
} from './MetaProgression';
import { BATTLE_RULES, UNIT_CONFIGS, UNLOCK_SCHEDULE, UPGRADE_CONFIG, UnitId, getEnabledUnitIds } from './UnitConfig';

export interface SkillNodeSnapshot {
    id: SkillNodeId;
    name: string;
    icon: string;
    branch: SkillBranch;
    description: string;
    cost: number;
    level: number;
    maxLevel: number;
    locked: boolean;
    requirementText: string;
    canBuy: boolean;
}

export interface UnitCardSnapshot {
    id: UnitId;
    name: string;
    pop: number;
    level: number;
    queued: number;
    remaining: number;
    canDeploy: boolean;
}

export interface UISnapshot {
    paused: boolean;
    outcome: string;
    leftBaseHp: number;
    leftBaseMaxHp: number;
    rightBaseHp: number;
    rightBaseMaxHp: number;
    matchTimeRemaining: number;
    isOvertime: boolean;
    waveNumber: number;
    waveCountdown: number;
    currentPopulation: number;
    queuedPopulation: number;
    waveBudgetRemaining: number;
    waveBudgetMax: number;
    maxPopulation: number;
    tyrantUsed: boolean;
    souls: number;
    totalSoulsEarned: number;
    kills: number;
    skillTreeOpen: boolean;
    resultSoulReward: number;
    resultText: string;
    toastMessage: string;
    menuOpen: boolean;
    stage: number;
    volumeOn: boolean;
    vfxQuality: number;
    damageTextOn: boolean;
    skills: ActiveSkillRuntimeState[];
    skillNodes: SkillNodeSnapshot[];
    cards: UnitCardSnapshot[];
}

export interface UICallbacks {
    onQueueUnit: (id: UnitId) => void;
    onUnqueueUnit: (id: UnitId) => void;
    onUpgradeUnit: (id: UnitId) => void;
    onConfirmDeployNow: () => void;
    onRestartMatch: () => void;
    onNextStage?: () => void;
    onOpenSkillTree: () => void;
    onCloseSkillTree: () => void;
    onUpgradeSkill: (id: SkillNodeId) => void;
    onCastSkill: (id: ActiveSkillId) => void;
    onStartBattle: () => void;
    onToggleVolume: () => void;
    onCycleVfxQuality?: () => void;
    onToggleDamageText?: () => void;
    onStressSpawn?: (count: number) => void;
    onPause?: () => void;
    onSpeed?: () => void;
    onSettings?: () => void;
    onResume?: () => void;
    onExitToMenu?: () => void;
}

interface CardRefs {
    id: UnitId;
    card: Node;
    titleLbl: Label;
    costLbl: Label;
    queueLbl: Label;
    lvLbl: Label;
    badgeBg: Graphics;
    dimMask: Node;
    dimLbl: Label;
}

interface FormationRowRefs {
    id: UnitId;
    root: Node;
    iconNode: Node;
    nameLbl: Label;
    countLbl: Label;
}

interface SkillButtonRefs {
    id: ActiveSkillId;
    root: Node;
    ring: Graphics;
    iconNode: Node;
    cdLbl: Label;
    flash: Node;
}

interface SkillRefs {
    root: Node;
    bg: Graphics;
    iconBg: Graphics;
    iconLbl: Label;
    nameLbl: Label;
    descLbl: Label;
    levelLbl: Label;
    stateLbl: Label;
}

// 视觉规范:主色 暗绿/土棕/骨白/苔藓灰,强调色仅荧光绿(可交互)与橙红(危险)
const COLORS = {
    ink: new Color(20, 24, 16, 250),
    inkSoft: new Color(34, 36, 24, 246),
    wood: new Color(58, 40, 25, 252),
    woodLight: new Color(92, 64, 38, 255),
    plank: new Color(74, 51, 31, 255),
    leather: new Color(78, 54, 34, 255),
    leatherLight: new Color(112, 80, 48, 255),
    brass: new Color(122, 112, 82, 255),
    brassLight: new Color(232, 222, 190, 255),
    bone: new Color(236, 226, 196, 255),
    boneDim: new Color(160, 156, 128, 255),
    moss: new Color(88, 112, 62, 255),
    soul: new Color(124, 255, 110, 255),
    soulDim: new Color(52, 140, 62, 255),
    red: new Color(240, 100, 40, 255),
    redDark: new Color(104, 46, 28, 255),
    stone: new Color(74, 78, 64, 255),
    stoneDark: new Color(30, 34, 26, 255),
    stoneEdge: new Color(126, 130, 106, 255),
    shadow: new Color(6, 8, 5, 120),
    gold: new Color(246, 202, 84, 255),
};

const BRANCH_THEME: Record<SkillBranch, {
    title: string;
    subtitle: string;
    color: Color;
    dark: Color;
}> = {
    loot: {
        title: '拾荒把戏',
        subtitle: '亮晶晶，先装袋',
        color: new Color(232, 181, 74, 255),
        dark: new Color(91, 65, 28, 255),
    },
    tribe: {
        title: '蘑菇部落',
        subtitle: '吃饱，长壮，再生一窝',
        color: new Color(113, 191, 104, 255),
        dark: new Color(38, 77, 43, 255),
    },
    war: {
        title: '战争号令',
        subtitle: '牙更尖，鼓更响',
        color: new Color(222, 98, 67, 255),
        dark: new Color(92, 41, 34, 255),
    },
};

const CARD_THEME: Record<string, { role: string; color: Color }> = {
    melee: { role: '近战', color: new Color(99, 155, 72, 255) },
    archer: { role: '远程', color: new Color(75, 137, 178, 255) },
    shield: { role: '铁盾', color: new Color(132, 121, 99, 255) },
    pyro: { role: '爆破', color: new Color(209, 103, 54, 255) },
    tyrant: { role: '首领', color: new Color(158, 78, 146, 255) },
    spear: { role: '破甲', color: new Color(186, 146, 59, 255) },
    assassin: { role: '刺杀', color: new Color(103, 90, 165, 255) },
    shaman: { role: '巫医', color: new Color(56, 161, 124, 255) },
    siege: { role: '攻城', color: new Color(147, 91, 50, 255) },
};

const VERSION_TEXT = 'v0.8.8 · 营地测试版';
/** 编队栏顶边固定高度,向下按行数生长 */
const FORMATION_TOP = 223;

export class UIManager {
    private canvasNode: Node | null = null;
    private uiRoot!: Node;
    private callbacks: UICallbacks | null = null;

    // 主界面
    private menuRoot!: Node;
    private menuSoulLbl!: Label;
    private menuStageLbl!: Label;
    private menuVolumeLbl!: Label;
    private menuTipLbl!: Label;
    private menuGlow!: Node;

    // 战斗 HUD
    private hudRoot!: Node;
    private leftHpLbl!: Label;
    private leftHpFill!: Graphics;
    private waveBarFill!: Graphics;
    private timerLbl!: Label;
    private waveLbl!: Label;
    private coinLbl!: Label;
    private killLbl!: Label;
    private coinBadge!: Node;
    private statusLbl!: Label;
    private toastBg!: Node;
    private toastLbl!: Label;
    private cardRefs: Record<string, CardRefs> = {};
    private formationRail!: Node;
    private formationContent!: Node;
    private formationRows: FormationRowRefs[] = [];
    private formationRowsShown = 0;
    private skillButtons: SkillButtonRefs[] = [];
    private coinBump = 0;

    // 面板
    private skillPanel!: Node;
    private skillSoulLbl!: Label;
    private skillTotalLbl!: Label;
    private skillHintLbl!: Label;
    private skillRefs: Record<string, SkillRefs> = {};
    private codexPanel!: Node;
    private settingsPanel!: Node;
    private settingsVolumeLbl!: Label;
    private settingsValueLbls: Label[] = [];
    private pauseRoot!: Node;
    private pausePanel!: Node;
    private pauseShown = false;
    private resultOverlay!: Node;
    private resultPanel!: Node;
    private winGlow!: Node;
    private loseGlow!: Node;
    private resultStatLbls: Label[] = [];
    private resultBtnNodes: Node[] = [];
    private resultBtnLabels: Label[] = [];
    private resultActions: (null | (() => void))[] = [];
    private resultShown = false;
    private resultLbl!: Label;

    init(sceneRoot: Node, callbacks: UICallbacks) {
        const canvasNode = new Node('BattleUICanvas');
        canvasNode.layer = Layers.Enum.UI_2D;
        const tf = canvasNode.addComponent(UITransform);
        tf.setContentSize(1280, 720);
        const canvas = canvasNode.addComponent(Canvas);

        const uiCamNode = new Node('UICamera');
        uiCamNode.layer = Layers.Enum.UI_2D;
        const uiCam = uiCamNode.addComponent(Camera);
        uiCam.projection = Camera.ProjectionType.ORTHO;
        uiCam.visibility = Layers.Enum.UI_2D;
        uiCam.clearFlags = Camera.ClearFlag.DEPTH_ONLY;
        uiCam.priority = 10;
        canvasNode.addChild(uiCamNode);
        canvas.cameraComponent = uiCam;

        sceneRoot.addChild(canvasNode);
        this.canvasNode = canvasNode;

        this.uiRoot = new Node('AdaptiveUIRoot');
        this.uiRoot.layer = Layers.Enum.UI_2D;
        this.uiRoot.addComponent(UITransform).setContentSize(1280, 720);
        canvasNode.addChild(this.uiRoot);
        this.fitUiRoot();

        this.buildMainMenu(this.uiRoot, callbacks);
        this.buildHud(this.uiRoot, callbacks);
        this.buildToast(this.uiRoot);
        this.buildSkillTree(this.uiRoot, callbacks);
        this.buildCodex(this.uiRoot, callbacks);
        this.buildSettings(this.uiRoot, callbacks);
        this.buildResult(this.uiRoot, callbacks);
        this.buildPausePanel(this.uiRoot, callbacks);
        this.callbacks = callbacks;
    }

    getCanvasNode(): Node | null {
        return this.uiRoot || this.canvasNode;
    }

    /** 金币 HUD 的落点,供金币飞行粒子使用 */
    getCoinAnchor(): { x: number; y: number } {
        const p = this.coinBadge ? this.coinBadge.position : { x: 0, y: 312, z: 0 } as any;
        return { x: p.x - 26, y: p.y - 4 };
    }

    /** 金币到达时让计数牌弹一下 */
    bumpCoin() {
        this.coinBump = 1;
    }

    private fitUiRoot() {
        if (!this.uiRoot) return;
        const visible = view.getVisibleSize();
        const scale = Math.min(1, visible.width / 1280, visible.height / 720);
        this.uiRoot.setScale(scale, scale, 1);
    }

    // ---------------------------------------------------------------- primitives

    private makePanel(
        parent: Node,
        name: string,
        w: number,
        h: number,
        color: Color,
        x: number,
        y: number,
        borderColor?: Color,
        radius = 8,
    ): Node {
        const n = new Node(name);
        n.layer = Layers.Enum.UI_2D;
        const tf = n.addComponent(UITransform);
        tf.setContentSize(w, h);
        n.setPosition(x, y, 0);
        const g = n.addComponent(Graphics);
        this.paintPanel(g, w, h, color, borderColor, radius);
        parent.addChild(n);
        return n;
    }

    private paintPanel(
        g: Graphics,
        w: number,
        h: number,
        color: Color,
        borderColor?: Color,
        radius = 8,
    ) {
        g.clear();
        g.fillColor = COLORS.shadow;
        g.roundRect(-w / 2 + 1, -h / 2 - 4, w, h, radius);
        g.fill();
        g.fillColor = color;
        g.roundRect(-w / 2, -h / 2, w, h, radius);
        g.fill();
        if (borderColor) {
            g.strokeColor = COLORS.stoneDark;
            g.lineWidth = 5;
            g.roundRect(-w / 2, -h / 2, w, h, radius);
            g.stroke();
            g.strokeColor = borderColor;
            g.lineWidth = 2.5;
            g.roundRect(-w / 2, -h / 2, w, h, radius);
            g.stroke();
            // 内圈浅色高光,模拟木牌倒角
            g.strokeColor = new Color(255, 239, 194, 40);
            g.lineWidth = 1.2;
            g.roundRect(-w / 2 + 4, -h / 2 + 4, w - 8, h - 8, Math.max(2, radius - 3));
            g.stroke();
        }
    }

    /** 竖向渐变压暗:用多层薄矩形模拟渐变,避免纯色遮罩出现硬边横带 */
    private addSoftShade(parent: Node, name: string, w: number, yStart: number, yEnd: number, alphaStart: number, alphaEnd: number, steps = 18) {
        const n = new Node(name);
        n.layer = Layers.Enum.UI_2D;
        const span = yEnd - yStart;
        n.addComponent(UITransform).setContentSize(w, Math.abs(span));
        n.setPosition(0, (yStart + yEnd) / 2, 0);
        const g = n.addComponent(Graphics);
        const band = Math.abs(span) / steps;
        for (let i = 0; i < steps; i++) {
            const t = i / (steps - 1 || 1);
            const a = Math.round(alphaStart + (alphaEnd - alphaStart) * t);
            if (a <= 0) continue;
            g.fillColor = new Color(8, 10, 7, Math.min(255, a));
            const y0 = span >= 0 ? -Math.abs(span) / 2 + i * band : Math.abs(span) / 2 - (i + 1) * band;
            g.rect(-w / 2, y0, w, band + 0.5);
            g.fill();
        }
        parent.addChild(n);
        return n;
    }

    /** 木纹:粗犷木牌的统一材质,横向不规则纹理 + 结疤 */
    private paintWoodGrain(g: Graphics, w: number, h: number, seed = 0) {
        g.strokeColor = new Color(40, 26, 16, 150);
        g.lineWidth = 1.4;
        for (let i = 0; i < 5; i++) {
            const y = -h / 2 + 8 + (h - 16) * (i / 4) + Math.sin(seed + i) * 2;
            g.moveTo(-w / 2 + 6, y);
            g.bezierCurveTo(-w / 6, y + 3.5, w / 6, y - 3.5, w / 2 - 6, y + Math.cos(seed + i) * 2);
            g.stroke();
        }
        g.fillColor = new Color(36, 24, 15, 120);
        g.circle(w * 0.24 + seed * 3, h * 0.12, 3.2);
        g.fill();
        g.strokeColor = new Color(120, 90, 52, 120);
        g.lineWidth = 1;
        g.circle(w * 0.24 + seed * 3, h * 0.12, 5.2);
        g.stroke();
    }

    private bindTap(node: Node, callback: () => void, stopPropagation = false) {
        let lastFireAt = 0;
        const fire = (event: any) => {
            if (stopPropagation && event) event.propagationStopped = true;
            const now = Date.now();
            if (now - lastFireAt < 120) return;
            lastFireAt = now;
            callback();
        };
        node.on(Node.EventType.TOUCH_END, fire);
        node.on(Node.EventType.MOUSE_UP, fire);
    }

    private makeLabel(
        parent: Node,
        text: string,
        fontSize: number,
        color: Color,
        x = 0,
        y = 0,
        w = 220,
        bold = false,
    ): Label {
        const n = new Node('Label');
        n.layer = Layers.Enum.UI_2D;
        const tf = n.addComponent(UITransform);
        tf.setContentSize(w, fontSize + 9);
        n.setPosition(x, y, 0);
        const lbl = n.addComponent(Label);
        lbl.string = text;
        lbl.fontSize = fontSize;
        lbl.lineHeight = fontSize + 5;
        lbl.color = color;
        lbl.isBold = bold;
        lbl.enableOutline = true;
        lbl.outlineColor = new Color(16, 11, 7, 240);
        lbl.outlineWidth = fontSize >= 20 ? 3 : 2;
        lbl.useSystemFont = true;
        lbl.fontFamily = 'Arial';
        lbl.horizontalAlign = Label.HorizontalAlign.CENTER;
        lbl.verticalAlign = Label.VerticalAlign.CENTER;
        lbl.overflow = Label.Overflow.SHRINK;
        parent.addChild(n);
        return lbl;
    }

    private makeCrest(parent: Node, x: number, y: number, radius: number, color: Color, border: Color): Node {
        const n = new Node('Crest');
        n.layer = Layers.Enum.UI_2D;
        n.addComponent(UITransform).setContentSize(radius * 2, radius * 2);
        n.setPosition(x, y, 0);
        const g = n.addComponent(Graphics);
        g.fillColor = new Color(15, 13, 10, 215);
        g.circle(0, 0, radius);
        g.fill();
        g.fillColor = color;
        g.circle(0, 0, radius - 3);
        g.fill();
        g.strokeColor = border;
        g.lineWidth = 3;
        g.circle(0, 0, radius - 1);
        g.stroke();
        parent.addChild(n);
        return n;
    }

    private addBtnFx(node: Node) {
        const base = () => (node as any).__base || 1;
        node.on(Node.EventType.TOUCH_START, () => node.setScale(base() * 0.94, base() * 0.94, 1));
        node.on(Node.EventType.TOUCH_END, () => node.setScale(base(), base(), 1));
        node.on(Node.EventType.TOUCH_CANCEL, () => node.setScale(base(), base(), 1));
        node.on(Node.EventType.MOUSE_ENTER, () => node.setScale(base() * 1.04, base() * 1.04, 1));
        node.on(Node.EventType.MOUSE_LEAVE, () => node.setScale(base(), base(), 1));
    }

    private drawProgressBar(g: Graphics, w: number, h: number, ratio: number, color: Color) {
        g.clear();
        const clamped = Math.max(0, Math.min(1, ratio));
        const fillW = Math.max(0, (w - 4) * clamped);
        if (fillW <= 0) return;
        g.fillColor = new Color(color.r, color.g, color.b, 70);
        g.roundRect(-w / 2 + 2, -h / 2 + 2, fillW, h - 4, 5);
        g.fill();
        g.fillColor = color;
        g.roundRect(-w / 2 + 2, -h / 2 + 4, fillW, Math.max(3, h - 8), 3);
        g.fill();
    }

    // ---------------------------------------------------------------- 主界面

    private buildMainMenu(root: Node, callbacks: UICallbacks) {
        const menu = new Node('MainMenu');
        menu.layer = Layers.Enum.UI_2D;
        menu.addComponent(UITransform).setContentSize(1280, 720);
        root.addChild(menu);
        this.menuRoot = menu;

        // 柔和压暗:整体轻压 + 上下渐层,保证营地场景可见但中央按钮仍是焦点
        this.makePanel(menu, 'MenuFullShade', 1280, 720, new Color(10, 12, 8, 66), 0, 0, undefined, 0);
        this.addSoftShade(menu, 'MenuTopShade', 1280, 360, 96, 128, 0);
        this.addSoftShade(menu, 'MenuBottomShade', 1280, -140, -360, 0, 186);

        this.makeLabel(menu, '疯狂的哥布林', 52, COLORS.bone, 0, 236, 720, true);
        this.makeLabel(menu, '守住苔牙部落最后一堵木墙', 15, new Color(186, 176, 140, 255), 0, 190, 620);

        // 主按钮:厚重深棕木板 + 两端骨牙 + 荧光绿呼吸
        const mainBtn = this.makePanel(menu, 'MainButton', 430, 118, COLORS.plank, 0, 20, new Color(146, 110, 66, 255), 14);
        const mg = mainBtn.getComponent(Graphics)!;
        this.paintWoodGrain(mg, 430, 118, 1.4);
        this.makeTusk(mainBtn, -206);
        this.makeTusk(mainBtn, 206);

        const glow = new Node('MenuGlow');
        glow.layer = Layers.Enum.UI_2D;
        glow.addComponent(UITransform).setContentSize(450, 138);
        glow.setPosition(0, 20, 0);
        const gg = glow.addComponent(Graphics);
        gg.strokeColor = new Color(124, 255, 110, 200);
        gg.lineWidth = 3;
        gg.roundRect(-215, -59, 430, 118, 14);
        gg.stroke();
        menu.addChild(glow);
        const gop = glow.addComponent(CcUIOpacity);
        gop.opacity = 90;
        ccTween(gop).to(1.7, { opacity: 190 }).to(1.7, { opacity: 80 }).union().repeatForever().start();
        this.menuGlow = glow;

        this.makeLabel(mainBtn, '继 续 征 战', 40, COLORS.bone, 0, 8, 340, true);
        this.makeLabel(mainBtn, `第 ${1} 关 · 苔牙哨站`, 12, new Color(206, 190, 150, 255), 0, -34, 340);
        this.bindTap(mainBtn, () => callbacks.onStartBattle(), true);
        this.addBtnFx(mainBtn);

        const subs: [string, number, () => void][] = [
            ['天赋树', -196, () => callbacks.onOpenSkillTree()],
            ['兵种图鉴', 0, () => this.setPanelActive(this.codexPanel, true)],
            ['设置', 196, () => this.setPanelActive(this.settingsPanel, true)],
        ];
        for (const [text, x, cb] of subs) {
            const btn = this.makePanel(menu, 'Sub_' + text, 176, 62, COLORS.leather, x, -110, new Color(150, 112, 70, 255), 9);
            const sg = btn.getComponent(Graphics)!;
            sg.strokeColor = new Color(198, 160, 112, 90);
            sg.lineWidth = 1.6;
            sg.moveTo(-76, 0);
            sg.lineTo(76, 0);
            sg.stroke();
            this.makeLabel(btn, text, 20, COLORS.bone, 0, 0, 150, true);
            this.bindTap(btn, cb, true);
            this.addBtnFx(btn);
        }

        // 顶部左:灵魂余额 + 关卡进度
        const soulPlaque = this.makePanel(menu, 'MenuSoul', 236, 66, COLORS.wood, -500, 300, new Color(120, 96, 60, 255), 9);
        this.makeCrest(soulPlaque, -86, 6, 18, COLORS.soulDim, new Color(154, 255, 208, 255));
        this.makeLabel(soulPlaque, '魂', 12, new Color(236, 255, 240, 255), -86, 6, 22, true);
        this.menuSoulLbl = this.makeLabel(soulPlaque, '0', 22, COLORS.soul, -22, 10, 96, true);
        this.menuStageLbl = this.makeLabel(soulPlaque, '已通关 0 关', 11, COLORS.boneDim, 22, -16, 180);

        // 顶部右:版本与音量
        this.makeLabel(menu, VERSION_TEXT, 11, new Color(120, 118, 100, 255), 512, 318, 200);
        const volBtn = this.makeCrest(menu, 588, 288, 20, COLORS.stone, new Color(52, 56, 46, 255));
        this.menuVolumeLbl = this.makeLabel(volBtn, '音', 13, COLORS.bone, 0, 0, 30, true);
        this.bindTap(volBtn, () => callbacks.onToggleVolume(), true);

        // 底部低矮提示条
        const tipBar = this.makePanel(menu, 'MenuTipBar', 1280, 40, new Color(24, 22, 16, 190), 0, -336, undefined, 0);
        this.menuTipLbl = this.makeLabel(
            tipBar,
            '今日目标:击杀 120 只敌人 · 灵魂 +30',
            12,
            new Color(150, 146, 126, 255),
            0,
            0,
            1180,
        );

        menu.active = true;
    }

    /** 骨牙装饰:主按钮两端的兽牙 */
    private makeTusk(parent: Node, x: number) {
        const n = new Node('Tusk');
        n.layer = Layers.Enum.UI_2D;
        n.addComponent(UITransform).setContentSize(20, 96);
        n.setPosition(x, 0, 0);
        const g = n.addComponent(Graphics);
        g.fillColor = new Color(214, 200, 162, 255);
        g.moveTo(0, 44);
        g.bezierCurveTo(10, 24, 7, -16, -1, -44);
        g.bezierCurveTo(-8, -18, -8, 22, 0, 44);
        g.close();
        g.fill();
        g.strokeColor = new Color(120, 106, 78, 220);
        g.lineWidth = 1.6;
        g.stroke();
        parent.addChild(n);
    }

    // ---------------------------------------------------------------- 战斗 HUD

    private buildHud(root: Node, callbacks: UICallbacks) {
        const hud = new Node('BattleHud');
        hud.layer = Layers.Enum.UI_2D;
        hud.addComponent(UITransform).setContentSize(1280, 720);
        root.addChild(hud);
        this.hudRoot = hud;

        this.buildTopBand(hud, callbacks);
        this.buildFormationRail(hud);
        this.buildBuildBar(hud, callbacks);
        this.buildSkillBar(hud, callbacks);
        hud.active = false;
    }

    private buildTopBand(hud: Node, callbacks: UICallbacks) {
        // 左:城墙耐久 + 波次
        const ally = this.makePanel(hud, 'WallStatus', 384, 92, COLORS.ink, -430, 304, new Color(92, 155, 87, 230), 10);
        this.makeCrest(ally, -164, 22, 21, new Color(73, 126, 67, 255), COLORS.brass);
        this.makeLabel(ally, '苔', 15, COLORS.bone, -164, 22, 34, true);
        this.makeLabel(ally, '苔牙部落 · 城墙', 13, COLORS.bone, -84, 32, 150, true);
        this.leftHpLbl = this.makeLabel(ally, '10000', 15, new Color(182, 244, 155, 255), 108, 32, 120, true);
        const lTrack = this.makePanel(ally, 'LeftHpTrack', 320, 15, new Color(13, 18, 12, 255), 0, 8, new Color(56, 90, 48, 255), 7);
        const lFillNode = new Node('LeftHpFill');
        lFillNode.layer = Layers.Enum.UI_2D;
        this.leftHpFill = lFillNode.addComponent(Graphics);
        lTrack.addChild(lFillNode);
        const waveTrack = this.makePanel(ally, 'WaveTrack', 320, 6, new Color(12, 15, 11, 255), 0, -10, undefined, 3);
        const wfNode = new Node('WaveFill');
        wfNode.layer = Layers.Enum.UI_2D;
        this.waveBarFill = wfNode.addComponent(Graphics);
        waveTrack.addChild(wfNode);
        const ticks = new Node('BoneTicks');
        ticks.layer = Layers.Enum.UI_2D;
        const tg = ticks.addComponent(Graphics);
        tg.fillColor = new Color(226, 214, 178, 170);
        for (let i = 1; i < 6; i++) {
            tg.circle(-160 + (320 / 6) * i, 0, 1.8);
            tg.fill();
        }
        waveTrack.addChild(ticks);

        // 中:局内金币 + 击杀数(也是金币飞行的落点)
        const coinPlaque = this.makePanel(hud, 'CoinPlaque', 268, 74, new Color(44, 33, 22, 252), 0, 312, COLORS.brass, 10);
        this.coinBadge = coinPlaque;
        this.makeCrest(coinPlaque, -102, 8, 19, new Color(150, 116, 44, 255), new Color(246, 220, 150, 255));
        this.makeLabel(coinPlaque, '金', 13, new Color(255, 246, 214, 255), -102, 8, 24, true);
        this.coinLbl = this.makeLabel(coinPlaque, '0', 26, COLORS.gold, -46, 8, 90, true);
        this.makeCrest(coinPlaque, 34, 8, 16, new Color(96, 58, 52, 255), new Color(224, 158, 138, 255));
        this.makeLabel(coinPlaque, '杀', 11, new Color(255, 226, 214, 255), 34, 8, 20, true);
        this.killLbl = this.makeLabel(coinPlaque, '0', 18, COLORS.bone, 80, 8, 56, true);
        this.timerLbl = this.makeLabel(coinPlaque, '04:00', 12, new Color(198, 186, 150, 255), -54, -24, 96, true);
        this.waveLbl = this.makeLabel(coinPlaque, '第 1 波 · 下波 12s', 11, COLORS.boneDim, 62, -24, 130);

        // 右:暂停 / 倍速 / 设置 石刻圆钮
        const stoneXs = [404, 466, 528];
        const stoneGlyphs = ['II', '>>', '≡'];
        const stoneCbs = [callbacks.onPause, callbacks.onSpeed, callbacks.onSettings];
        stoneXs.forEach((x, i) => {
            const btn = this.makeCrest(hud, x, 312, 24, COLORS.stone, new Color(46, 50, 40, 255));
            btn.name = 'StoneBtn' + i;
            btn.getComponent(UITransform)!.setContentSize(58, 58);
            this.makeLabel(btn, stoneGlyphs[i], 16, COLORS.bone, 0, 0, 34, true);
            btn.on(Node.EventType.TOUCH_START, () => btn.setScale(0.92, 0.92, 1));
            const rel = () => btn.setScale(1, 1, 1);
            btn.on(Node.EventType.TOUCH_END, () => { rel(); const cb = stoneCbs[i]; if (cb) cb(); });
            btn.on(Node.EventType.TOUCH_CANCEL, rel);
        });

        // 兵力/军资状态行贴在城墙面板底部
        this.statusLbl = this.makeLabel(ally, '', 10, COLORS.boneDim, 0, -30, 350);
    }

    private buildFormationRail(hud: Node) {
        // 高度由可见编队行数决定:只有 1 个兵种排进队列时不再拖一块空板挡住战场
        const rail = this.makePanel(hud, 'FormationRail', 168, 104, new Color(38, 30, 20, 244), -556, 171, new Color(104, 78, 46, 255), 10);
        this.formationRail = rail;

        const content = new Node('RailContent');
        content.layer = Layers.Enum.UI_2D;
        content.addComponent(UITransform).setContentSize(168, 0);
        content.setPosition(0, 52, 0);
        rail.addChild(content);
        this.formationContent = content;

        const rg = rail.getComponent(Graphics)!;
        this.paintFormationRail(rg, 104, 1);

        this.makeLabel(content, '本 波 编 队', 13, COLORS.bone, 0, -26, 150, true);

        const ids = getEnabledUnitIds();
        ids.forEach((id, idx) => {
            const y = -72 - idx * 40;
            const row = new Node('Row_' + id);
            row.layer = Layers.Enum.UI_2D;
            row.addComponent(UITransform).setContentSize(164, 40);
            row.setPosition(0, y, 0);
            content.addChild(row);

            const iconNode = new Node('Icon');
            iconNode.layer = Layers.Enum.UI_2D;
            iconNode.addComponent(UITransform).setContentSize(28, 28);
            iconNode.setPosition(-62, 0, 0);
            const g = iconNode.addComponent(Graphics);
            const theme = CARD_THEME[id] || { role: '兵种', color: COLORS.stoneEdge };
            this.drawUnitIcon(g, id, theme.color);
            iconNode.setScale(0.72, 0.72, 1);
            row.addChild(iconNode);

            const nameLbl = this.makeLabel(row, UNIT_CONFIGS[id].shortLabel, 12, COLORS.bone, -6, 0, 84, true);
            const countLbl = this.makeLabel(row, 'x0', 13, COLORS.soul, 62, 0, 40, true);
            row.active = false;
            this.formationRows.push({ id, root: row, iconNode, nameLbl, countLbl });
        });
    }

    /** 按行数重排编队栏:顶边固定,向下生长 */
    private resizeFormationRail(rows: number) {
        const n = Math.max(1, rows);
        const h = 64 + n * 40;
        const tf = this.formationRail.getComponent(UITransform)!;
        tf.setContentSize(168, h);
        this.formationRail.setPosition(-556, FORMATION_TOP - h / 2, 0);
        this.formationContent.setPosition(0, h / 2, 0);
        this.paintFormationRail(this.formationRail.getComponent(Graphics)!, h, n);
    }

    private paintFormationRail(g: Graphics, h: number, rows: number) {
        this.paintPanel(g, 168, h, new Color(38, 30, 20, 244), new Color(104, 78, 46, 255), 10);
        g.strokeColor = new Color(24, 18, 12, 160);
        g.lineWidth = 1.2;
        for (let i = 1; i < rows; i++) {
            const y = h / 2 - 92 - (i - 1) * 40;
            g.moveTo(-80, y);
            g.lineTo(80, y);
            g.stroke();
        }
    }

    private buildBuildBar(hud: Node, callbacks: UICallbacks) {
        const bar = this.makePanel(hud, 'BuildBar', 1150, 132, new Color(42, 31, 21, 250), -30, -284, COLORS.brass, 12);
        this.makePanel(bar, 'BarInset', 1126, 110, new Color(29, 24, 17, 255), 0, 0, new Color(100, 74, 42, 255), 9);
        this.makePanel(bar, 'BarRail', 1100, 3, new Color(132, 96, 48, 255), 0, 52, undefined, 2);

        const ids = getEnabledUnitIds();
        const cardW = 108;
        const gap = 5;
        const startX = -538 + cardW / 2;

        ids.forEach((id, idx) => {
            const cfg = UNIT_CONFIGS[id];
            const theme = CARD_THEME[id] || { role: '兵种', color: COLORS.stoneEdge };
            const cx = startX + idx * (cardW + gap);
            const card = this.makePanel(
                bar,
                `Card_${id}`,
                cardW,
                104,
                new Color(50, 40, 28, 252),
                cx,
                0,
                new Color(theme.color.r, theme.color.g, theme.color.b, 190),
                9,
            );
            this.makePanel(card, `Accent_${id}`, cardW - 12, 3, theme.color, 0, 48, undefined, 2);

            const iconNode = new Node('UnitIcon');
            iconNode.layer = Layers.Enum.UI_2D;
            iconNode.addComponent(UITransform).setContentSize(32, 32);
            iconNode.setPosition(-33, 20, 0);
            const iconG = iconNode.addComponent(Graphics);
            this.drawUnitIcon(iconG, id, theme.color);
            card.addChild(iconNode);

            const titleLbl = this.makeLabel(card, cfg.shortLabel, 14, COLORS.bone, 12, 30, 74, true);
            this.makeLabel(card, theme.role, 9, new Color(theme.color.r, theme.color.g, theme.color.b, 235), 12, 16, 74);

            const levelBg = this.makePanel(
                card,
                `Lv_${id}`,
                30,
                16,
                new Color(26, 23, 17, 245),
                36,
                40,
                new Color(theme.color.r, theme.color.g, theme.color.b, 220),
                4,
            );
            const lvLbl = this.makeLabel(levelBg, '1', 9, COLORS.brassLight, 0, 0, 26, true);

            const costLbl = this.makeLabel(card, '耗 4', 11, COLORS.gold, 12, 1, 74, true);

            const badgeNode = this.makePanel(
                card,
                `QBadge_${id}`,
                38,
                16,
                new Color(24, 30, 21, 255),
                4,
                -22,
                new Color(77, 108, 66, 255),
                4,
            );
            const badgeBg = badgeNode.getComponent(Graphics)!;
            const queueLbl = this.makeLabel(badgeNode, 'x0', 10, COLORS.soul, 0, 0, 34, true);

            const upBtn = this.makePanel(card, `Up_${id}`, 26, 18, new Color(136, 97, 36, 255), 36, -22, new Color(226, 184, 88, 230), 4);
            this.makeLabel(upBtn, '升', 10, COLORS.brassLight, 0, 1, 22, true);
            this.bindTap(upBtn, () => callbacks.onUpgradeUnit(id), true);

            const subBtn = this.makePanel(card, `Sub_${id}`, 26, 18, new Color(102, 46, 39, 255), -36, -22, new Color(202, 103, 81, 220), 4);
            this.makeLabel(subBtn, '减', 10, new Color(255, 209, 190, 255), 0, 1, 22, true);
            this.bindTap(subBtn, () => callbacks.onUnqueueUnit(id), true);

            this.makeLabel(card, String(idx + 1), 9, new Color(146, 138, 112, 255), -46, 42, 14, true);
            this.bindTap(card, () => callbacks.onQueueUnit(id));

            const dimMask = this.makePanel(card, `Dim_${id}`, cardW - 2, 102, new Color(10, 11, 9, 168), 0, 0, undefined, 9);
            const dimLbl = this.makeLabel(dimMask, '军资不足', 10, new Color(226, 148, 118, 255), 0, 0, 100);
            dimMask.active = false;

            this.cardRefs[id] = { id, card, titleLbl, costLbl, queueLbl, lvLbl, badgeBg, dimMask, dimLbl };
        });

        const deployBtn = this.makePanel(
            bar,
            'ConfirmDeployBtn',
            148,
            104,
            new Color(78, 127, 57, 252),
            462,
            0,
            COLORS.brassLight,
            9,
        );
        this.makeLabel(deployBtn, '立即出兵', 20, new Color(255, 253, 226, 255), 0, 12, 130, true);
        this.makeLabel(deployBtn, '推上战场', 10, new Color(205, 236, 181, 255), 0, -12, 120);
        this.bindTap(deployBtn, () => callbacks.onConfirmDeployNow(), true);
        this.addBtnFx(deployBtn);
    }

    private buildSkillBar(hud: Node, callbacks: UICallbacks) {
        const panel = this.makePanel(hud, 'SkillDock', 168, 190, new Color(30, 32, 24, 244), 546, -96, new Color(96, 100, 76, 255), 10);
        this.makeLabel(panel, '主动技能', 11, COLORS.boneDim, 0, 80, 140);

        const positions: [number, number][] = [[-40, 34], [40, 34], [-40, -42], [40, -42]];
        ACTIVE_SKILLS.forEach((def, idx) => {
            const [x, y] = positions[idx];
            const root = new Node('Skill_' + def.id);
            root.layer = Layers.Enum.UI_2D;
            root.addComponent(UITransform).setContentSize(68, 68);
            root.setPosition(x, y, 0);
            panel.addChild(root);

            const base = new Node('Base');
            base.layer = Layers.Enum.UI_2D;
            base.addComponent(UITransform).setContentSize(64, 64);
            const bg = base.addComponent(Graphics);
            bg.fillColor = new Color(18, 16, 12, 240);
            bg.circle(0, 0, 30);
            bg.fill();
            bg.fillColor = new Color(62, 66, 52, 255);
            bg.circle(0, 0, 26);
            bg.fill();
            bg.strokeColor = def.accent;
            bg.lineWidth = 2.4;
            bg.circle(0, 0, 27);
            bg.stroke();
            root.addChild(base);

            const iconNode = new Node('SkillIcon');
            iconNode.layer = Layers.Enum.UI_2D;
            iconNode.addComponent(UITransform).setContentSize(46, 46);
            const iconG = iconNode.addComponent(Graphics);
            this.drawActiveSkillIcon(iconG, def.icon, def.accent);
            base.addChild(iconNode);

            const ringNode = new Node('CooldownRing');
            ringNode.layer = Layers.Enum.UI_2D;
            ringNode.addComponent(UITransform).setContentSize(64, 64);
            const ring = ringNode.addComponent(Graphics);
            root.addChild(ringNode);

            const flash = new Node('ReadyFlash');
            flash.layer = Layers.Enum.UI_2D;
            flash.addComponent(UITransform).setContentSize(64, 64);
            const fg = flash.addComponent(Graphics);
            fg.strokeColor = new Color(124, 255, 110, 230);
            fg.lineWidth = 3;
            fg.circle(0, 0, 30);
            fg.stroke();
            flash.active = false;
            root.addChild(flash);

            const cdLbl = this.makeLabel(root, '', 14, COLORS.bone, 0, 0, 50, true);

            this.bindTap(root, () => callbacks.onCastSkill(def.id), true);
            root.on(Node.EventType.TOUCH_START, () => root.setScale(0.92, 0.92, 1));
            root.on(Node.EventType.TOUCH_END, () => root.setScale(1, 1, 1));
            root.on(Node.EventType.TOUCH_CANCEL, () => root.setScale(1, 1, 1));

            this.skillButtons.push({ id: def.id, root, ring, iconNode, cdLbl, flash });
        });
    }

    private drawActiveSkillIcon(g: Graphics, icon: string, color: Color) {
        g.clear();
        g.strokeColor = color;
        g.fillColor = new Color(color.r, color.g, color.b, 60);
        g.lineWidth = 2.4;
        if (icon === 'vine') {
            // 缠绕的藤蔓
            g.moveTo(-12, -12);
            g.bezierCurveTo(-2, -4, -12, 6, 0, 12);
            g.stroke();
            g.moveTo(12, -12);
            g.bezierCurveTo(2, -4, 12, 6, 0, 12);
            g.stroke();
            g.moveTo(-9, 2);
            g.lineTo(-3, 6);
            g.lineTo(-10, 8);
            g.close();
            g.fill();
            g.stroke();
            g.moveTo(9, 2);
            g.lineTo(3, 6);
            g.lineTo(10, 8);
            g.close();
            g.fill();
            g.stroke();
            return;
        }
        if (icon === 'drum') {
            g.moveTo(-11, 9);
            g.lineTo(-11, -9);
            g.lineTo(11, -9);
            g.lineTo(11, 9);
            g.close();
            g.fill();
            g.stroke();
            g.moveTo(-11, 9);
            g.lineTo(11, 9);
            g.moveTo(-11, -9);
            g.lineTo(11, -9);
            g.stroke();
            g.moveTo(-15, 14);
            g.lineTo(-8, 4);
            g.moveTo(15, 14);
            g.lineTo(8, 4);
            g.stroke();
            return;
        }
        if (icon === 'keg') {
            g.roundRect(-9, -11, 18, 22, 4);
            g.fill();
            g.stroke();
            g.moveTo(-9, 5);
            g.lineTo(9, 5);
            g.moveTo(-9, -5);
            g.lineTo(9, -5);
            g.stroke();
            g.moveTo(-3, 11);
            g.bezierCurveTo(-6, 16, 0, 16, -2, 20);
            g.stroke();
            return;
        }
        // totem 图腾
        g.moveTo(0, 15);
        g.lineTo(-8, 6);
        g.lineTo(-5, -14);
        g.lineTo(5, -14);
        g.lineTo(8, 6);
        g.close();
        g.fill();
        g.stroke();
        g.moveTo(-11, 9);
        g.lineTo(11, 9);
        g.stroke();
        g.fillColor = new Color(color.r, color.g, color.b, 200);
        g.circle(0, 2, 3.2);
        g.fill();
    }

    // ---------------------------------------------------------------- 兵种图鉴 / 设置

    private buildCodex(root: Node, callbacks: UICallbacks) {
        const overlay = this.makePanel(root, 'CodexOverlay', 1280, 720, new Color(6, 8, 5, 210), 0, 0, undefined, 0);
        this.bindTap(overlay, () => {}, true);
        const board = this.makePanel(overlay, 'CodexBoard', 1020, 448, new Color(40, 30, 20, 254), 0, 0, COLORS.brass, 14);
        this.makePanel(board, 'CodexInset', 992, 420, new Color(28, 29, 21, 255), 0, 0, new Color(89, 91, 54, 255), 11);
        this.makeLabel(board, '兵 种 图 鉴', 28, COLORS.brassLight, 0, 174, 500, true);
        this.makeLabel(board, '只记录已经加入部落的哥布林', 11, COLORS.boneDim, 0, 146, 500);

        const ids = getEnabledUnitIds();
        ids.forEach((id, idx) => {
            const cfg = UNIT_CONFIGS[id];
            const theme = CARD_THEME[id] || { role: '兵种', color: COLORS.stoneEdge };
            const col = idx % 4;
            const rowIdx = Math.floor(idx / 4);
            const card = this.makePanel(
                board,
                'Codex_' + id,
                222,
                152,
                new Color(46, 40, 29, 255),
                -369 + col * 246,
                62 - rowIdx * 176,
                new Color(theme.color.r, theme.color.g, theme.color.b, 190),
                9,
            );
            const iconNode = new Node('Icon');
            iconNode.layer = Layers.Enum.UI_2D;
            iconNode.addComponent(UITransform).setContentSize(48, 48);
            iconNode.setPosition(-70, 34, 0);
            const g = iconNode.addComponent(Graphics);
            this.drawUnitIcon(g, id, theme.color);
            iconNode.setScale(1.05, 1.05, 1);
            card.addChild(iconNode);

            this.makeLabel(card, cfg.name, 17, COLORS.bone, 22, 50, 150, true);
            this.makeLabel(card, theme.role, 11, new Color(theme.color.r, theme.color.g, theme.color.b, 235), 22, 30, 150);
            this.makeLabel(card, `生命 ${cfg.hp}   攻击 ${cfg.attack}`, 11, COLORS.boneDim, 0, 2, 200);
            this.makeLabel(card, `射程 ${cfg.range.toFixed(1)}   移速 ${cfg.moveSpeed.toFixed(1)}`, 11, COLORS.boneDim, 0, -18, 200);
            this.makeLabel(card, `编队占用 ${cfg.population}`, 11, COLORS.gold, 0, -44, 200);
        });

        const closeBtn = this.makePanel(board, 'CodexClose', 120, 40, new Color(124, 50, 40, 255), 420, 174, new Color(236, 141, 107, 255), 7);
        this.makeLabel(closeBtn, '关闭', 14, new Color(255, 239, 218, 255), 0, 0, 100, true);
        this.bindTap(closeBtn, () => this.setPanelActive(this.codexPanel, false), true);

        this.codexPanel = overlay;
        overlay.active = false;
    }

    private buildSettings(root: Node, callbacks: UICallbacks) {
        const overlay = this.makePanel(root, 'SettingsOverlay', 1280, 720, new Color(6, 8, 5, 200), 0, 0, undefined, 0);
        this.bindTap(overlay, () => {}, true);
        const board = this.makePanel(overlay, 'SettingsBoard', 520, 428, new Color(40, 30, 20, 254), 0, 0, COLORS.brass, 12);
        this.makePanel(board, 'SettingsInset', 496, 404, new Color(28, 29, 21, 255), 0, 0, new Color(89, 91, 54, 255), 9);
        this.makeLabel(board, '设 置', 26, COLORS.brassLight, 0, 166, 400, true);

        const rows: [string, string, number, () => void][] = [
            ['音量', '开', 118, () => callbacks.onToggleVolume()],
            ['特效强度', '中', 50, () => callbacks.onCycleVfxQuality && callbacks.onCycleVfxQuality()],
            ['伤害数字', '开', -18, () => callbacks.onToggleDamageText && callbacks.onToggleDamageText()],
        ];
        this.settingsValueLbls = [];
        rows.forEach((r, i) => {
            const row = this.makePanel(board, 'SetRow' + i, 380, 56, new Color(44, 40, 28, 255), 0, r[2], new Color(96, 90, 62, 255), 8);
            this.makeLabel(row, r[0], 16, COLORS.bone, -120, 0, 120, true);
            const val = this.makeLabel(row, r[1], 16, COLORS.soul, 110, 0, 80, true);
            this.bindTap(row, r[3], true);
            this.settingsValueLbls.push(val);
        });
        // 兼容旧引用:音量值是第 0 行
        this.settingsVolumeLbl = this.settingsValueLbls[0];

        this.makeLabel(board, '特效强度越低越省电，同屏单位多时会自动降级', 11, COLORS.boneDim, 0, -62, 440);
        this.makeLabel(board, '暂停时仍可编队与释放技能', 11, COLORS.boneDim, 0, -84, 440);

        const exitBtn = this.makePanel(board, 'SettingsExit', 160, 44, new Color(58, 50, 33, 255), -100, -140, COLORS.brassLight, 7);
        this.makeLabel(exitBtn, '返回主界面', 15, new Color(255, 239, 218, 255), 0, 0, 140, true);
        this.bindTap(exitBtn, () => {
            this.setPanelActive(this.settingsPanel, false);
            if (callbacks.onExitToMenu) callbacks.onExitToMenu();
        }, true);

        const closeBtn = this.makePanel(board, 'SettingsClose', 160, 44, new Color(124, 50, 40, 255), 100, -140, new Color(236, 141, 107, 255), 7);
        this.makeLabel(closeBtn, '关闭', 16, new Color(255, 239, 218, 255), 0, 0, 120, true);
        this.bindTap(closeBtn, () => this.setPanelActive(this.settingsPanel, false), true);

        this.settingsPanel = overlay;
        overlay.active = false;
    }

    private setPanelActive(panel: Node | undefined | null, active: boolean) {
        if (!panel) return;
        panel.active = active;
    }

    openSettings() {
        this.setPanelActive(this.settingsPanel, true);
    }

    openCodex() {
        this.setPanelActive(this.codexPanel, true);
    }

    // ---------------------------------------------------------------- 提示 / 结算 / 暂停

    private buildToast(root: Node) {
        this.toastBg = this.makePanel(root, 'ToastBg', 640, 40, new Color(22, 26, 18, 246), 0, -196, new Color(196, 168, 84, 225), 9);
        this.toastLbl = this.makeLabel(this.toastBg, '', 15, new Color(246, 218, 138, 255), 0, 0, 610, true);
        this.toastBg.active = false;
    }

    private buildResult(root: Node, callbacks: UICallbacks) {
        this.resultOverlay = this.makePanel(root, 'ResultOverlay', 1280, 720, new Color(5, 6, 4, 215), 0, 0, undefined, 0);
        this.bindTap(this.resultOverlay, () => {}, true);
        this.winGlow = this.makePanel(this.resultOverlay, 'WinGlow', 700, 452, new Color(232, 150, 60, 60), 0, 0, new Color(240, 160, 70, 255), 16);
        this.loseGlow = this.makePanel(this.resultOverlay, 'LoseGlow', 700, 452, new Color(70, 74, 78, 60), 0, 0, new Color(140, 146, 150, 255), 16);
        this.resultPanel = this.makePanel(this.resultOverlay, 'ResultPanel', 660, 420, new Color(38, 28, 18, 253), 0, 0, COLORS.bone, 12);
        this.makePanel(this.resultPanel, 'ResultInset', 634, 394, new Color(24, 22, 17, 255), 0, 0, new Color(103, 91, 51, 255), 9);
        this.resultLbl = this.makeLabel(this.resultPanel, '大获全胜', 38, COLORS.brassLight, 0, 148, 560, true);
        this.makeLabel(this.resultPanel, '哥布林营地 · 战报', 11, new Color(150, 140, 108, 255), 0, 116, 400);

        // 数据区:2×2 网格 + 十字分隔线,填满面板中部,不留大片空洞
        const statNames = ['获得灵魂', '击杀数', '城墙耐久', '累计灵魂'];
        const statPos = [[-152, 54], [152, 54], [-152, -30], [152, -30]];
        this.resultStatLbls = [];
        for (let i = 0; i < 4; i++) {
            const big = i === 0;
            const sx = statPos[i][0];
            const sy = statPos[i][1];
            this.makeLabel(this.resultPanel, statNames[i], 12, COLORS.boneDim, sx, sy + (big ? 30 : 24), 220, true);
            this.resultStatLbls.push(
                this.makeLabel(this.resultPanel, '0', big ? 36 : 24, big ? COLORS.soul : COLORS.bone, sx, sy - (big ? 8 : 2), 220, true),
            );
        }
        const divG = new Node('ResultDivider');
        divG.layer = Layers.Enum.UI_2D;
        divG.addComponent(UITransform).setContentSize(500, 180);
        divG.setPosition(0, 12, 0);
        const dg = divG.addComponent(Graphics);
        dg.strokeColor = new Color(126, 108, 66, 220);
        dg.lineWidth = 1.4;
        dg.moveTo(-248, 0);
        dg.lineTo(248, 0);
        dg.moveTo(0, -86);
        dg.lineTo(0, 84);
        dg.stroke();
        // 水平线两端各加一个小菱形,让战报区有"木牌刻线"的收口
        dg.fillColor = new Color(146, 124, 74, 230);
        for (const dx of [-248, 248]) {
            dg.moveTo(dx - 4, 0);
            dg.lineTo(dx, 4);
            dg.lineTo(dx + 4, 0);
            dg.lineTo(dx, -4);
            dg.close();
            dg.fill();
        }
        this.resultPanel.addChild(divG);

        const btnDefs: [string, number][] = [
            ['继续', -212],
            ['重试', 0],
            ['返回天赋树', 212],
        ];
        this.resultBtnNodes = [];
        this.resultBtnLabels = [];
        this.resultActions = [null, null, null];
        btnDefs.forEach((d, i) => {
            const btn = this.makePanel(this.resultPanel, 'ResultBtn' + i, 184, 54, new Color(58, 50, 33, 255), d[1], -152, COLORS.brassLight, 8);
            const lbl = this.makeLabel(btn, d[0], 19, new Color(255, 255, 234, 255), 0, 0, 164, true);
            this.bindTap(btn, () => {
                const act = this.resultActions[i];
                if (act) act();
            }, true);
            this.addBtnFx(btn);
            this.resultBtnNodes.push(btn);
            this.resultBtnLabels.push(lbl);
        });
        this.resultOverlay.active = false;
    }

    private buildPausePanel(root: Node, callbacks: UICallbacks) {
        this.pauseRoot = this.makePanel(root, 'PauseShade', 1280, 720, new Color(5, 7, 5, 140), 0, 0, undefined, 0);
        this.bindTap(this.pauseRoot, () => {}, true);
        this.pausePanel = this.makePanel(this.pauseRoot, 'PausePanel', 400, 320, new Color(44, 31, 19, 253), 150, 0, COLORS.bone, 12);
        this.makePanel(this.pausePanel, 'PauseInset', 374, 294, new Color(26, 21, 15, 255), 0, 0, new Color(103, 91, 51, 255), 9);
        this.makeLabel(this.pausePanel, '暂 停', 32, COLORS.bone, 0, 116, 300, true);
        this.makeLabel(this.pausePanel, '编队与技能仍然可用', 11, COLORS.boneDim, 0, 88, 300);
        const items: [string, number, boolean, () => void][] = [
            ['继续', 40, true, () => callbacks.onResume && callbacks.onResume()],
            ['重新开始', -24, false, () => callbacks.onRestartMatch()],
            ['返回主界面', -88, false, () => callbacks.onExitToMenu && callbacks.onExitToMenu()],
        ];
        for (const it of items) {
            const border = it[2] ? new Color(124, 231, 177, 255) : COLORS.brassLight;
            const btn = this.makePanel(
                this.pausePanel,
                'PauseBtn',
                268,
                50,
                it[2] ? new Color(44, 76, 56, 255) : new Color(58, 50, 33, 255),
                0,
                it[1],
                border,
                8,
            );
            this.makeLabel(btn, it[0], 18, new Color(255, 255, 234, 255), 0, 0, 230, true);
            this.bindTap(btn, it[3], true);
            this.addBtnFx(btn);
        }
        this.pauseRoot.active = false;
    }

    private animatePause(show: boolean) {
        const op = this.pauseRoot.getComponent(CcUIOpacity) || this.pauseRoot.addComponent(CcUIOpacity);
        if (show) {
            this.pauseRoot.active = true;
            op.opacity = 0;
            ccTween(op).to(0.28, { opacity: 255 }).start();
            const o = { v: 0.9 };
            this.pausePanel.setScale(0.9, 0.9, 1);
            ccTween(o).to(0.2, { v: 1 }, { onUpdate: () => this.pausePanel.setScale(o.v, o.v, 1) }).start();
        } else {
            ccTween(op).to(0.25, { opacity: 0 }).call(() => {
                if (!this.pauseShown) this.pauseRoot.active = false;
            }).start();
        }
    }

    // ---------------------------------------------------------------- 图标绘制

    private drawUnitIcon(g: Graphics, id: UnitId, color: Color) {
        g.clear();
        g.strokeColor = color;
        g.fillColor = new Color(color.r, color.g, color.b, 60);
        g.lineWidth = 2.6;
        if (id === 'archer') {
            g.arc(1, 0, 13, -1.15, 1.15, false);
            g.stroke();
            g.moveTo(-9, -13);
            g.lineTo(-9, 13);
            g.stroke();
            g.moveTo(1, 0);
            g.lineTo(14, 0);
            g.stroke();
            g.moveTo(14, 0);
            g.lineTo(9, 4);
            g.moveTo(14, 0);
            g.lineTo(9, -4);
            g.stroke();
            return;
        }
        if (id === 'shield') {
            g.moveTo(0, 15);
            g.lineTo(13, 8);
            g.lineTo(10, -10);
            g.lineTo(0, -16);
            g.lineTo(-10, -10);
            g.lineTo(-13, 8);
            g.close();
            g.fill();
            g.stroke();
            g.moveTo(0, 10);
            g.lineTo(0, -9);
            g.stroke();
            return;
        }
        if (id === 'pyro') {
            g.moveTo(0, 15);
            g.bezierCurveTo(12, 5, 9, -4, 2, -15);
            g.bezierCurveTo(1, -4, -11, -1, -9, 7);
            g.bezierCurveTo(-8, 12, -3, 14, 0, 15);
            g.close();
            g.fill();
            g.stroke();
            g.fillColor = COLORS.brassLight;
            g.circle(1, -1, 4);
            g.fill();
            return;
        }
        if (id === 'tyrant') {
            g.moveTo(-14, 7);
            g.lineTo(-10, -9);
            g.lineTo(-3, 1);
            g.lineTo(0, -13);
            g.lineTo(4, 1);
            g.lineTo(11, -9);
            g.lineTo(14, 7);
            g.close();
            g.fill();
            g.stroke();
            g.moveTo(-12, 12);
            g.lineTo(12, 12);
            g.stroke();
            return;
        }
        if (id === 'spear') {
            g.moveTo(-12, -14);
            g.lineTo(9, 10);
            g.stroke();
            g.moveTo(9, 10);
            g.lineTo(14, 7);
            g.lineTo(11, 15);
            g.close();
            g.fill();
            g.stroke();
            g.moveTo(-13, 9);
            g.lineTo(-6, 1);
            g.stroke();
            return;
        }
        if (id === 'assassin') {
            g.moveTo(-11, -13);
            g.lineTo(9, 8);
            g.lineTo(13, 3);
            g.lineTo(-3, -15);
            g.close();
            g.fill();
            g.stroke();
            g.moveTo(-13, 8);
            g.lineTo(-6, 15);
            g.stroke();
            return;
        }
        if (id === 'shaman') {
            g.moveTo(-9, -15);
            g.lineTo(-2, 15);
            g.stroke();
            g.circle(-2, 13, 7);
            g.fill();
            g.stroke();
            g.moveTo(-12, -3);
            g.lineTo(-5, -9);
            g.stroke();
            return;
        }
        // 近战:狼牙棒
        g.moveTo(-10, -14);
        g.lineTo(7, 8);
        g.stroke();
        g.fillColor = new Color(color.r, color.g, color.b, 150);
        g.circle(9, 10, 8);
        g.fill();
        g.stroke();
        for (let i = 0; i < 4; i++) {
            const a = i * Math.PI / 2 + 0.35;
            g.moveTo(9 + Math.cos(a) * 8, 10 + Math.sin(a) * 8);
            g.lineTo(9 + Math.cos(a) * 13, 10 + Math.sin(a) * 13);
            g.stroke();
        }
    }

    // ---------------------------------------------------------------- 天赋树

    private drawSkillIcon(g: Graphics, id: SkillNodeId, color: Color) {
        g.clear();
        g.strokeColor = color;
        g.fillColor = new Color(color.r, color.g, color.b, 54);
        g.lineWidth = 2.2;
        if (id === 'shiny' || id === 'bounty') {
            g.circle(-5, 5, 7);
            g.fill();
            g.stroke();
            g.circle(6, -4, 7);
            g.fill();
            g.stroke();
            return;
        }
        if (id === 'hoard') {
            g.moveTo(-9, 8);
            g.lineTo(-12, -8);
            g.lineTo(12, -8);
            g.lineTo(9, 8);
            g.close();
            g.fill();
            g.stroke();
            return;
        }
        if (id === 'warband') {
            g.moveTo(-14, 0);
            g.lineTo(0, 12);
            g.lineTo(14, 0);
            g.stroke();
            g.roundRect(-12, -11, 24, 11, 2);
            g.fill();
            g.stroke();
            return;
        }
        if (id === 'mushroom' || id === 'shaman') {
            g.arc(0, 4, 13, 0, Math.PI, false);
            g.fill();
            g.stroke();
            g.roundRect(-4, -13, 8, 14, 4);
            g.fill();
            g.stroke();
            return;
        }
        if (id === 'banner') {
            g.moveTo(-9, 14);
            g.lineTo(-9, -14);
            g.stroke();
            g.moveTo(-8, 11);
            g.lineTo(12, 8);
            g.lineTo(8, 1);
            g.lineTo(12, -7);
            g.lineTo(-8, -4);
            g.close();
            g.fill();
            g.stroke();
            return;
        }
        if (id === 'tyrant') {
            g.moveTo(-13, 8);
            g.lineTo(-9, -9);
            g.lineTo(-3, 1);
            g.lineTo(0, -13);
            g.lineTo(4, 1);
            g.lineTo(10, -9);
            g.lineTo(13, 8);
            g.close();
            g.fill();
            g.stroke();
            return;
        }
        if (id === 'teeth') {
            g.moveTo(-12, 10);
            g.lineTo(-7, -12);
            g.lineTo(-2, 8);
            g.close();
            g.fill();
            g.stroke();
            g.moveTo(2, 8);
            g.lineTo(7, -12);
            g.lineTo(12, 10);
            g.close();
            g.fill();
            g.stroke();
            return;
        }
        if (id === 'swift') {
            g.moveTo(-11, 3);
            g.lineTo(-1, 3);
            g.lineTo(1, -9);
            g.lineTo(11, -9);
            g.lineTo(8, 2);
            g.lineTo(13, 4);
            g.lineTo(9, 12);
            g.lineTo(-7, 12);
            g.lineTo(-11, 7);
            g.close();
            g.fill();
            g.stroke();
            return;
        }
        if (id === 'drum') {
            g.moveTo(-12, 8);
            g.lineTo(-12, -8);
            g.lineTo(12, -8);
            g.lineTo(12, 8);
            g.close();
            g.fill();
            g.stroke();
            g.moveTo(-16, 13);
            g.lineTo(-8, 4);
            g.moveTo(16, 13);
            g.lineTo(8, 4);
            g.stroke();
            return;
        }
        g.moveTo(0, 14);
        g.lineTo(12, 8);
        g.lineTo(9, -9);
        g.lineTo(0, -14);
        g.lineTo(-9, -9);
        g.lineTo(-12, 8);
        g.close();
        g.fill();
        g.stroke();
    }

    private buildSkillTree(root: Node, callbacks: UICallbacks) {
        const overlay = this.makePanel(root, 'SkillTreeOverlay', 1280, 720, new Color(7, 10, 7, 220), 0, 0, undefined, 0);
        this.bindTap(overlay, () => {}, true);

        const board = this.makePanel(overlay, 'SkillTreeBoard', 1214, 654, new Color(40, 30, 19, 254), 0, 0, COLORS.brass, 13);
        this.makePanel(board, 'BoardInset', 1188, 628, new Color(28, 29, 22, 255), 0, 0, new Color(89, 91, 54, 255), 10);

        const grain = new Node('WoodGrain');
        grain.layer = Layers.Enum.UI_2D;
        grain.addComponent(UITransform).setContentSize(1140, 560);
        board.addChild(grain);
        const gg = grain.addComponent(Graphics);
        for (let i = -560; i < 560; i += 78) {
            gg.strokeColor = new Color(66, 56, 36, 150);
            gg.lineWidth = 1.4;
            gg.moveTo(i, -294);
            gg.bezierCurveTo(i + 14, -150, i - 11, 40, i + 15, 294);
            gg.stroke();
        }

        const titleRibbon = this.makePanel(board, 'TitleRibbon', 620, 61, new Color(64, 46, 27, 255), 0, 279, COLORS.brass, 9);
        this.makeLabel(titleRibbon, '哥布林灵魂图腾', 26, COLORS.brassLight, 0, 8, 560, true);
        this.makeLabel(titleRibbon, '用抢来的灵魂，把下一场仗打得更离谱', 11, COLORS.boneDim, 0, -18, 500);

        this.makeCrest(board, -560, 280, 27, new Color(74, 104, 56, 255), COLORS.brass);
        this.makeLabel(board, '魂', 18, COLORS.bone, -560, 280, 40, true);
        this.skillSoulLbl = this.makeLabel(board, '可用 0', 15, COLORS.soul, -455, 280, 150, true);
        this.skillTotalLbl = this.makeLabel(board, '累计 0', 12, COLORS.boneDim, 474, 280, 120);

        const closeBtn = this.makePanel(board, 'SkillClose', 58, 39, new Color(124, 50, 40, 255), 556, 280, new Color(236, 141, 107, 255), 7);
        this.makeLabel(closeBtn, '关闭', 13, new Color(255, 239, 218, 255), 0, 0, 52, true);
        this.bindTap(closeBtn, () => callbacks.onCloseSkillTree(), true);

        (['loot', 'tribe', 'war'] as SkillBranch[]).forEach((branch, idx) => {
            const theme = BRANCH_THEME[branch];
            const x = -386 + idx * 386;
            const plaque = this.makePanel(board, `Branch_${branch}`, 300, 44, theme.dark, x, 206, theme.color, 7);
            this.makeLabel(plaque, theme.title, 18, new Color(245, 242, 219, 255), 0, 8, 260, true);
            this.makeLabel(plaque, theme.subtitle, 10, new Color(theme.color.r, theme.color.g, theme.color.b, 210), 0, -12, 260);
        });

        const linksNode = new Node('SkillLinks');
        linksNode.layer = Layers.Enum.UI_2D;
        linksNode.addComponent(UITransform).setContentSize(1140, 460);
        board.addChild(linksNode);
        const links = linksNode.addComponent(Graphics);

        for (const node of SKILL_NODES) {
            const theme = BRANCH_THEME[node.branch];
            for (const requirement of node.requires) {
                const required = SKILL_NODE_MAP[requirement.id];
                const fromX = -386 + required.column * 386;
                const fromY = 146 - required.row * 104;
                const toX = -386 + node.column * 386;
                const toY = 146 - node.row * 104;
                links.strokeColor = new Color(14, 13, 10, 245);
                links.lineWidth = 11;
                links.moveTo(fromX, fromY - 33);
                links.lineTo(toX, toY + 33);
                links.stroke();
                links.strokeColor = new Color(theme.color.r, theme.color.g, theme.color.b, 165);
                links.lineWidth = 4;
                links.moveTo(fromX, fromY - 33);
                links.lineTo(toX, toY + 33);
                links.stroke();
                // 连接点上的小菱形,读起来像图腾刻痕而不是清单
                links.fillColor = new Color(theme.color.r, theme.color.g, theme.color.b, 200);
                const my = (fromY - 33 + toY + 33) / 2;
                links.moveTo(fromX - 5, my);
                links.lineTo(fromX, my + 5);
                links.lineTo(fromX + 5, my);
                links.lineTo(fromX, my - 5);
                links.close();
                links.fill();
            }
        }

        for (const node of SKILL_NODES) {
            const x = -386 + node.column * 386;
            const y = 146 - node.row * 104;
            const card = this.makePanel(board, `Skill_${node.id}`, 304, 66, new Color(44, 43, 30, 255), x, y, new Color(93, 91, 65, 255), 8);
            const bg = card.getComponent(Graphics)!;

            const iconNode = this.makeCrest(card, -120, 0, 26, new Color(57, 57, 38, 255), new Color(112, 104, 67, 255));
            const iconBg = iconNode.getComponent(Graphics)!;
            const iconDrawNode = new Node('SkillIconDraw');
            iconDrawNode.layer = Layers.Enum.UI_2D;
            iconDrawNode.addComponent(UITransform).setContentSize(52, 52);
            const iconG = iconDrawNode.addComponent(Graphics);
            iconNode.addChild(iconDrawNode);
            const theme = BRANCH_THEME[node.branch];
            this.drawSkillIcon(iconG, node.id, theme.color);
            const iconLbl = this.makeLabel(card, '', 1, new Color(0, 0, 0, 0), 0, 0, 1);
            const nameLbl = this.makeLabel(card, node.name, 16, new Color(238, 231, 201, 255), -15, 18, 176, true);
            const descLbl = this.makeLabel(card, node.description, 10, new Color(171, 164, 137, 255), -15, -4, 180);
            const levelLbl = this.makeLabel(card, '0/3', 10, theme.color, 112, 19, 44, true);
            const stateLbl = this.makeLabel(card, '', 9, COLORS.boneDim, 62, -20, 138);

            this.skillRefs[node.id] = { root: card, bg, iconBg, iconLbl, nameLbl, descLbl, levelLbl, stateLbl };
            this.bindTap(card, () => callbacks.onUpgradeSkill(node.id), true);
        }

        const footer = this.makePanel(board, 'SkillFooter', 1040, 33, new Color(24, 25, 18, 230), 0, -274, undefined, 6);
        this.skillHintLbl = this.makeLabel(
            footer,
            '战场里每只倒下的敌人都会留下灵魂；点亮的图腾会立刻作用到下一波。',
            11,
            COLORS.boneDim,
            0,
            0,
            1000,
        );
        this.skillPanel = overlay;
        overlay.active = false;
    }

    /** 结算按钮固定为 继续/重试/返回天赋树;胜利时"继续"最大,失败时"重试"最大 */
    private applyResultActions(win: boolean, lose: boolean) {
        const cb = this.callbacks;
        if (!cb) return;
        const sets: [string, null | (() => void)][] = win
            ? [
                  ['继续', cb.onNextStage || cb.onRestartMatch],
                  ['重试', cb.onRestartMatch],
                  ['返回天赋树', cb.onOpenSkillTree],
              ]
            : [
                  ['继续', cb.onExitToMenu || cb.onRestartMatch],
                  ['重试', cb.onRestartMatch],
                  ['返回天赋树', cb.onOpenSkillTree],
              ];
        sets.forEach((s, i) => {
            this.resultActions[i] = s[1];
            if (this.resultBtnLabels[i]) this.resultBtnLabels[i].string = s[0];
        });
    }

    private renderSkillTree(snap: UISnapshot) {
        this.skillSoulLbl.string = `可用  ${snap.souls}`;
        this.skillTotalLbl.string = `累计  ${snap.totalSoulsEarned}`;
        this.skillHintLbl.string = snap.toastMessage || '战场里每只倒下的敌人都会留下灵魂；点亮的图腾会立刻作用到下一波。';
        this.skillHintLbl.color = snap.toastMessage ? new Color(245, 207, 112, 255) : COLORS.boneDim;

        for (const skill of snap.skillNodes) {
            const ref = this.skillRefs[skill.id];
            if (!ref) continue;
            const theme = BRANCH_THEME[skill.branch];
            const maxed = skill.level >= skill.maxLevel;
            const fill = skill.locked
                ? new Color(33, 34, 28, 255)
                : maxed
                    ? new Color(theme.dark.r, theme.dark.g, theme.dark.b, 238)
                    : new Color(46, 47, 32, 255);
            const border = skill.locked
                ? new Color(72, 70, 59, 235)
                : maxed
                    ? COLORS.brassLight
                    : skill.canBuy
                        ? theme.color
                        : new Color(theme.color.r, theme.color.g, theme.color.b, 150);

            this.paintPanel(ref.bg, 304, 72, fill, border, 8);
            ref.iconBg.clear();
            ref.iconBg.fillColor = new Color(21, 21, 16, 230);
            ref.iconBg.circle(0, 0, 25);
            ref.iconBg.fill();
            ref.iconBg.strokeColor = border;
            ref.iconBg.lineWidth = 2;
            ref.iconBg.circle(0, 0, 24);
            ref.iconBg.stroke();

            ref.nameLbl.string = skill.name;
            ref.nameLbl.color = skill.locked ? new Color(133, 130, 114, 255) : new Color(238, 231, 201, 255);
            ref.descLbl.string = skill.description;
            ref.descLbl.color = skill.locked ? new Color(101, 99, 87, 255) : new Color(171, 164, 137, 255);
            ref.levelLbl.string = `${skill.level}/${skill.maxLevel}`;
            ref.levelLbl.color = skill.locked ? new Color(102, 100, 88, 255) : theme.color;

            if (skill.locked) {
                ref.stateLbl.string = skill.requirementText || '尚未解锁';
                ref.stateLbl.color = new Color(133, 125, 105, 255);
            } else if (maxed) {
                ref.stateLbl.string = '已点满';
                ref.stateLbl.color = COLORS.soul;
            } else if (skill.canBuy) {
                ref.stateLbl.string = `花费 ${skill.cost} 灵魂 · 点击升级`;
                ref.stateLbl.color = COLORS.brassLight;
            } else {
                ref.stateLbl.string = `还差 ${Math.max(0, skill.cost - snap.souls)} 灵魂`;
                ref.stateLbl.color = new Color(198, 131, 105, 255);
            }
        }
    }

    // ---------------------------------------------------------------- 渲染

    private renderSkillButtons(snap: UISnapshot) {
        for (const ref of this.skillButtons) {
            const state = snap.skills.find((s) => s.id === ref.id);
            const def = ACTIVE_SKILLS.find((s) => s.id === ref.id);
            if (!state || !def) continue;
            const ratio = state.cooldown > 0 ? state.cooldownLeft / state.cooldown : 0;
            const g = ref.ring;
            g.clear();
            if (ratio > 0.001) {
                // 冷却遮罩:从下往上收的暗色扇形 + 顺时针冷却环
                g.fillColor = new Color(8, 9, 7, 165);
                g.moveTo(0, 0);
                const start = -Math.PI / 2;
                const end = start + Math.PI * 2 * ratio;
                g.arc(0, 0, 27, start, end, true);
                g.close();
                g.fill();
                g.strokeColor = new Color(198, 168, 96, 220);
                g.lineWidth = 2.6;
                g.arc(0, 0, 28, start, end, true);
                g.stroke();
                ref.cdLbl.string = String(Math.ceil(state.cooldownLeft));
                ref.cdLbl.node.active = true;
            } else {
                ref.cdLbl.string = '';
                ref.cdLbl.node.active = false;
            }
            const ready = state.ready;
            const iconScale = ready ? 1 + Math.max(0, Math.sin(Date.now() / 320)) * 0.05 : 0.9;
            ref.iconNode.setScale(iconScale, iconScale, 1);
            ref.flash.active = ready && ratio <= 0.001;
            const fop = ref.flash.getComponent(CcUIOpacity) || ref.flash.addComponent(CcUIOpacity);
            if (ready) {
                fop.opacity = 120 + Math.round(Math.sin(Date.now() / 320) * 60);
            }
        }
    }

    render(snap: UISnapshot) {
        if (!this.canvasNode) return;
        this.fitUiRoot();

        this.menuRoot.active = snap.menuOpen;
        this.hudRoot.active = !snap.menuOpen;
        if (snap.menuOpen) {
            this.menuSoulLbl.string = String(snap.souls);
            this.menuStageLbl.string = `已通关 ${Math.max(0, snap.stage - 1)} 关 · 当前第 ${snap.stage} 关`;
            this.menuVolumeLbl.string = snap.volumeOn ? '音' : '静';
            this.menuVolumeLbl.color = snap.volumeOn ? COLORS.bone : new Color(140, 132, 108, 255);
        }

        const lRatio = snap.leftBaseMaxHp > 0 ? snap.leftBaseHp / snap.leftBaseMaxHp : 0;
        this.leftHpLbl.string = `${snap.leftBaseHp}`;
        const lowHp = lRatio < 0.3;
        this.drawProgressBar(
            this.leftHpFill,
            320,
            15,
            lRatio,
            lowHp ? new Color(240, 100, 40, 255) : new Color(126, 176, 96, 255),
        );
        this.leftHpFill.node.setPosition(lowHp ? (Math.random() - 0.5) * 2.6 : 0, lowHp ? (Math.random() - 0.5) * 1.6 : 0, 0);
        this.drawProgressBar(
            this.waveBarFill,
            320,
            6,
            1 - snap.waveCountdown / BATTLE_RULES.waveIntervalSec,
            new Color(239, 193, 74, 255),
        );

        const sec = Math.max(0, Math.ceil(snap.matchTimeRemaining));
        const mm = sec / 60 >= 10 ? `${Math.floor(sec / 60)}` : `0${Math.floor(sec / 60)}`;
        const ss = sec % 60 >= 10 ? `${sec % 60}` : `0${sec % 60}`;
        this.timerLbl.string = snap.isOvertime ? `加时 ${mm}:${ss}` : `${mm}:${ss}`;
        this.waveLbl.string = `第 ${snap.waveNumber} 波 · 下波 ${Math.ceil(snap.waveCountdown)}s`;

        this.coinLbl.string = String(snap.waveBudgetRemaining);
        this.killLbl.string = String(snap.kills);
        if (this.coinBump > 0) {
            this.coinBump = Math.max(0, this.coinBump - 0.12);
            const s = 1 + this.coinBump * 0.16;
            this.coinLbl.node.setScale(s, s, 1);
        }
        this.statusLbl.string =
            `兵力 ${snap.currentPopulation}+${snap.queuedPopulation}/${snap.maxPopulation}` +
            ` · 军资 ${snap.waveBudgetRemaining}/${snap.waveBudgetMax}`;

        this.toastBg.active = Boolean(snap.toastMessage) && !snap.menuOpen;
        this.toastLbl.string = snap.toastMessage;

        // 编队栏:只有真的排了兵才出现,高度随行数收缩,避免空面板挡住战场
        let visibleRows = 0;
        for (const row of this.formationRows) {
            const card = snap.cards.find((c) => c.id === row.id);
            const count = card ? card.queued : 0;
            if (count <= 0) {
                row.root.active = false;
                continue;
            }
            row.root.active = true;
            row.root.setPosition(0, -72 - visibleRows * 40, 0);
            row.countLbl.string = `x${count}`;
            visibleRows++;
        }
        const railVisible = visibleRows > 0 && !snap.menuOpen;
        this.formationRail.active = railVisible;
        if (railVisible && visibleRows !== this.formationRowsShown) {
            this.formationRowsShown = visibleRows;
            this.resizeFormationRail(visibleRows);
        } else if (!railVisible) {
            this.formationRowsShown = 0;
        }

        // 建造栏:卡槽常驻,未解锁的显示解锁关卡,不留空洞
        const cardById = new Map<string, UnitCardSnapshot>();
        for (const c of snap.cards) cardById.set(c.id as string, c);
        for (const id of Object.keys(this.cardRefs)) {
            const ref = this.cardRefs[id];
            const c = cardById.get(id);
            if (!c) {
                const unlockStage = UNLOCK_SCHEDULE[id as UnitId].left;
                ref.costLbl.string = '未解锁';
                ref.costLbl.color = new Color(146, 138, 112, 255);
                ref.queueLbl.string = 'x0';
                ref.lvLbl.string = '-';
                ref.dimMask.active = true;
                ref.dimLbl.string = `第 ${unlockStage} 关解锁`;
                continue;
            }
            ref.costLbl.string = `耗 ${c.pop}`;
            ref.costLbl.color = c.canDeploy ? COLORS.gold : new Color(200, 120, 96, 255);
            ref.queueLbl.string = `x${c.queued}`;
            ref.lvLbl.string = c.level >= UPGRADE_CONFIG.maxLevel ? 'MAX' : `Lv${c.level}`;
            ref.dimMask.active = !c.canDeploy;
            if (!c.canDeploy) {
                ref.dimLbl.string = c.remaining <= 0 ? '本波已满' : '军资不足';
            }
        }

        this.renderSkillButtons(snap);

        const showPause = snap.paused && !snap.resultText && !snap.menuOpen;
        if (showPause !== this.pauseShown) {
            this.pauseShown = showPause;
            this.animatePause(showPause);
        }

        if (snap.resultText) {
            const win = snap.outcome === 'left_win';
            const lose = snap.outcome === 'right_win';
            this.resultOverlay.active = true;
            this.winGlow.active = win;
            this.loseGlow.active = lose;
            this.resultLbl.string = win ? '大获全胜' : lose ? '城墙陷落' : '势均力敌';
            this.resultLbl.color = win ? COLORS.brassLight : new Color(190, 196, 200, 255);
            const wallPct = snap.leftBaseMaxHp > 0 ? Math.round(Math.max(0, snap.leftBaseHp) / snap.leftBaseMaxHp * 100) : 0;
            this.resultStatLbls[1].string = String(snap.kills);
            this.resultStatLbls[2].string = wallPct + '%';
            this.resultStatLbls[3].string = String(snap.totalSoulsEarned);
            if (!this.resultShown) {
                this.resultShown = true;
                this.applyResultActions(win, lose);
                const scales = [win ? 1.12 : 1, win ? 1 : 1.12, 1];
                this.resultBtnNodes.forEach((n, i) => {
                    (n as any).__base = scales[i];
                    n.setScale(scales[i], scales[i], 1);
                });
                const o = { v: 0 };
                const target = snap.resultSoulReward;
                this.resultStatLbls[0].string = '+0';
                ccTween(o).to(0.9, { v: target }, { onUpdate: () => { this.resultStatLbls[0].string = '+' + Math.floor(o.v); } }).start();
                const pop = { v: 0.88 };
                this.resultPanel.setScale(0.88, 0.88, 1);
                ccTween(pop).to(0.22, { v: 1 }, { onUpdate: () => this.resultPanel.setScale(pop.v, pop.v, 1) }).start();
            }
        } else {
            this.resultOverlay.active = false;
            this.resultShown = false;
        }

        this.skillPanel.active = snap.skillTreeOpen;
        if (snap.skillTreeOpen) this.renderSkillTree(snap);

        const setVal = (i: number, on: boolean, text: string) => {
            const lbl = this.settingsValueLbls[i];
            if (!lbl) return;
            lbl.string = text;
            lbl.color = on ? COLORS.soul : new Color(140, 132, 108, 255);
        };
        setVal(0, snap.volumeOn, snap.volumeOn ? '开' : '关');
        const qNames = ['低', '中', '高'];
        setVal(1, snap.vfxQuality > 0, qNames[Math.max(0, Math.min(2, snap.vfxQuality))]);
        setVal(2, snap.damageTextOn, snap.damageTextOn ? '开' : '关');
    }
}
