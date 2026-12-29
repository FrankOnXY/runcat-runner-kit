const stage = document.querySelector("[data-stage]");
const sprite = document.querySelector("[data-sprite]");
const playButton = document.querySelector("[data-play]");
const themeButton = document.querySelector("[data-theme]");
const sizeButton = document.querySelector("[data-size]");
const speed = document.querySelector("[data-speed]");
const scrubber = document.querySelector("[data-frame]");
const counter = document.querySelector("[data-position]");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const frames = 24;
const frameDuration = 32;

let playing = false;
let time = 0;
let last = null;
let displayed = -1;
let animation = 0;

function renderFrame() {
  const index = Math.floor(time / frameDuration) % frames;
  if (index === displayed) return;
  displayed = index;
  sprite.style.backgroundPositionX = (index * 100 / (frames - 1)) + "%";
  scrubber.value = String(index + 1);
  counter.textContent = scrubber.value.padStart(2, "0") + " / " + frames;
}

function seek(index) {
  setPlaying(false);
  time = ((index + frames) % frames) * frameDuration;
  renderFrame();
}

function draw(now) {
  if (!playing) return;
  time = (time + (now - (last ?? now)) * Number(speed.value)) % (frames * frameDuration);
  last = now;
  renderFrame();
  animation = requestAnimationFrame(draw);
}

function setPlaying(next) {
  playing = next;
  last = null;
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
document.querySelector(".timeline").hidden = false;
renderFrame();
setNativeSize(false);
setDark(false);
setPlaying(!reducedMotion.matches);

playButton.addEventListener("click", () => setPlaying(!playing));
sizeButton.addEventListener("click", () => setNativeSize(!stage.hasAttribute("data-native")));
themeButton.addEventListener("click", () => setDark(!stage.hasAttribute("data-dark")));
scrubber.addEventListener("input", () => seek(Number(scrubber.value) - 1));
scrubber.addEventListener("focus", () => setPlaying(false));
for (const button of document.querySelectorAll("[data-step]")) {
  button.addEventListener("click", () => seek(displayed + Number(button.dataset.step)));
}
reducedMotion.addEventListener("change", (event) => {
  if (event.matches) setPlaying(false);
});
document.addEventListener("visibilitychange", () => { last = null; });
