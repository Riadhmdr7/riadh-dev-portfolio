"use strict";

// The browser never runs an algorithm itself. It sends the input to the API,
// gets back the list of steps the Python code took, and replays them.

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

async function api(path, body) {
  const options = body && {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(path, options || undefined);
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    const detail = typeof error.detail === "string" ? error.detail : `request failed (${response.status})`;
    throw new Error(detail);
  }
  return response.json();
}

// --- Playback -----------------------------------------------------------------

// Replays a list of steps at a chosen speed, independent of the screen's frame rate.
class Player {
  constructor({ apply, onProgress, onDone }) {
    this.apply = apply;
    this.onProgress = onProgress;
    this.onDone = onDone;
    this.speed = 60; // steps per second
    this.clear();
  }

  clear() {
    this.steps = null;
    this.position = 0;
    this.playing = false;
    this.owed = 0; // fractions of a step carried over between frames
  }

  get loaded() { return this.steps !== null; }
  get finished() { return this.loaded && this.position >= this.steps.length; }

  load(steps) {
    this.clear();
    this.steps = steps;
  }

  play() {
    if (!this.loaded || this.finished || this.playing) return;
    this.playing = true;
    this.lastFrame = performance.now();
    requestAnimationFrame((now) => this.frame(now));
  }

  pause() { this.playing = false; }

  frame(now) {
    if (!this.playing) return;
    this.owed += ((now - this.lastFrame) / 1000) * this.speed;
    this.lastFrame = now;
    const due = Math.floor(this.owed);
    if (due > 0) {
      this.owed -= due;
      this.advance(due);
    }
    if (this.playing) requestAnimationFrame((next) => this.frame(next));
  }

  advance(count) {
    if (!this.loaded || this.finished) return;
    while (count-- > 0 && !this.finished) {
      this.apply(this.steps[this.position]);
      this.position += 1;
    }
    if (this.finished) {
      this.playing = false;
      this.onDone();
    }
    this.onProgress();
  }
}

// --- Sorting view -------------------------------------------------------------

const sorting = {
  input: [], // the list as generated
  items: [], // the list as it looks at the current step
  marks: new Map(), // position -> "compare" | "write", for the bars touched by the last step
  finished: false,
  comparisons: 0,
  writes: 0,

  newList() {
    const size = Number($("#size").value);
    const order = $("#order").value;
    let values = Array.from({ length: size }, () => 5 + Math.floor(Math.random() * 96));
    if (order !== "random") values.sort((a, b) => a - b);
    if (order === "reversed") values.reverse();
    if (order === "nearly") {
      for (let k = 0; k < Math.max(1, Math.floor(size / 10)); k++) {
        const i = Math.floor(Math.random() * (size - 1));
        [values[i], values[i + 1]] = [values[i + 1], values[i]];
      }
    }
    this.input = values;
    this.reset();
  },

  reset() {
    this.items = [...this.input];
    this.marks.clear();
    this.finished = false;
    this.comparisons = 0;
    this.writes = 0;
  },

  async fetchSteps(algorithm) {
    const result = await api(`api/sort/${algorithm}`, { values: this.input });
    return result.steps;
  },

  apply(step) {
    this.marks.clear();
    if (step.type === "compare") {
      this.comparisons += 1;
      this.marks.set(step.i, "compare").set(step.j, "compare");
    } else if (step.type === "swap") {
      [this.items[step.i], this.items[step.j]] = [this.items[step.j], this.items[step.i]];
      this.writes += 2;
      this.marks.set(step.i, "write").set(step.j, "write");
    } else {
      this.items[step.i] = step.value;
      this.writes += 1;
      this.marks.set(step.i, "write");
    }
  },

  finish() {
    this.marks.clear();
    this.finished = true;
  },

  render() {
    const container = $("#bars");
    while (container.children.length < this.items.length) {
      container.append(document.createElement("div"));
    }
    while (container.children.length > this.items.length) container.lastChild.remove();

    const tallest = Math.max(...this.items, 1);
    this.items.forEach((value, i) => {
      const bar = container.children[i];
      bar.className = `bar ${this.finished ? "done" : this.marks.get(i) || ""}`;
      bar.style.height = `${(value / tallest) * 100}%`;
      bar.title = String(value);
    });
  },

  stats() {
    return [
      ["List size", this.items.length],
      ["Comparisons", this.comparisons],
      ["Array writes", this.writes],
    ];
  },

  doneMessage() {
    return `Sorted ${this.items.length} values using ${this.comparisons} comparisons ` +
      `and ${this.writes} array writes.`;
  },
};

// --- Pathfinding view ---------------------------------------------------------

const WALL = 0;
const GROUND = 1;
const MUD = 5;
const QUEUED = 1;
const EXPANDED = 2;

const pathfinding = {
  rows: 20,
  cols: 32,
  cells: [], // cells[row][col]: 0 wall, otherwise the cost of stepping there
  seen: [], // seen[row][col]: 0 untouched, QUEUED or EXPANDED
  start: [10, 4],
  goal: [10, 27],
  route: [],
  result: null,
  expanded: 0,
  finished: false,
  tool: "wall",

  blank() {
    return Array.from({ length: this.rows }, () => Array(this.cols).fill(0));
  },

  // A starting layout that shows the algorithms disagreeing: two walls to get
  // around, and a patch of mud lying across the most direct route.
  preset() {
    this.cells = this.blank().map((row) => row.fill(GROUND));
    for (let r = 3; r <= 16; r++) this.cells[r][11] = WALL;
    for (let r = 0; r <= 7; r++) this.cells[r][21] = WALL;
    for (let r = 12; r <= 19; r++) this.cells[r][21] = WALL;
    for (let r = 7; r <= 13; r++) {
      for (let c = 14; c <= 18; c++) this.cells[r][c] = MUD;
    }
    this.reset();
  },

  randomWalls() {
    this.cells = this.blank().map((row) =>
      row.map(() => {
        const roll = Math.random();
        return roll < 0.26 ? WALL : roll < 0.36 ? MUD : GROUND;
      }));
    this.cells[this.start[0]][this.start[1]] = GROUND;
    this.cells[this.goal[0]][this.goal[1]] = GROUND;
    this.reset();
  },

  clear() {
    this.cells = this.blank().map((row) => row.fill(GROUND));
    this.reset();
  },

  reset() {
    this.seen = this.blank();
    this.route = [];
    this.result = null;
    this.expanded = 0;
    this.finished = false;
  },

  async fetchSteps(algorithm) {
    this.result = await api(`api/path/${algorithm}`, {
      grid: this.cells,
      start: this.start,
      goal: this.goal,
    });
    return this.result.steps;
  },

  apply(step) {
    const [row, col] = step.cell;
    if (step.type === "visit") {
      this.seen[row][col] = EXPANDED;
      this.expanded += 1;
    } else if (this.seen[row][col] !== EXPANDED) {
      this.seen[row][col] = QUEUED;
    }
  },

  finish() {
    this.finished = true;
    this.route = this.result.path;
  },

  // Change one cell with the current drawing tool. Returns true if anything changed.
  paint(row, col) {
    const same = (cell) => cell[0] === row && cell[1] === col;
    if (this.tool === "start" || this.tool === "goal") {
      const other = this.tool === "start" ? this.goal : this.start;
      if (same(other) || same(this[this.tool])) return false;
      this[this.tool] = [row, col];
      if (this.cells[row][col] === WALL) this.cells[row][col] = GROUND;
      return true;
    }
    if (same(this.start) || same(this.goal)) return false;
    const value = { wall: WALL, mud: MUD, erase: GROUND }[this.tool];
    if (this.cells[row][col] === value) return false;
    this.cells[row][col] = value;
    return true;
  },

  cellAt(event) {
    const box = $("#grid").getBoundingClientRect();
    const col = Math.floor(((event.clientX - box.left) / box.width) * this.cols);
    const row = Math.floor(((event.clientY - box.top) / box.height) * this.rows);
    const inside = row >= 0 && row < this.rows && col >= 0 && col < this.cols;
    return inside ? [row, col] : null;
  },

  render() {
    const canvas = $("#grid");
    const width = canvas.clientWidth;
    if (!width) return; // the view is hidden
    const size = width / this.cols;
    const scale = window.devicePixelRatio || 1;
    canvas.style.height = `${size * this.rows}px`;
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(size * this.rows * scale);

    const css = getComputedStyle(document.documentElement);
    const colour = (name) => css.getPropertyValue(`--${name}`).trim();
    const ctx = canvas.getContext("2d");
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.fillStyle = colour("border");
    ctx.fillRect(0, 0, width, size * this.rows);

    const onRoute = new Set(this.route.map(([r, c]) => `${r},${c}`));
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        const cost = this.cells[r][c];
        const touched = onRoute.has(`${r},${c}`) ? "path"
          : this.seen[r][c] === EXPANDED ? "visited"
          : this.seen[r][c] === QUEUED ? "frontier"
          : null;
        ctx.fillStyle = colour(cost === WALL ? "wall" : touched || (cost > GROUND ? "mud" : "cell"));
        ctx.fillRect(c * size + 0.5, r * size + 0.5, size - 1, size - 1);
        if (cost > GROUND && touched) {
          // Keep mud visible underneath the search colours.
          ctx.fillStyle = colour("mud");
          ctx.fillRect(c * size + size * 0.3, r * size + size * 0.3, size * 0.4, size * 0.4);
        }
      }
    }

    for (const [name, [r, c], letter] of [["start", this.start, "S"], ["goal", this.goal, "G"]]) {
      ctx.fillStyle = colour(name);
      ctx.beginPath();
      ctx.arc((c + 0.5) * size, (r + 0.5) * size, size * 0.42, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#fff";
      ctx.font = `600 ${Math.round(size * 0.5)}px system-ui, sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(letter, (c + 0.5) * size, (r + 0.54) * size);
    }
  },

  stats() {
    const done = this.finished && this.result.found;
    return [
      ["Cells expanded", this.expanded],
      ["Route length", done ? `${this.route.length - 1} moves` : "-"],
      ["Route cost", done ? this.result.cost : "-"],
    ];
  },

  doneMessage() {
    if (!this.result.found) return "No route: the goal cannot be reached from the start.";
    return `Route found: ${this.route.length - 1} moves, cost ${this.result.cost}, ` +
      `after expanding ${this.expanded} cells.`;
  },
};

// --- Page ---------------------------------------------------------------------

const views = { sorting, pathfinding };
let catalogue = [];
let viewName = "sorting";
let requestId = 0; // lets a slow response be ignored if the user has moved on

const view = () => views[viewName];

const player = new Player({
  apply: (step) => view().apply(step),
  onDone: () => {
    view().finish();
    say(view().doneMessage());
  },
  onProgress: () => refresh(),
});

function say(text, isError = false) {
  $("#message").textContent = text;
  $("#message").classList.toggle("error", isError);
}

// Redraw the current view and everything that depends on the playback state.
function refresh() {
  view().render();

  $("#stats").replaceChildren(
    ...view().stats().flatMap(([label, value]) => {
      const term = document.createElement("dt");
      const data = document.createElement("dd");
      term.textContent = label;
      data.textContent = value;
      return [term, data];
    }),
  );

  $("#progress").textContent = player.loaded
    ? `step ${player.position} of ${player.steps.length}`
    : "";
  $("#pause").textContent = player.loaded && !player.playing && !player.finished ? "Resume" : "Pause";
  $("#pause").disabled = !player.loaded || player.finished;
  $("#step").disabled = player.finished;
  $("#end").disabled = player.finished;
  $("#reset").disabled = !player.loaded;
}

// Throw away the current run (but keep the list or grid) and redraw.
function resetRun() {
  requestId += 1;
  player.clear();
  view().reset();
  say("");
  refresh();
}

// Ask the API for the steps of the selected algorithm on the current input.
async function loadRun() {
  resetRun();
  const mine = requestId;
  try {
    const steps = await view().fetchSteps($("#algorithm").value);
    if (mine !== requestId) return false;
    player.load(steps);
    return true;
  } catch (error) {
    if (mine === requestId) say(`Could not run it: ${error.message}`, true);
    return false;
  }
}

function showAlgorithm() {
  const info = catalogue.find((item) => item.id === $("#algorithm").value);
  if (!info) return;
  $("#info-name").textContent = info.name;
  $("#info-summary").textContent = info.summary;
  for (const field of ["best", "average", "worst", "space"]) {
    $(`#info-${field}`).textContent = info[field];
  }
  $("#info-notes").replaceChildren(
    ...info.notes.map((note) => {
      const item = document.createElement("li");
      item.textContent = note;
      return item;
    }),
  );
}

function showView(name) {
  viewName = name;
  for (const tab of $$("nav [role=tab]")) {
    tab.setAttribute("aria-selected", String(tab.dataset.view === name));
  }
  for (const other of Object.keys(views)) {
    $(`#${other}-view`).hidden = other !== name;
    $(`.group[data-for=${other}]`).hidden = other !== name;
  }
  $("#algorithm").replaceChildren(
    ...catalogue
      .filter((item) => item.category === name)
      .map((item) => new Option(item.name, item.id)),
  );
  history.replaceState(null, "", `#${name}`);
  showAlgorithm();
  resetRun();
}

function wireControls() {
  for (const tab of $$("nav [role=tab]")) {
    tab.addEventListener("click", () => showView(tab.dataset.view));
  }

  $("#algorithm").addEventListener("change", () => {
    showAlgorithm();
    resetRun();
  });

  $("#run").addEventListener("click", async () => {
    if (await loadRun()) player.play();
    refresh();
  });
  $("#pause").addEventListener("click", () => {
    if (player.playing) player.pause();
    else player.play();
    refresh();
  });
  // Step and "Skip to end" also work before Run: they fetch the steps first.
  const jump = async (count) => {
    player.pause();
    if (!player.loaded && !(await loadRun())) return;
    player.advance(count);
  };
  $("#step").addEventListener("click", () => jump(1));
  $("#end").addEventListener("click", () => jump(Infinity));
  $("#reset").addEventListener("click", resetRun);

  // The slider is exponential: 2 steps a second at one end, 1,000 at the other.
  const setSpeed = () => { player.speed = 2 * 500 ** ($("#speed").value / 100); };
  $("#speed").addEventListener("input", setSpeed);
  setSpeed();

  const newList = () => {
    sorting.newList();
    resetRun();
  };
  $("#size").addEventListener("input", newList);
  $("#order").addEventListener("change", newList);
  $("#new-array").addEventListener("click", newList);

  for (const button of $$("[data-tool]")) {
    button.addEventListener("click", () => {
      pathfinding.tool = button.dataset.tool;
      for (const other of $$("[data-tool]")) {
        other.setAttribute("aria-pressed", String(other === button));
      }
    });
  }
  $("#random-grid").addEventListener("click", () => {
    pathfinding.randomWalls();
    resetRun();
  });
  $("#clear-grid").addEventListener("click", () => {
    pathfinding.clear();
    resetRun();
  });

  // Click or drag on the grid to draw with the selected tool.
  const canvas = $("#grid");
  let drawing = false;
  const draw = (event) => {
    const cell = pathfinding.cellAt(event);
    if (cell && pathfinding.paint(...cell)) resetRun();
  };
  canvas.addEventListener("pointerdown", (event) => {
    drawing = true;
    canvas.setPointerCapture(event.pointerId);
    draw(event);
  });
  canvas.addEventListener("pointermove", (event) => {
    if (drawing) draw(event);
  });
  canvas.addEventListener("pointerup", () => { drawing = false; });
  canvas.addEventListener("pointercancel", () => { drawing = false; });

  window.addEventListener("resize", () => view().render());
}

async function main() {
  sorting.newList();
  pathfinding.preset();
  wireControls();
  try {
    catalogue = await api("api/algorithms");
  } catch (error) {
    say(`Could not reach the API: ${error.message}`, true);
    return;
  }

  // "#pathfinding" in the address opens that tab; "?algorithm=astar&autorun" starts a run
  // ("autorun=end" jumps straight to the result).
  const wanted = new URLSearchParams(location.search);
  showView(location.hash === "#pathfinding" ? "pathfinding" : "sorting");
  if ([...$("#algorithm").options].some((option) => option.value === wanted.get("algorithm"))) {
    $("#algorithm").value = wanted.get("algorithm");
    showAlgorithm();
  }
  if (wanted.has("speed")) {
    $("#speed").value = wanted.get("speed");
    $("#speed").dispatchEvent(new Event("input"));
  }
  if (wanted.has("autorun")) $(wanted.get("autorun") === "end" ? "#end" : "#run").click();
}

main();
