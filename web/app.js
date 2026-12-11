import { Terminal } from "./vendor/xterm/xterm.mjs";
import { FitAddon } from "./vendor/xterm/addon-fit.mjs";

const SAVE_KEY = "professor-devin/save";
const touch = matchMedia("(pointer: coarse)").matches;
const encoder = new TextEncoder();
const decoder = new TextDecoder();

const term = new Terminal({
    convertEol: true,
    cursorBlink: !touch,
    disableStdin: touch,
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace",
    fontSize: touch ? 12 : 15,
    scrollback: 2000,
    theme: {
        background: "#141417", foreground: "#e6edf3", cursor: "#ff8700", selectionBackground: "#3a3a44",
        red: "#ff7b72", green: "#7ee787", yellow: "#ffbd73", cyan: "#79d9ef",
        brightRed: "#ff7b72", brightGreen: "#7ee787", brightYellow: "#ffbd73",
    },
});
const fit = new FitAddon();
term.loadAddon(fit);
term.open(document.getElementById("terminal"));

// Shared memory only exists once coi-serviceworker has isolated the page.
const control = new Int32Array(crossOriginIsolated ? new SharedArrayBuffer(16) : 16);
const inbox = new Uint8Array(crossOriginIsolated ? new SharedArrayBuffer(1 << 16) : 0);
const chips = document.getElementById("chips");
const form = document.getElementById("line");
const field = form.elements.answer;
let waiting = false;
let typed = "";
let screen = "";
let lastChips = [];

function resize() {
    document.body.style.height = (visualViewport ? visualViewport.height : innerHeight) + "px";
    fit.fit();
    control[2] = term.cols;
    control[3] = term.rows;
}
(visualViewport || window).addEventListener("resize", resize);
// Wrapping buttons and the help panel change the terminal's height without a window resize.
new ResizeObserver(resize).observe(document.getElementById("terminal"));
resize();

// echoed: the player typed it in the terminal, so it's already on screen.
function send(text, echoed = false) {
    if (!waiting) return;
    waiting = false;
    term.write(echoed ? "\r\n" : "\b \b".repeat([...typed].length) + text + "\r\n");
    typed = "";
    screen = "";
    renderChips([]);
    const bytes = encoder.encode(text);
    inbox.set(bytes.subarray(0, inbox.length));
    control[1] = Math.min(bytes.length, inbox.length);
    Atomics.store(control, 0, 1);
    Atomics.notify(control, 0);
}

// Leave reload and other browser shortcuts to the browser.
term.attachCustomKeyEventHandler((event) => !((event.ctrlKey || event.metaKey) && "rlw".includes(event.key)));

term.onData((data) => {
    // Arrow, Home and Delete keys arrive as escape sequences; the line editor only appends and backspaces.
    if (!waiting || data.startsWith("\x1b")) return;
    for (const char of data) {
        if (char === "\r" || char === "\n") {
            send(typed, true);
            return;
        }
        if (char === "\x7f" || char === "\b") {
            if (typed) {
                typed = [...typed].slice(0, -1).join("");
                term.write("\b \b");
            }
        } else if (char >= " ") {
            typed += char;
            term.write(char);
        }
    }
});

form.addEventListener("submit", (event) => {
    event.preventDefault();
    send(field.value);
    field.value = "";
});

// Turns the game's footer ("1-4 to choose · ? hint · skip · quit") into buttons.
function footerChips(text) {
    const found = [];
    const add = (value, label = value) => {
        if (!found.some((chip) => chip.value === value)) found.push({ value, label });
    };
    const lines = text.split("\n").map((line) => line.trim()).filter(Boolean).slice(-8);
    for (const line of lines) {
        for (const part of line.replace(/^[❭>]\s*/, "").split(" · ").map((piece) => piece.trim())) {
            const range = part.match(/^(\d+)-(\d+) to choose/i);
            if (range) {
                for (let n = +range[1]; n <= Math.min(+range[2], +range[1] + 11); n++) add(String(n));
                continue;
            }
            const enter = part.match(/^↵ (.+)/);
            if (enter) add("", "↵ " + enter[1]);
            else if (/^\? hint$/i.test(part)) add("?", "Hint");
            else if (/^q \w+$/i.test(part)) add("q", part.slice(2));
            else if (["skip", "quit", "give up", "next"].includes(part.toLowerCase())) add(part.toLowerCase(), part);
        }
    }
    if (/y\/n\s*$/i.test(lines.join(" "))) {
        add("y", "Yes");
        add("n", "No");
    }
    return found;
}

// A hint or "enter an answer" nudge re-asks without reprinting the footer: keep the old buttons.
function chipsFor(text) {
    const found = footerChips(text);
    if (found.length) lastChips = found;
    else if (text.split("\n").filter((line) => line.trim()).length > 6) lastChips = [];
    return lastChips.length ? lastChips : [{ value: "", label: "↵ Enter" }];
}

function renderChips(list) {
    chips.replaceChildren(...list.map(({ value, label }) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = label;
        button.addEventListener("click", () => send(value));
        return button;
    }));
}

function plain(text) {
    return text.replace(/\x1b\][^\x07]*\x07/g, "").replace(/\x1b\[[0-9;?]*[ -/]*[@-~]/g, "").replace(/\r/g, "");
}

function load() {
    try {
        return JSON.parse(localStorage.getItem(SAVE_KEY)) || {};
    } catch {
        return {};
    }
}

function boot() {
    if (!crossOriginIsolated) {
        term.write("This browser blocked the page setup Professor Devin needs.\r\nTry reloading, or open it outside private browsing.\r\n");
        return;
    }
    term.write("\x1b[2mWaking the Professor (one-time 12 MB download)…\x1b[0m\r\n");
    const worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
    worker.onmessage = ({ data }) => {
        if (data.type === "ready") term.reset();
        else if (data.type === "out") {
            term.write(data.bytes);
            screen = (screen + plain(decoder.decode(data.bytes, { stream: true }))).slice(-4000);
        } else if (data.type === "input") {
            waiting = true;
            renderChips(chipsFor(screen));
            if (!touch) term.focus();
        } else if (data.type === "save") localStorage.setItem(SAVE_KEY, JSON.stringify(data.files));
        else if (data.type === "exit") {
            term.write("\r\n\x1b[2mClass dismissed. Press Enter to start again.\x1b[0m\r\n");
            screen = "";
            lastChips = [];
        } else if (data.type === "error") term.write("\r\nProfessor Devin couldn't start: " + data.message + "\r\n");
    };
    worker.postMessage({ type: "start", control: control.buffer, inbox: inbox.buffer, files: load() });
}

document.getElementById("reset").addEventListener("click", () => {
    if (confirm("Erase your progress on this device?")) {
        localStorage.removeItem(SAVE_KEY);
        location.reload();
    }
});
document.body.classList.toggle("touch", touch);
fetch("version.json", { cache: "no-cache" }).then((response) => response.json()).then(({ commit }) => {
    const link = document.getElementById("version");
    link.textContent = commit.slice(0, 7);
    link.href = "https://github.com/adames/professor-devin/commit/" + commit;
}).catch(() => {});
boot();
