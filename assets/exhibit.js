const frame = document.querySelector('#scene');
let scene = '';
let queue = Promise.resolve();

const isMac = /Mac/i.test(navigator.platform);
function handleConsoleShortcut(event) {
  const modifier = isMac ? event.metaKey && !event.ctrlKey : event.ctrlKey && !event.metaKey;
  if (!modifier || event.altKey || event.shiftKey || event.code !== 'KeyT') return;
  event.preventDefault();
  event.stopPropagation();
  if (event.repeat) return;

  if (window.pywebview?.api?.open_console) {
    window.pywebview.api.open_console();
  } else {
    window.open('console.html?browser', 'wmmConsole', 'popup,width=440,height=660')?.focus();
  }
}
window.addEventListener('keydown', handleConsoleShortcut, true);
frame.addEventListener('load', () => {
  frame.contentWindow.addEventListener('keydown', handleConsoleShortcut, true);
});

// 두 컨트롤러가 동시에 보내는 입력도 수신 순서대로 세션에 반영한다.
function enqueue(action) {
  const result = queue.then(action);
  queue = result.catch(error => console.error(error));
  return result;
}
async function openScene(name, page = name + '.html') {
  scene = name;
  const loaded = new Promise(resolve => frame.onload = resolve);
  frame.src = 'scenes/' + page;
  await loaded;
  frame.contentWindow.focus();
  await api().hardware_scene(name);
}
const openMovie = name => openScene(name, 'movie.html?clip=' + name);
async function openBirthdays() {
  await openScene('birthdays');
  frame.contentDocument.querySelector('input').focus();
}
const api = () => window.pywebview.api;
async function confirmNow(player, date, hardwareInput = false) {
  if (scene !== 'birthdays') return;
  const result = await api().confirm(player, date);
  frame.contentWindow.confirmed(player, date, result.error);
  if (result.error && hardwareInput) frame.contentWindow.clearHardwareBirthday(player);
  if (result.animals) {
    await openScene('result');
    frame.contentWindow.showCompatibility(result);
  }
}
window.exhibit = {
  start: () => enqueue(async () => {
    if (scene !== 'intro') return;
    await api().start();
    await openMovie('opening');
  }),
  confirm: (player, date) => enqueue(() => confirmNow(player, date)),
  playDialogue: () => enqueue(async () => {
    if (scene === 'result') await openMovie('dialogue');
  }),
  frenzyFrame: (count, energy) => {
    if (scene === 'frenzy') return api().frenzy_frame(count, energy);
    return Promise.resolve(false);
  },
  movieEnded: name => enqueue(async () => {
    if (scene !== name) return;
    if (name === 'opening') await openBirthdays();
    if (name === 'dialogue') {
      await api().show_result();
      await openScene('touch');
    }
    if (name === 'frenzy') {
      await api().frenzy_end();
      await openMovie('capsule-guide');
    }
    if (name === 'capsule-guide') {
      await openMovie('ending-video');
    }
    if (name === 'ending-video') {
      scene = 'ending';
      await new Promise(resolve => setTimeout(resolve, 3000));
      await openScene('intro');
    }
  }),
  touch: player => enqueue(async () => {
    if (scene !== 'touch') return;
    frame.contentWindow.setSajuTouch(player, true);
    if (await api().touch(player)) {
      await openMovie('frenzy');
    }
  }),
  controllerEvent(line) {
    const parts = line.trim().split(/\s+/);
    const player = Number(parts[1]);
    if (![1,2].includes(player)) return;
    if (parts[0] === 'KEY' && parts.length === 3 && /^[0-9]$/.test(parts[2])) {
      // Record the input scene now, not after a queued movie transition.
      if (scene === 'intro') return this.start();
      if (scene !== 'birthdays') return;
      return enqueue(async () => {
        if (scene !== 'birthdays') return;
        const date = frame.contentWindow.hardwareDigit(player, parts[2]);
        if (date) await confirmNow(player, date, true);
      });
    }
    if (parts[0] === 'BIRTHDAY'  && parts.length === 3) return this.confirm(player, parts[2]);
    if (parts[0] === 'TOUCH' && parts.length === 2 && scene === 'touch') return this.touch(player);
  }
};
async function initialize() {
  await openScene('intro');
  const birthdays = await api().initial_birthdays();
  if (birthdays) {
    await api().start();
    await openBirthdays();
    for (let i=0; i<2; i++) await window.exhibit.confirm(i+1, birthdays[i]);
  }
}
if (window.pywebview?.api) initialize();
else window.addEventListener('pywebviewready', initialize, {once:true});
