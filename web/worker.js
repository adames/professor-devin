import { loadPyodide } from "./vendor/pyodide/pyodide.mjs";

const HOME = "/home/pyodide";
const SAVE_DIR = HOME + "/.professor-devin";
const decoder = new TextDecoder();
let control, inbox, py;

onmessage = ({ data }) => {
    if (data.type === "start") start(data).catch((error) => postMessage({ type: "error", message: String(error) }));
};

async function start({ control: controlBuffer, inbox: inboxBuffer, files }) {
    control = new Int32Array(controlBuffer);
    inbox = new Uint8Array(inboxBuffer);
    py = await loadPyodide({
        indexURL: new URL("./vendor/pyodide/", import.meta.url).href,
        env: { HOME, TERM: "xterm-256color", LANG: "C.UTF-8" },
    });
    const write = (type) => ({
        isatty: true,
        getTerminalSize: () => ({ columns: control[2], rows: control[3] }),
        write(buffer) {
            postMessage({ type, bytes: buffer.slice() });
            return buffer.length;
        },
    });
    py.setStdout(write("out"));
    py.setStderr(write("out"));
    py.setStdin({ stdin: readLine, isatty: true });

    const app = await fetch(new URL("./app.zip", import.meta.url), { cache: "no-cache" });
    py.unpackArchive(await app.arrayBuffer(), "zip", { extractDir: "/app" });
    restore(files || {});
    postMessage({ type: "ready" });

    // The CLI saves at the end of a class or on Ctrl-C. Closing a tab is neither, so save before every prompt.
    py.runPython(`
import sys
sys.path.insert(0, "/app/dojo")
import dojo

live = []
start_class = dojo.Dojo.__init__

def remember_class(self, *args, **kwargs):
    start_class(self, *args, **kwargs)
    live[:] = [self]

dojo.Dojo.__init__ = remember_class
ask = dojo.read_input

def save_then_ask(prompt):
    if live:
        dojo.save_state(live[0].home, live[0].state)
    return ask(prompt)

dojo.read_input = save_then_ask
pick_level = dojo.orientation

def forget_class_then_pick(*args, **kwargs):
    live.clear()
    return pick_level(*args, **kwargs)

dojo.orientation = forget_class_then_pick
`);
    for (;;) {
        try {
            py.runPython("live.clear(); dojo.main(['menu'])");
        } catch (error) {
            postMessage({ type: "out", bytes: new TextEncoder().encode("\n" + error.message + "\n") });
        }
        postMessage({ type: "save", files: snapshot() });
        postMessage({ type: "exit" });
        waitForLine();
    }
}

// Python blocks here; the page answers through the shared buffer.
function waitForLine() {
    Atomics.store(control, 0, 0);
    postMessage({ type: "input" });
    Atomics.wait(control, 0, 0);
    return decoder.decode(inbox.slice(0, control[1]));
}

function readLine() {
    postMessage({ type: "save", files: snapshot() });
    return waitForLine();
}

function snapshot() {
    const files = {};
    if (!py.FS.analyzePath(SAVE_DIR).exists) return files;
    for (const name of py.FS.readdir(SAVE_DIR)) {
        const path = SAVE_DIR + "/" + name;
        if (py.FS.isFile(py.FS.stat(path).mode)) files[name] = py.FS.readFile(path, { encoding: "utf8" });
    }
    return files;
}

function restore(files) {
    py.FS.mkdirTree(SAVE_DIR);
    for (const [name, text] of Object.entries(files)) py.FS.writeFile(SAVE_DIR + "/" + name, text);
}
