import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
type Row = {
  id: number;
  product: string;
  supplier: string;
  price: number;
  date: string;
  source: string;
  outlier: boolean;
  deviation_pct: number;
  unit: string;
};
type Summary = {
  observations: number;
  products: number;
  suppliers: string[];
  outliers: number;
  history: { date: string; mean: number }[];
  sources: string[];
};
const money = (n: number) =>
  n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
function App() {
  const [summary, setSummary] = useState<Summary>({
    observations: 0,
    products: 0,
    suppliers: [],
    outliers: 0,
    history: [],
    sources: [],
  });
  const [rows, setRows] = useState<Row[]>([]);
  const [q, setQ] = useState("");
  const [supplier, setSupplier] = useState("");
  const [outliers, setOutliers] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [question, setQuestion] = useState("Qual o menor preço de notebook?");
  const [answer, setAnswer] = useState("");
  const [key, setKey] = useState("");
  const [dark, setDark] = useState(false);
  const [latency, setLatency] = useState(0);
  async function api(path: string, options: RequestInit = {}) {
    const response = await fetch("/api/" + path, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        "X-API-Key": key,
        ...options.headers,
      },
    });
    if (!response.ok) {
      const error = await response.json();
      throw Error(
        typeof error.detail === "string"
          ? error.detail
          : "Entrada inválida. Confira os dados.",
      );
    }
    return response.json();
  }
  async function refresh() {
    try {
      const [s, r] = await Promise.all([
        api("summary"),
        api(
          "observations?" +
            new URLSearchParams({ q, supplier, outliers: String(outliers) }),
        ),
      ]);
      setSummary(s);
      setRows(r.rows);
      setLatency(r.latency_ms);
    } catch (e) {
      setMessage(String(e));
    }
  }
  useEffect(() => {
    void refresh();
  }, [q, supplier, outliers, key]);
  async function action(fn: () => Promise<void>) {
    setBusy(true);
    setMessage("");
    try {
      await fn();
      await refresh();
    } catch (e) {
      setMessage(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function seed() {
    await action(async () => {
      const r = await api("demo", { method: "POST" });
      setMessage(
        `${r.inserted} observações inseridas. Dados sintéticos reproduzíveis, seed 42.`,
      );
    });
  }
  async function upload(file: File | undefined) {
    if (!file) return;
    await action(async () => {
      const r = await api("import", {
        method: "POST",
        body: JSON.stringify({ csv: await file.text() }),
      });
      setMessage(`${r.inserted} observações importadas com rastreabilidade.`);
    });
  }
  async function download() {
    await action(async () => {
      const r = await fetch("/api/export", { headers: { "X-API-Key": key } });
      if (!r.ok) throw Error("Exportação não autorizada");
      const u = URL.createObjectURL(await r.blob());
      const a = document.createElement("a");
      a.href = u;
      a.download = "market-report.csv";
      a.click();
      URL.revokeObjectURL(u);
    });
  }
  const max = Math.max(...summary.history.map((h) => h.mean), 1);
  return (
    <div className={dark ? "app dark" : "app"}>
      <aside>
        <a className="brand" href="#overview">
          <span>m</span>meridian<span className="dot">.</span>
        </a>
        <p className="eyebrow">MARKET INTELLIGENCE AI</p>
        <nav>
          <a href="#overview">◈ Visão de mercado</a>
          <a href="#prices">▤ Observatório de preços</a>
          <a href="#assistant">✧ Assistente de análise</a>
          <a href="#sources">⌁ Fontes & procedência</a>
        </nav>
        <div className="sidebar-bottom">
          <span className="status" /> Backend local real
          <br />
          <small>Projeto independente · assistência de IA</small>
          <label>
            Chave de API (se configurada)
            <input
              type="password"
              value={key}
              onChange={(e) => setKey(e.target.value)}
              placeholder="Ambiente local aberto"
            />
          </label>
          <button className="subtle" onClick={() => setDark(!dark)}>
            {dark ? "☀ Tema claro" : "◐ Tema escuro"}
          </button>
        </div>
      </aside>
      <main id="overview">
        <header>
          <div>
            <span className="eyebrow">
              WORKSPACE / PROCUREMENT INTELLIGENCE
            </span>
            <h1>
              Mais contexto.
              <br />
              <em>Melhores comparações.</em>
            </h1>
            <p>Transforme observações de preços em evidências rastreáveis.</p>
          </div>
          <div className="header-actions">
            <span className="badge">● PORTFÓLIO / DADOS SINTÉTICOS</span>
            <button disabled={busy} onClick={seed}>
              ＋ Carregar demonstração
            </button>
          </div>
        </header>
        <div role="status" className={message ? "feedback" : "hidden"}>
          {message}
        </div>
        <section className="metrics">
          <article>
            <span>Observações de preços</span>
            <strong>{summary.observations.toLocaleString()}</strong>
            <small>Registros persistidos em SQLite</small>
          </article>
          <article>
            <span>Produtos normalizados</span>
            <strong>{summary.products.toString().padStart(2, "0")}</strong>
            <small>Comparação por produto e unidade</small>
          </article>
          <article>
            <span>Fornecedores</span>
            <strong>
              {summary.suppliers.length.toString().padStart(2, "0")}
            </strong>
            <small>Disponíveis na base atual</small>
          </article>
          <article className="accent">
            <span>Valores discrepantes</span>
            <strong>{summary.outliers.toString().padStart(2, "0")}</strong>
            <small>Desvio absoluto mediano · z &gt; 3,5</small>
          </article>
        </section>
        <section className="analysis">
          <article className="panel chart">
            <div className="section-heading">
              <div>
                <span className="eyebrow">PULSO DO MERCADO</span>
                <h2>Evolução dos preços</h2>
              </div>
              <span className="pill">Média diária · mix de produtos</span>
            </div>
            {summary.history.length ? (
              <>
                <div className="bars">
                  {summary.history.map((h) => (
                    <div
                      key={h.date}
                      className="bar-column"
                      title={`${h.date}: ${money(h.mean)}`}
                    >
                      <span>{money(h.mean)}</span>
                      <i style={{ height: `${(h.mean / max) * 145}px` }} />
                      <small>{h.date.slice(8)}</small>
                    </div>
                  ))}
                </div>
                <p className="caption">
                  Média descritiva do conjunto; variações do mix afetam o
                  indicador.
                </p>
              </>
            ) : (
              <div className="empty">
                Carregue a demonstração ou importe um CSV para iniciar.
              </div>
            )}
          </article>
          <article className="panel insight">
            <span className="eyebrow">DADOS, COM PROCEDÊNCIA</span>
            <h2>
              Uma decisão começa
              <br />
              pela origem.
            </h2>
            <p>
              CSV validado, normalização textual e alertas explicáveis. Nenhum
              dado institucional ou de clientes.
            </p>
            <label className="upload">
              ↑ Importar base CSV
              <input
                aria-label="Importar base CSV"
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => void upload(e.target.files?.[0])}
              />
            </label>
            <small>
              product, supplier, price, unit, date, source
              <br />
              Até 10 mil linhas · 2 MB · UTF-8
            </small>
          </article>
        </section>
        <section className="panel" id="prices">
          <div className="section-heading">
            <div>
              <span className="eyebrow">INTELIGÊNCIA DE PREÇOS</span>
              <h2>Explore as observações</h2>
            </div>
            <button className="subtle" disabled={busy} onClick={download}>
              ↓ Exportar CSV
            </button>
          </div>
          <div className="filters">
            <input
              aria-label="Pesquisar produto"
              placeholder="Pesquisar produto — tente laptop ou monitor"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
            <select
              aria-label="Fornecedor"
              value={supplier}
              onChange={(e) => setSupplier(e.target.value)}
            >
              <option value="">Todos os fornecedores</option>
              {summary.suppliers.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
            <label>
              <input
                type="checkbox"
                checked={outliers}
                onChange={(e) => setOutliers(e.target.checked)}
              />{" "}
              Apenas discrepantes
            </label>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Produto / unidade</th>
                  <th>Fornecedor</th>
                  <th>Preço observado</th>
                  <th>vs. mediana</th>
                  <th>Data</th>
                  <th>Origem</th>
                </tr>
              </thead>
              <tbody>
                {rows.slice(0, 100).map((r) => (
                  <tr key={r.id}>
                    <td>
                      <b>{r.product}</b>
                      <small>{r.unit}</small>
                    </td>
                    <td>{r.supplier}</td>
                    <td>{money(r.price)}</td>
                    <td>
                      <span className={r.outlier ? "alert" : "neutral"}>
                        {r.deviation_pct > 0 ? "+" : ""}
                        {r.deviation_pct}%
                      </span>
                    </td>
                    <td>{r.date}</td>
                    <td title={r.source}>{r.source.slice(0, 34)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!rows.length && (
              <div className="empty">
                Nenhuma observação encontrada para estes filtros.
              </div>
            )}
          </div>
          <p className="caption">
            {rows.length} resultados · exibindo até 100 · consulta {latency} ms
            · Similaridade lexical com sinônimos, não embeddings neurais.
          </p>
        </section>
        <section className="panel assistant" id="assistant">
          <div>
            <span className="eyebrow">✧ ASSISTENTE BASEADO EM EVIDÊNCIAS</span>
            <h2>Pergunte à sua base.</h2>
            <p>Análise determinística explicável, sem LLM ou serviços pagos.</p>
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void action(async () => {
                const r = await api("assistant", {
                  method: "POST",
                  body: JSON.stringify({ question }),
                });
                setAnswer(r.answer + " Fontes: " + r.sources.join(", "));
              });
            }}
          >
            <input
              aria-label="Pergunta"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button disabled={busy}>Analisar →</button>
          </form>
          {answer && <blockquote>{answer}</blockquote>}
        </section>
        <footer id="sources">
          <b>FONTES ATIVAS</b>
          <p>{summary.sources.join(" · ") || "Nenhuma fonte carregada."}</p>
          <small>
            Projeto independente de engenharia desenvolvido com assistência de
            IA. Não é produto oficial de qualquer instituição. Valores
            sintéticos não representam preços de mercado.
          </small>
        </footer>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
