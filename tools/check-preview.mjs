import { writeFileSync, statSync } from 'node:fs';

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const targets = await (await fetch('http://127.0.0.1:9222/json')).json();
const page = targets.find((target) => target.type === 'page' && target.url.includes('4173'));
if (!page) throw new Error('Preview page not found');

const ws = new WebSocket(page.webSocketDebuggerUrl);
let sequence = 0;
const pending = new Map();
const events = [];

ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (message.id && pending.has(message.id)) {
        pending.get(message.id)(message);
        pending.delete(message.id);
        return;
    }
    if (message.method) events.push(message);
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
await command('Log.enable');
await command('Page.enable');
await command('Page.reload', { ignoreCache: true });
await sleep(9000);

const info = await command('Runtime.evaluate', {
    expression: `(() => {
        const canvas = document.querySelector('canvas');
        return {
            title: document.title,
            bodyText: document.body.innerText.slice(0, 300),
            canvas: canvas ? {
                width: canvas.width,
                height: canvas.height,
                clientWidth: canvas.clientWidth,
                clientHeight: canvas.clientHeight,
            } : null,
            canvasVisible: canvas ? getComputedStyle(canvas).display !== 'none' : false,
            metrics: globalThis.__goblinMetrics ? globalThis.__goblinMetrics() : null,
        };
    })()`,
    returnByValue: true,
});
console.log('INFO', JSON.stringify(info.result?.result?.value, null, 2));

const relevantEvents = events
    .filter((event) => (
        event.method === 'Runtime.exceptionThrown'
        || event.method === 'Log.entryAdded'
        || event.method === 'Runtime.consoleAPICalled'
    ))
    .map((event) => ({
        method: event.method,
        level: event.params?.entry?.level,
        text: event.params?.entry?.text,
        exception: event.params?.exceptionDetails?.text,
        args: event.params?.args?.map((arg) => arg.value || arg.description),
    }));
console.log('EVENTS', JSON.stringify(relevantEvents.slice(-30), null, 2));

const shot = await command('Page.captureScreenshot', {
    format: 'png',
    captureBeyondViewport: false,
});
writeFileSync('/tmp/goblin-live.png', Buffer.from(shot.result.data, 'base64'));
console.log('SHOT', statSync('/tmp/goblin-live.png').size);

ws.close();
