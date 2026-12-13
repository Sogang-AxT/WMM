const inputs = [...document.querySelectorAll('input')];
const error = document.querySelector('#error');
const locked = new Set();
const fields = player => inputs.slice((player-1)*3, player*3);
const panel = player => document.querySelector('[data-player="' + player + '"]');

function submit(player) {
  if (locked.has(player)) return;
  const date = fields(player).map((input, i) =>
    i && input.value ? input.value.padStart(2, '0') : input.value).join('-');
  return parent.exhibit.confirm(player, date);
}

window.confirmed = (player, date, message) => {
  if (locked.has(player)) return;
  error.textContent = message || '';
  if (message) {
    fields(player).find(input => !input.value)?.focus();
    return;
  }
  locked.add(player);
  fields(player).forEach((input, i) => {
    input.value = date.split('-')[i];
    input.disabled = true;
  });
  panel(player).classList.add('complete');
  panel(player).querySelector('.status').textContent = '입력 완료';
  if (locked.size === 1) {
    document.querySelector('#speech').textContent = '좋구나. 다른 한 분의 생일도 알려주게.';
    fields(3-player)[0].focus();
  }
};
for (const [i, input] of inputs.entries()) {
  const player = i < 3 ? 1 : 2;
  input.oninput = () => {
    input.value = input.value.replace(/\D/g, '').slice(0, input.maxLength);
    error.textContent = '';
    panel(player).querySelector('.status').textContent = '입력 중';
    if (i%3 !== 2 && input.value.length === input.maxLength) inputs[i+1].focus();
  };
  input.onkeydown = e => {
    if (e.key === 'Enter') {
      e.preventDefault();
      submit(player);
    }
  };
}
document.querySelector('#form').onsubmit = async e => {
  e.preventDefault();
  for (const player of [1,2]) {
    if (!locked.has(player) && fields(player).some(input => input.value)) {
      await submit(player);
      if (!locked.has(player)) return;
    }
  }
  if (!locked.size) error.textContent = '생년월일을 입력하세요.';
};

// Independent player fields: eight digits auto-confirm (YYYYMMDD).
window.hardwareDigit = (player, digit) => {
  if (locked.has(player)) return null;
  const fs = fields(player);
  const input = fs.find(field => field.value.length < field.maxLength);
  if (!input) return null;
  input.value += digit;
  input.dispatchEvent(new Event('input'));
  if (fs.every(field => field.value.length === field.maxLength))
    return fs.map(field => field.value).join('-');
  return null;
};
window.clearHardwareBirthday = player => {
  if (locked.has(player)) return;
  fields(player).forEach(field => field.value = '');
  fields(player)[0].focus();
  panel(player).querySelector('.status').textContent = '다시 입력';
};
