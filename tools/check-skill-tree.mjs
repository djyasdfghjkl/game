import { writeFileSync, statSync } from 'node:fs';

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const targets = await (await fetch('http://127.0.0.1:9222/json')).json();
const page = targets.find((target) => target.type === 'page' && target.url.includes('4173'));
if (!page) throw new Error('Preview page not found');

const ws = new WebSocket(page.webSocketDebuggerUrl);
let sequence = 0;
const pending = new Map();

ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (message.id && pending.has(message.id)) {
        pending.get(message.id)(message);
        pending.delete(message.id);
    }
};
await new Promise((resolve, reject) => {
    ws.onopen = resolve;
    ws.onerror = reject;
});

const command = (method, params = {}) => new Promise((resolve) => {
    const id = ++sequence;
    pending.set(id, resolve);
    ws.send(JSON.stringify({ id, method, params }));
});

await command('Runtime.enable');
await command('Page.enable');

const click = async (x, y) => {
    await command('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1 });
    await command('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', clickCount: 1 });
};

await command('Page.reload', { ignoreCache: true });
await sleep(4200);
await click(640, 101);
await sleep(1200);

const shot = await command('Page.captureScreenshot', {
    format: 'png',
    captureBeyondViewport: false,
});
writeFileSync('/tmp/goblin-skill-tree.png', Buffer.from(shot.result.data, 'base64'));
console.log('SHOT', statSync('/tmp/goblin-skill-tree.png').size);

await click(301, 190);
await sleep(900);
const upgraded = await command('Page.captureScreenshot', {
    format: 'png',
    captureBeyondViewport: false,
});
writeFileSync('/tmp/goblin-skill-upgrade.png', Buffer.from(upgraded.result.data, 'base64'));
console.log('UPGRADE_SHOT', statSync('/tmp/goblin-skill-upgrade.png').size);
ws.close();
