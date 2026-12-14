const music = document.querySelector('#music');
const enableMusic = document.querySelector('#enable-music');
async function playMusic() {
  try {
    await music.play();
    enableMusic.hidden = true;
  } catch (error) {
    if (error.name === 'NotAllowedError') enableMusic.hidden = false;
  }
}
enableMusic.onclick = playMusic;
addEventListener('pagehide', () => music.pause());
playMusic();
