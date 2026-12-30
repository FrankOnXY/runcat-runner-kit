"use strict";

function editLoop(state, action, value) {
  const order = state.order.slice();
  const n = order.length;
  const i = state.index;
  let index = i;
  let frameMs = state.frameMs;
  switch (action) {
    case "left":
    case "right": {
      const target = i + (action === "left" ? -1 : 1);
      if (target < 0 || target >= n) return state;
      [order[i], order[target]] = [order[target], order[i]];
      index = target;
      break;
    }
    case "remove":
      if (n <= 2) return state;
      order.splice(i, 1);
      index = Math.min(i, n - 2);
      break;
    case "insert":
    case "repeat":
      if (n >= 30) return state;
      order.splice(i + 1, 0, action === "repeat" ? order[i] : value);
      index++;
      break;
    case "first":
      order.push(...order.splice(0, i));
      index = 0;
      break;
    case "reverse":
      order.reverse();
      index = n - 1 - i;
      break;
    case "bounce":
      if (n < 3 || 2 * n - 2 > 30) return state;
      order.push(...order.slice(1, -1).reverse());
      break;
    case "duration":
      if (!Number.isInteger(value) || value < 20 || value > 1000) return state;
      frameMs = value;
      break;
    default:
      throw new Error("Unknown edit");
  }
  return {order, index, frameMs};
}

function transitions(order, pixels) {
  const changes = order.map((id, i) => pixels[id][order[(i + 1) % order.length]]);
  return {
    seam: changes.at(-1),
    holds: changes.filter(diff => diff === 0).length,
    largest: changes.indexOf(Math.max(...changes)),
    changes
  };
}

function startStudio() {
  const get = id => document.getElementById(id);
  const bank = get("bank");
  const {plan, pixels} = JSON.parse(bank.dataset.state);
  const source = Array.from(bank.children, image => image.src);
  const original = {order: plan.order, index: 0, frameMs: plan.frame_ms};
  let current = original;
  const past = [];
  const future = [];
  let stats;
  let animation = null;
  const track = get("track");
  const duration = get("duration");
  const speed = get("speed");
  const play = get("play");
  const label = n => String(n).padStart(2, "0");
  const announce = text => { get("message").textContent = text; };

  function stop() {
    if (animation !== null) cancelAnimationFrame(animation);
    animation = null;
    play.textContent = "Play";
  }

  function select(index) {
    const {order} = current;
    current = {...current, index};
    const id = order[index];
    for (const name of ["hero", "light", "dark"]) {
      const image = get(name);
      image.src = source[id];
      image.hidden = false;
    }
    get("counter").textContent = label(index + 1) + " / " + label(order.length);
    get("readout").textContent = "Source #" + id + " → #" + order[(index + 1) % order.length]
      + " · " + stats.changes[index] + " px change";
    track.querySelector('[aria-current="true"]')?.removeAttribute("aria-current");
    track.children[index].setAttribute("aria-current", "true");
    get("left").disabled = get("first").disabled = index === 0;
    get("right").disabled = index === order.length - 1;
  }

  function step(index) {
    stop();
    const n = current.order.length;
    select((index + n) % n);
    if (track.contains(document.activeElement)) track.children[current.index].focus();
  }

  function tile(id, caption, handler) {
    const item = document.createElement("button");
    const thumb = document.createElement("img");
    thumb.src = source[id];
    thumb.alt = "";
    item.append(thumb, caption);
    item.onclick = handler;
    return item;
  }

  function update(rebuild = true) {
    const {order, frameMs, index} = current;
    const n = order.length;
    stats = transitions(order, pixels);
    get("seam").textContent = stats.seam + " px";
    get("holds").textContent = stats.holds + " / " + n;
    get("jump").textContent = "Largest change · " + stats.changes[stats.largest] + " px →";
    get("length").textContent = n + " / 30 frames";
    duration.value = frameMs;
    get("save").disabled = false;
    get("timing").textContent = frameMs * n + " ms per loop · " + (1000 / frameMs).toFixed(1) + " fps";
    get("remove").disabled = n === 2;
    get("repeat").disabled = n === 30;
    get("bounce").disabled = n <= 2 || n > 16;
    get("bounce").title = n > 16 ? "Reduce the loop to 16 frames or fewer." : "Return without repeating either endpoint.";
    get("undo").disabled = !past.length;
    get("redo").disabled = !future.length;
    for (const button of get("pool").children) button.disabled = n === 30;
    const refocusFrame = rebuild && track.contains(document.activeElement);
    if (rebuild) track.replaceChildren(...order.map((id, i) => {
      const frame = tile(id, label(i + 1), () => step(i));
      frame.title = "Position " + (i + 1) + " · Source #" + id + " · " + stats.changes[i] + " px to next";
      frame.setAttribute("aria-label", frame.title);
      frame.classList.toggle("hold", stats.changes[i] === 0);
      return frame;
    }));
    select(index);
    if (refocusFrame) track.children[index].focus();
  }

  function commit(next, message) {
    stop();
    if (next !== original && !duration.reportValidity()) return;
    const orderChanged = next.order.join() !== current.order.join();
    if (next.frameMs === current.frameMs && !orderChanged) {
      duration.value = current.frameMs;
      get("save").disabled = false;
      select(next.index);
      return;
    }
    past.push(current);
    if (past.length > 100) past.shift();
    future.length = 0;
    current = next;
    // Preserve the target of a click that also commits a duration input.
    update(orderChanged);
    announce(message);
  }

  function restore(from, to, message) {
    stop();
    if (!from.length) return;
    to.push(current);
    current = from.pop();
    update();
    announce(message);
  }

  function toggle() {
    if (animation !== null) return stop();
    play.textContent = "Pause";
    let previous = performance.now();
    function tick(now) {
      const period = current.frameMs / Number(speed.value);
      const steps = Math.floor((now - previous) / period);
      if (steps > 0) {
        previous += steps * period;
        select((current.index + steps) % current.order.length);
      }
      animation = requestAnimationFrame(tick);
    }
    animation = requestAnimationFrame(tick);
  }

  for (const action of ["left", "right", "repeat", "remove", "first", "reverse", "bounce"]) {
    get(action).onclick = () => commit(editLoop(current, action), get(action).textContent + " applied.");
  }
  source.forEach((_, id) => {
    const button = tile(id, "#" + id, () => commit(editLoop(current, "insert", id), "Inserted source #" + id + "."));
    button.setAttribute("aria-label", "Insert source frame " + id);
    get("pool").append(button);
  });

  get("reset").onclick = () => commit(original, "Restored the starting sequence.");
  get("undo").onclick = () => restore(past, future, "Undone.");
  get("redo").onclick = () => restore(future, past, "Redone.");
  get("jump").onclick = () => step(stats.largest);
  get("back").onclick = () => step(current.index - 1);
  get("next").onclick = () => step(current.index + 1);
  play.onclick = toggle;
  duration.onfocus = stop;
  duration.oninput = () => {
    get("save").disabled = !duration.validity.valid;
    announce(duration.validity.valid ? "" : "Use an integer from 20 to 1000 ms before saving.");
  };
  duration.onchange = () => {
    if (!duration.reportValidity()) return;
    commit(editLoop(current, "duration", duration.valueAsNumber), "Timing updated.");
  };
  speed.onchange = () => {
    if (animation !== null) { stop(); toggle(); }
  };
  get("save").onclick = () => {
    stop();
    if (!duration.reportValidity()) return;
    const data = {...plan, order: current.order, frame_ms: duration.valueAsNumber};
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2) + "\n"], {type: "application/json"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = get("slug").textContent + ".loop.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    announce("Recipe prepared. Check your browser downloads.");
  };

  document.addEventListener("keydown", event => {
    if (event.defaultPrevented || event.altKey || event.target.closest("input, select")) return;
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "z") {
      event.preventDefault();
      get(event.shiftKey ? "redo" : "undo").click();
      return;
    }
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;
    if (event.key === "ArrowLeft") step(current.index - 1);
    else if (event.key === "ArrowRight") step(current.index + 1);
    else if (event.key === " " && (!event.target.closest("button, summary") || track.contains(event.target))) toggle();
    else return;
    event.preventDefault();
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  window.addEventListener("pagehide", stop);
  update();
  play.disabled = get("save").disabled = false;
  announce("Select a frame to edit its position.");
}

if (typeof document !== "undefined") startStudio();
if (typeof module !== "undefined") module.exports = {editLoop, transitions};
