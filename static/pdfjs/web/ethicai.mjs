// EthicAI: resalta en el PDF el texto citado.
//
// La app enlaza a viewer.html?file=...#page=N&cita=<texto del fragmento>.
// Se busca primero el fragmento completo; si no aparece (p. ej. porque cruza
// un salto de página), sus primeras 12 palabras y luego las 6 primeras. La
// búsqueda empieza en la página citada, así una frase repetida en otra parte
// del documento no desvía el resultado. Si nada coincide, queda la página.
//
// Es el único archivo añadido al visor oficial de PDF.js (Apache 2.0); se
// carga con una línea en viewer.html.

const ESPERA_MAXIMA = 8000; // ms por búsqueda
const BUSCANDO = 3; // FindState.PENDING

function buscar(app, consulta) {
  return new Promise((resolver) => {
    const plazo = setTimeout(() => terminar(false), ESPERA_MAXIMA);
    function terminar(ok) {
      clearTimeout(plazo);
      app.eventBus.off("updatefindcontrolstate", alCambiar);
      resolver(ok);
    }
    function alCambiar(e) {
      if (e.state !== BUSCANDO) terminar(e.state === 0 || e.state === 2); // FOUND o WRAPPED
    }
    app.eventBus.on("updatefindcontrolstate", alCambiar);
    app.eventBus.dispatch("find", {
      source: null, type: "", query: consulta, caseSensitive: false,
      entireWord: false, highlightAll: true, findPrevious: false, matchDiacritics: false,
    });
  });
}

async function resaltarCita() {
  const parametros = new URLSearchParams(location.hash.slice(1));
  const cita = (parametros.get("cita") || "").trim();
  const app = window.PDFViewerApplication;
  if (!cita || !app) return;

  await app.initializedPromise;
  if (!app.pdfViewer?.pagesCount) {
    await new Promise((r) => app.eventBus.on("pagesloaded", r, { once: true }));
  }
  const pagina = parseInt(parametros.get("page"), 10);
  if (pagina > 0 && pagina <= app.pagesCount) app.page = pagina;

  const palabras = cita.split(/\s+/);
  const consultas = [palabras.join(" "), palabras.slice(0, 12).join(" "), palabras.slice(0, 6).join(" ")];
  for (const consulta of new Set(consultas)) {
    if (await buscar(app, consulta)) return;
  }
}

resaltarCita();
