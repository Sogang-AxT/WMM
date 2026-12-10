const frame = document.querySelector('#scene');
const ending = document.querySelector('#ending');
let scene = '';
let queue = Promise.resolve();

// 두 컨트롤러가 동시에 보내는 입력도 수신 순서대로 세션에 반영한다.
function enqueue(action) {
  const result = queue.then(action);
  queue = result.catch(error => console.error(error));
  return result;
}
async function openScene(name) {
  scene = name;
  const loaded = new Promise(resolve => frame.onload = resolve);
  frame.src = 'scenes/' + name + '.html';
  await loaded;
  frame.contentWindow.focus();
}
const api = () => window.pywebview.api;
window.exhibit = {
  start: () => enqueue(async () => {
    if (scene !== 'intro' && scene !== 'ending') return;
    ending.hidden = true;
    await api().start();
    await openScene('birthdays');
    frame.contentDocument.querySelector('input').focus();
  }),
  confirm: (player, date) => enqueue(async () => {
    if (scene !== 'birthdays') return;
    const result = await api().confirm(player, date);
    frame.contentWindow.confirmed(player, date, result.error);
    if (result.animals) {
      await openScene('result');
      frame.contentWindow.showCompatibility(result);
    }
  }),
  playDialogue: () => enqueue(async () => {
    if (scene === 'result') await openScene('dialogue');
  }),
  dialogueEnded: () => enqueue(async () => {
    if (scene !== 'dialogue') return;
    await api().show_result();
    await openScene('touch');
  }),
  touch: player => enqueue(async () => {
    if (scene !== 'touch') return;
    frame.contentWindow.setSajuTouch(player, true);
    if (await api().touch(player)) await openScene('gacha');
  }),
  led: level => enqueue(() => scene === 'gacha' && api().led(level)),
  finish: () => enqueue(async () => {
    if (scene !== 'gacha') return;
    await api().finish();
    scene = 'ending';
    ending.hidden = false;
    document.querySelector('#again').focus();
  }),
  controllerEvent(line) {
    const parts = line.trim().split(/\s+/);
    const player = Number(parts[1]);
    if (![1,2].includes(player)) return;
    if (parts[0] === 'BIRTHDAY' && parts.length === 3) return this.confirm(player, parts[2]);
    if (parts[0] === 'TOUCH' && parts.length === 2) return this.touch(player);
  }
};
document.querySelector('#again').onclick = window.exhibit.start;
async function initialize() {
  await openScene('intro');
  const birthdays = await api().initial_birthdays();
  if (birthdays) {
    await window.exhibit.start();
    for (let i=0; i<2; i++) await window.exhibit.confirm(i+1, birthdays[i]);
  }
}
if (window.pywebview?.api) initialize();
else window.addEventListener('pywebviewready', initialize, {once:true});
