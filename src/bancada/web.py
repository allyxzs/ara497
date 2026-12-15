"""Interface-objeto do ARA 497: uma bancada de laboratório de eletrônica.

Gerador de sinais à esquerda (a requisição), osciloscópio à direita
(a resposta), LEDs de status, conectores BNC, cabos e parafusos nos
cantos. CSS/SVG desenhados à mão, fontes do sistema, zero CDN.
"""

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 497 · Bancada — testador de API local</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; font-family: ui-monospace, "DejaVu Sans Mono", Menlo, monospace;
         background:#17191d radial-gradient(ellipse at 50% -10%, #262a31, #17191d 65%);
         color:#e8e3d5; padding:18px 14px 30px; }
  .bancada { max-width:1180px; margin:0 auto; background:linear-gradient(180deg,#2e323a,#23262d);
             border:1px solid #101216; border-radius:14px; padding:18px 20px 16px;
             box-shadow:0 18px 50px rgba(0,0,0,.55), inset 0 1px 0 #454b57; position:relative; }
  .parafuso { position:absolute; width:15px; height:15px; border-radius:50%;
              background:radial-gradient(circle at 35% 30%, #c8ccd2, #6b7078 60%, #3c4048);
              box-shadow:inset 0 0 3px #000; }
  .parafuso::after { content:""; position:absolute; left:1.5px; right:1.5px; top:6.5px;
                     height:2px; background:#2b2e34; transform:rotate(38deg); }
  .p1{top:9px;left:9px}.p2{top:9px;right:9px}.p3{bottom:9px;left:9px}.p4{bottom:9px;right:9px}
  header { display:flex; flex-wrap:wrap; gap:10px; align-items:baseline;
           border-bottom:2px solid #17191d; padding-bottom:10px; margin-bottom:14px; }
  h1 { font-size:24px; letter-spacing:3px; margin:0; font-weight:700; }
  h1 .num { color:#ffd479; }
  .slogan { color:#9aa3ad; font-size:12.5px; letter-spacing:.4px; }
  .placa { margin-left:auto; font-size:11px; color:#0e0f11; background:#c9a227;
           padding:3px 9px; border-radius:3px; letter-spacing:1.5px; font-weight:700; }
  .grade { display:grid; grid-template-columns: 460px 1fr; gap:16px; }
  @media (max-width:900px){ .grade{grid-template-columns:1fr;} }
  .modulo { background:linear-gradient(180deg,#343943,#2a2e37); border:1px solid #14161a;
            border-radius:10px; padding:14px 16px; box-shadow:inset 0 1px 0 #4a505c; }
  .rotulo { font-size:10.5px; letter-spacing:2.5px; color:#aeb6c0; text-transform:uppercase;
            border-bottom:1px dashed #4a505c; padding-bottom:6px; margin-bottom:12px;
            display:flex; justify-content:space-between; align-items:center; }
  label { display:block; font-size:10.5px; letter-spacing:1.8px; color:#9aa3ad;
          text-transform:uppercase; margin:10px 0 4px; }
  input, textarea, select { width:100%; background:#101216; color:#b8ffd0; border:1px solid #454b57;
            border-radius:5px; padding:8px 9px; font:inherit; font-size:13px; }
  textarea { resize:vertical; min-height:52px; }
  input:focus, textarea:focus { outline:2px solid #57ff8a; outline-offset:0; }
  .linha-metodo { display:flex; gap:14px; align-items:center; }
  .botao-giratorio { flex:0 0 auto; width:74px; height:74px; border-radius:50%; cursor:pointer;
            border:2px solid #101216; position:relative; padding:0;
            background:radial-gradient(circle at 38% 32%, #565d69, #2b2f37 68%);
            box-shadow:0 5px 12px rgba(0,0,0,.5), inset 0 2px 3px #79818e; }
  .botao-giratorio .ponteiro { position:absolute; left:50%; top:6px; width:5px; height:24px;
            margin-left:-2.5px; border-radius:3px; background:#ffd479;
            transform-origin:50% 31px; transition:transform .25s ease; }
  .metodo-display { flex:1; background:#0b1f14; border:1px solid #1d4d33; border-radius:6px;
            padding:10px 12px; }
  .metodo-display b { font-size:26px; letter-spacing:4px; color:#57ff8a;
            text-shadow:0 0 9px rgba(87,255,138,.65); }
  .metodo-display small { display:block; color:#5e8a6d; font-size:10px; letter-spacing:1.6px; }
  .disparar { width:100%; margin-top:16px; padding:13px; font:inherit; font-size:15px;
            letter-spacing:3px; font-weight:700; color:#fff; cursor:pointer;
            background:linear-gradient(180deg,#d63a2e,#9c1f16); border:1px solid #5d0f09;
            border-radius:8px; box-shadow:0 5px 0 #5d0f09, 0 9px 16px rgba(0,0,0,.45); }
  .disparar:active { transform:translateY(4px); box-shadow:0 1px 0 #5d0f09; }
  .disparar:disabled { filter:grayscale(.6); cursor:wait; }
  .secundario { margin-top:9px; width:100%; padding:9px; font:inherit; font-size:12px;
            letter-spacing:1.6px; cursor:pointer; color:#e8e3d5;
            background:#1d2026; border:1px solid #454b57; border-radius:7px; }
  .secundario:hover { border-color:#ffd479; color:#ffd479; }
  .tela { background:#0b1f14; border:10px solid #3a3f47; border-radius:16px;
          box-shadow:inset 0 0 42px rgba(0,0,0,.75); padding:10px 12px; min-height:300px; }
  .tela svg { width:100%; height:118px; display:block; }
  .leitura { display:flex; gap:16px; flex-wrap:wrap; border-top:1px solid #1d4d33;
             padding-top:9px; margin-top:4px; font-size:13px; color:#b8ffd0; }
  .leitura b { color:#57ff8a; font-size:19px; }
  .leitura .falha b { color:#ff5a4e; }
  pre.corpo { white-space:pre-wrap; word-break:break-word; color:#8fd9a8; font-size:12px;
              max-height:190px; overflow:auto; margin:9px 0 0; }
  .leds { display:flex; gap:18px; align-items:center; font-size:10px; letter-spacing:1.6px;
          color:#9aa3ad; text-transform:uppercase; }
  .led { width:13px; height:13px; border-radius:50%; display:inline-block; vertical-align:-2px;
         margin-right:6px; background:#3a3f47; box-shadow:inset 0 1px 2px #000; }
  .led.verde.on { background:#57ff8a; box-shadow:0 0 11px #57ff8a; }
  .led.vermelho.on { background:#ff5a4e; box-shadow:0 0 11px #ff5a4e; }
  .led.ambar.on { background:#ffd479; box-shadow:0 0 11px #ffd479; }
  .fita { margin-top:16px; }
  .fita ul { list-style:none; margin:0; padding:0; font-size:12.5px; }
  .fita li { display:flex; gap:12px; padding:7px 4px; border-bottom:1px dotted #454b57;
             color:#c9cfd6; flex-wrap:wrap; }
  .fita .hora { color:#8b939e; }
  .ok { color:#57ff8a; } .ruim { color:#ff5a4e; }
  .bnc { display:flex; gap:22px; align-items:center; margin-top:14px; color:#9aa3ad;
         font-size:10px; letter-spacing:1.8px; text-transform:uppercase; }
  .conector { width:30px; height:30px; border-radius:50%; flex:0 0 auto;
              background:radial-gradient(circle, #101216 0 26%, #c8ccd2 27% 52%, #6b7078 53% 78%, #2b2e34 79%);
              box-shadow:0 3px 7px rgba(0,0,0,.5); }
  footer { color:#767e8a; font-size:11.5px; margin-top:14px; line-height:1.55; }
  code { color:#ffd479; }
</style>
</head>
<body>
<div class="bancada">
  <span class="parafuso p1"></span><span class="parafuso p2"></span>
  <span class="parafuso p3"></span><span class="parafuso p4"></span>
  <header>
    <h1><span class="num">497</span> BANCADA</h1>
    <span class="slogan">injete um sinal na sua API e leia a resposta no osciloscópio</span>
    <span class="placa">127.0.0.1:4970 · LOCAL</span>
  </header>

  <div class="grade">
    <section class="modulo" aria-label="Gerador de sinais">
      <div class="rotulo"><span>Gerador de sinais · requisição</span><span>CH1</span></div>
      <div class="linha-metodo">
        <button class="botao-giratorio" id="knob" title="Girar: troca o método HTTP"
                aria-label="Trocar método HTTP"><span class="ponteiro" id="ponteiro"></span></button>
        <div class="metodo-display"><small>MÉTODO — GIRE O BOTÃO</small><b id="metodo">GET</b></div>
      </div>
      <label for="url">URL alvo (só chama o que você mandar)</label>
      <input id="url" value="http://127.0.0.1:8000/saude" spellcheck="false">
      <label for="variaveis">Variáveis — uma por linha, nome=valor (use {{nome}})</label>
      <textarea id="variaveis" spellcheck="false" placeholder="base=http://127.0.0.1:8000&#10;token=abc123"></textarea>
      <label for="cabecalhos">Cabeçalhos — um por linha, Nome: valor</label>
      <textarea id="cabecalhos" spellcheck="false" placeholder="Authorization: Bearer {{token}}"></textarea>
      <label for="corpo">Corpo (JSON ou texto; vazio = sem corpo)</label>
      <textarea id="corpo" spellcheck="false" placeholder='{"produto": 7, "qtd": 2}'></textarea>
      <label for="esperado">Asserção rápida — status esperado</label>
      <input id="esperado" type="number" value="200" min="100" max="599">
      <button class="disparar" id="disparar">● DISPARAR SINAL</button>
      <button class="secundario" id="demo">RODAR COLEÇÃO DEMO (SERVIDOR LOCAL EFÊMERO)</button>
      <div class="bnc"><span class="conector"></span> saída CH1
        <span class="conector"></span> retorno CH2
        <span>impedância: a sua máquina</span></div>
    </section>

    <section class="modulo" aria-label="Osciloscópio">
      <div class="rotulo"><span>Osciloscópio · resposta</span>
        <span class="leds">
          <span><span class="led verde" id="led-ok"></span>passou</span>
          <span><span class="led vermelho" id="led-erro"></span>falhou</span>
          <span><span class="led ambar" id="led-ocupado"></span>medindo</span>
        </span></div>
      <div class="tela">
        <svg id="onda" viewBox="0 0 700 118" preserveAspectRatio="none" aria-hidden="true">
          <defs><pattern id="grade" width="70" height="29.5" patternUnits="userSpaceOnUse">
            <path d="M70 0H0V29.5" fill="none" stroke="#1d4d33" stroke-width="1"/></pattern></defs>
          <rect width="700" height="118" fill="url(#grade)"/>
          <polyline id="traco" fill="none" stroke="#57ff8a" stroke-width="3"
                    points="0,88 120,88 150,34 330,34 360,88 700,88"/>
        </svg>
        <div class="leitura" id="leitura">
          <span>status <b>—</b></span><span>asserções <b>—</b></span>
          <span>tempo <b>—</b></span>
        </div>
        <pre class="corpo" id="saida">Aguardando sinal. Dispare uma requisição ou rode a coleção demo —
ela sobe uma loja de mentirinha em 127.0.0.1, testa 7 rotas e desliga.</pre>
      </div>
    </section>
  </div>

  <section class="modulo fita" aria-label="Histórico">
    <div class="rotulo"><span>Fita de registro · histórico desta sessão</span>
      <button class="secundario" id="limpar" style="width:auto;margin:0;padding:4px 10px">LIMPAR</button></div>
    <ul id="historico"><li><span class="hora">—</span> nenhuma medição ainda</li></ul>
  </section>

  <footer>
    A Bancada só faz rede para a URL que você digitar e disparar — nada é enviado
    para nuvem nenhuma, e o histórico vive só na memória desta sessão.
    Coleções completas (várias requisições, extração de variáveis, 8 tipos de
    asserção) rodam pela CLI: <code>./bin/ara497 run exemplo/colecao.json</code>
    ou pela API JSON em <code>POST /api/executar</code>.
  </footer>
</div>

<script>
const METODOS = ["GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS"];
let idx = 0;
const $ = id => document.getElementById(id);
$("knob").addEventListener("click", () => {
  idx = (idx + 1) % METODOS.length;
  $("metodo").textContent = METODOS[idx];
  $("ponteiro").style.transform = "rotate(" + (idx * 45 - 120) + "deg)";
});
$("ponteiro").style.transform = "rotate(-120deg)";

function linhasObj(texto, separador) {
  const obj = {};
  texto.split("\n").forEach(l => {
    const i = l.indexOf(separador);
    if (i > 0) obj[l.slice(0, i).trim()] = l.slice(i + separador.length).trim();
  });
  return obj;
}
function leds(ok, ocupado) {
  $("led-ok").className = "led verde" + (ok === true ? " on" : "");
  $("led-erro").className = "led vermelho" + (ok === false ? " on" : "");
  $("led-ocupado").className = "led ambar" + (ocupado ? " on" : "");
}
function desenhaOnda(statuses) {
  if (!statuses.length) return;
  const passo = 700 / statuses.length, pts = [];
  statuses.forEach((s, i) => {
    const frac = Math.min(Math.max(((s || 0) - 100) / 400, 0), 1);
    const y = 104 - frac * 84, xa = i * passo + 8, xb = (i + 1) * passo - 8;
    pts.push(xa + "," + y, xb + "," + y);
  });
  $("traco").setAttribute("points", pts.join(" "));
}
function mostra(resultado) {
  const rs = resultado.resultados;
  desenhaOnda(rs.map(r => r.status));
  leds(resultado.ok, false);
  const tempos = rs.map(r => r.tempo_ms).filter(t => t !== null);
  $("leitura").innerHTML =
    "<span>status <b>" + rs.map(r => r.status ?? "—").join(" · ") + "</b></span>" +
    "<span class='" + (resultado.ok ? "" : "falha") + "'>asserções <b>" +
      resultado.assercoes_passaram + "/" + resultado.total_assercoes + "</b></span>" +
    "<span>tempo <b>" + (tempos.length ? Math.max(...tempos) + " ms" : "—") + "</b></span>";
  $("saida").textContent = rs.map(r => {
    const cab = (r.ok ? "● PASSOU " : "○ FALHOU ") + r.nome + " — " + r.metodo +
                " " + r.url + " → " + (r.status ?? "sem resposta");
    const ass = r.assercoes.map(a => "  " + (a.passou ? "✓" : "✗") + " " +
                a.descricao + " (" + a.detalhe + ")").join("\n");
    const corpo = r.corpo ? "\n  " + r.corpo.slice(0, 600) : "";
    return cab + (ass ? "\n" + ass : "") + (r.erro ? "\n  erro: " + r.erro : "") + corpo;
  }).join("\n\n");
}
async function historico() {
  const dados = await (await fetch("/api/historico")).json();
  $("historico").innerHTML = dados.historico.length ? dados.historico.map(h =>
    "<li><span class='hora'>" + h.hora + "</span><b>" + h.colecao + "</b>" +
    "<span class='" + (h.ok ? "ok" : "ruim") + "'>" + h.requisicoes_ok + "/" +
    h.total_requisicoes + " requisições · " + h.assercoes_passaram + "/" +
    h.total_assercoes + " asserções</span><span>status " +
    h.status.map(s => s ?? "—").join(" · ") + "</span></li>").join("")
    : "<li><span class='hora'>—</span> nenhuma medição ainda</li>";
}
async function chama(rota, corpo) {
  leds(null, true);
  $("disparar").disabled = true;
  try {
    const resp = await fetch(rota, {method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(corpo || {})});
    const dados = await resp.json();
    if (!resp.ok) throw new Error(dados.erro || ("HTTP " + resp.status));
    mostra(dados.resultado);
  } catch (e) {
    leds(false, false);
    $("saida").textContent = "Falha na medição: " + e.message;
  } finally {
    $("disparar").disabled = false;
    historico();
  }
}
$("disparar").addEventListener("click", () => {
  let corpo = $("corpo").value.trim();
  try { corpo = corpo ? JSON.parse(corpo) : null; } catch (e) { /* texto puro */ }
  chama("/api/executar", {colecao: {
    nome: "sinal avulso",
    variaveis: linhasObj($("variaveis").value, "="),
    requisicoes: [{
      nome: "sinal avulso", metodo: METODOS[idx], url: $("url").value.trim(),
      cabecalhos: linhasObj($("cabecalhos").value, ":"),
      corpo: corpo,
      assercoes: [{tipo: "status", esperado: parseInt($("esperado").value, 10) || 200}]
    }]}});
});
$("demo").addEventListener("click", () => chama("/api/demo", {}));
$("limpar").addEventListener("click", async () => {
  await fetch("/api/historico/limpar", {method: "POST"});
  historico();
});
historico();
</script>
</body>
</html>
"""
