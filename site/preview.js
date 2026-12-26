const stage = document.querySelector("[data-stage]");
const sprite = document.querySelector("[data-sprite]");
const playButton = document.querySelector("[data-play]");
const themeButton = document.querySelector("[data-theme]");
const sizeButton = document.querySelector("[data-size]");
const speed = document.querySelector("[data-speed]");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const frames = 24;
const frameDuration = 32;

let playing = false;
let time = 0;
let last = 0;
let animation = 0;

function draw(now) {
  if (!playing) return;
  time += (last ? now - last : 0) * Number(speed.value);
  last = now;
  const index = Math.floor(time / frameDuration) % frames;
  sprite.style.backgroundPositionX = (index * 100 / (frames - 1)) + "%";
  animation = requestAnimationFrame(draw);
}

function setPlaying(next) {
  playing = next;
  last = 0;
  cancelAnimationFrame(animation);
  if (next) animation = requestAnimationFrame(draw);
  playButton.textContent = next ? playButton.dataset.pauseLabel : playButton.dataset.playLabel;
  playButton.setAttribute("aria-pressed", String(next));
}

function setDark(next) {
  stage.toggleAttribute("data-dark", next);
  themeButton.textContent = next ? themeButton.dataset.lightLabel : themeButton.dataset.darkLabel;
  themeButton.setAttribute("aria-pressed", String(next));
}

function setNativeSize(next) {
  stage.toggleAttribute("data-native", next);
  sizeButton.textContent = next ? sizeButton.dataset.zoomLabel : sizeButton.dataset.nativeLabel;
  sizeButton.setAttribute("aria-pressed", String(next));
}

sprite.dataset.ready = "";
setNativeSize(false);
setDark(false);
setPlaying(!reducedMotion.matches);

playButton.addEventListener("click", () => setPlaying(!playing));
sizeButton.addEventListener("click", () => setNativeSize(!stage.hasAttribute("data-native")));
themeButton.addEventListener("click", () => setDark(!stage.hasAttribute("data-dark")));
reducedMotion.addEventListener("change", (event) => setPlaying(!event.matches));
