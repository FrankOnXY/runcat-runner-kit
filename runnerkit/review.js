(() => {
  "use strict";
  const get = id => document.getElementById(id);
  const rows = Array.from(document.querySelectorAll("article"));
  const changed = rows.filter(row => row.dataset.status !== "unchanged");
  const play = get("play");
  const filter = get("filter");
  const speed = get("speed");
  const position = get("position");
  const timeline = document.querySelector("nav");
  const viewer = document.querySelector(".viewer");
  let visible = rows;
  let current = changed[0] || rows[0];
  let timer = null;
  const buttons = new Map();

  // Keep a common left edge, including rows with a gap on one side.
  const pan = get("pan");
  function alignPanels() {
    const stages = current.querySelectorAll(".stage");
    const width = current.querySelector("img").offsetWidth;
    const overflow = Math.max(0, width - stages[0].clientWidth);
    pan.max = String(overflow);
    pan.parentElement.hidden = !overflow;
    for (const stage of stages) stage.scrollLeft = Number(pan.value);
  }
  pan.oninput = alignPanels;

  function show(row) {
    current = row;
    for (const [item, button] of buttons) {
      item.hidden = item !== row;
      button.hidden = !visible.includes(item);
      button.setAttribute("aria-current", String(item === row));
    }
    alignPanels();
    position.textContent = "Row " + (rows.indexOf(row) + 1) + " / " + rows.length;
    for (const control of [get("back"), play, get("next")]) {
      control.disabled = visible.length < 2;
    }
  }

  function step(amount) {
    const index = visible.indexOf(current);
    show(visible[(index + amount + visible.length) % visible.length]);
  }

  function stop() {
    clearInterval(timer);
    timer = null;
    play.textContent = "Play";
    play.setAttribute("aria-label", "Play aligned rows");
    position.setAttribute("aria-live", "polite");
  }

  function start() {
    clearInterval(timer);
    position.setAttribute("aria-live", "off");
    timer = setInterval(() => step(1), 1000 / parseInt(speed.value, 10));
    play.textContent = "Pause";
    play.setAttribute("aria-label", "Pause playback");
  }

  rows.forEach((row, index) => {
    const button = document.createElement("button");
    button.dataset.status = row.dataset.status;
    button.textContent = String(index + 1).padStart(2, "0");
    button.title = "Row " + (index + 1) + " · " + row.dataset.status;
    button.setAttribute("aria-label", button.title);
    button.onclick = () => { stop(); show(row); };
    timeline.append(button);
    buttons.set(row, button);
  });

  get("back").onclick = () => { stop(); step(-1); };
  get("next").onclick = () => { stop(); step(1); };
  play.onclick = () => timer === null ? start() : stop();
  speed.onchange = () => { if (timer !== null) start(); };
  filter.checked = false;
  filter.disabled = !changed.length;
  filter.onchange = () => {
    stop();
    visible = filter.checked ? changed : rows;
    show(visible.includes(current) ? current : visible[0]);
  };
  const scale = get("scale");
  scale.onchange = () => {
    viewer.dataset.scale = scale.value;
    alignPanels();
  };
  scale.onchange();
  const tone = get("tone");
  tone.onclick = () => tone.setAttribute("aria-pressed", String(viewer.classList.toggle("dark")));
  document.querySelectorAll(".detail a").forEach(link => {
    link.onclick = event => {
      event.preventDefault();
      stop();
      filter.checked = false;
      visible = rows;
      show(get(link.hash.slice(1)));
      buttons.get(current).focus();
      viewer.scrollIntoView({block: "nearest"});
    };
  });

  document.addEventListener("keydown", event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
        event.target.closest("select, input:not([type=checkbox]), summary") || event.defaultPrevented) return;
    const moves = {ArrowLeft: () => step(-1), ArrowRight: () => step(1),
      Home: () => show(visible[0]), End: () => show(visible[visible.length - 1])};
    if (!Object.hasOwn(moves, event.key)) return;
    event.preventDefault();
    stop();
    moves[event.key]();
    if (timeline.contains(event.target)) buttons.get(current).focus();
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  window.addEventListener("pagehide", stop);
  document.querySelector(".controls").hidden = false;
  document.querySelector(".track").hidden = false;
  show(current);
  new ResizeObserver(alignPanels).observe(viewer);
  window.addEventListener("load", alignPanels);
})();
