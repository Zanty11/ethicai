// Visita la app con un navegador real, la despierta si está dormida y espera a
// que cargue. Una petición HTTP simple no basta: Streamlit solo cuenta la visita
// cuando el navegador abre la sesión. No escribe ni envía ninguna pregunta.
//
// Uso: node .github/visita.mjs <url>   (CHROME=<ruta> para otro navegador)
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const url = process.argv[2];
const ESPERA_MAXIMA = 5 * 60_000; // despertarla puede tardar varios minutos
const PERMANENCIA = 20_000;
const pausa = (ms) => new Promise((r) => setTimeout(r, ms));

// Se ejecuta dentro de la página. La app publicada vive en un iframe.
const MIRAR = `(() => {
  const boton = document.querySelector('[data-testid^="wakeup-button"]') ||
    [...document.querySelectorAll('button')].find((b) => /get this app back up/i.test(b.textContent));
  if (boton) { boton.click(); return 'dormida'; }
  const app = document.querySelector('iframe')?.contentDocument || document;
  return app.querySelector('[data-testid="stChatInput"]') ? 'lista' : 'cargando';
})()`;

const perfil = mkdtempSync(join(tmpdir(), "visita-"));
const navegador = spawn(process.env.CHROME || "google-chrome", [
  "--headless=new", "--no-sandbox", "--no-first-run", "--remote-debugging-port=0",
  `--user-data-dir=${perfil}`, "about:blank",
]);

async function visitar() {
  const puerto = await new Promise((si, no) => {
    let salida = "";
    navegador.on("error", no);
    navegador.on("exit", () => no(new Error("El navegador se cerró antes de tiempo")));
    navegador.stderr.on("data", (d) => {
      salida += d;
      const m = salida.match(/ws:\/\/127\.0\.0\.1:(\d+)\//);
      if (m) si(m[1]);
    });
  });
  const pestanas = await (await fetch(`http://127.0.0.1:${puerto}/json`)).json();
  const ws = new WebSocket(pestanas.find((p) => p.type === "page").webSocketDebuggerUrl);
  await new Promise((si, no) => { ws.onopen = si; ws.onerror = no; });

  let id = 0;
  const pendientes = new Map();
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    pendientes.get(m.id)?.(m);
    pendientes.delete(m.id);
  };
  const enviar = (method, params) => new Promise((si) => {
    pendientes.set(++id, si);
    ws.send(JSON.stringify({ id, method, params }));
  });

  await enviar("Page.navigate", { url });
  const inicio = Date.now();
  let anterior;
  while (Date.now() - inicio < ESPERA_MAXIMA) {
    await pausa(3000);
    const r = await enviar("Runtime.evaluate", { expression: MIRAR });
    const estado = r.result?.result?.value ?? "cargando";
    if (estado !== anterior) console.log(`${Math.round((Date.now() - inicio) / 1000)} s: ${estado}`);
    anterior = estado;
    if (estado === "lista") {
      await pausa(PERMANENCIA);
      return;
    }
  }
  throw new Error(`La app no cargó en ${ESPERA_MAXIMA / 60_000} minutos`);
}

let codigo = 0;
const limite = setTimeout(() => {
  console.error("Tiempo agotado");
  navegador.kill();
  process.exit(1);
}, ESPERA_MAXIMA + 60_000);
try {
  await visitar();
  console.log("Visita completada");
} catch (e) {
  console.error(e.message || e);
  codigo = 1;
}
clearTimeout(limite);
navegador.kill();
await pausa(1000);
try { rmSync(perfil, { recursive: true, force: true }); } catch {}
process.exit(codigo);
