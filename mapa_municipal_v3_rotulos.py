"""Mapa municipal de crédito PJ. Python 3.10+, biblioteca padrão."""
from pathlib import Path
from urllib.request import Request, urlopen
import csv
import json
import math
import random
import webbrowser

ROOT = Path(__file__).resolve().parent
GEO = ROOT / "geographic" / "SP_municipios.geojson"
DATA = ROOT / "data" / "carteira_municipal_v2.csv"
OUTPUT = ROOT / "outputs" / "Mapa_Municipal_Rotulos_v3.html"
ANOS = range(2021, 2026)

def carregar_malha():
    GEO.parent.mkdir(parents=True, exist_ok=True)
    if not GEO.exists():
        url = ("https://servicodados.ibge.gov.br/api/v3/malhas/estados/35?"
               "formato=application%2Fvnd.geo%2Bjson&intrarregiao=municipio&qualidade=minima")
        print("Baixando malha do IBGE...")
        with urlopen(Request(url, headers={"User-Agent": "SpatialAnalysis/1.0"}), timeout=120) as r:
            doc = json.load(r)
        validar_malha(doc)
        GEO.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    doc = json.loads(GEO.read_text(encoding="utf-8-sig"))
    validar_malha(doc)
    return doc["features"]

def validar_malha(doc):
    if doc.get("type") != "FeatureCollection" or not doc.get("features"):
        raise ValueError("GeoJSON municipal inválido ou vazio.")
    codigos = [str(f.get("properties", {}).get("codarea", "")) for f in doc["features"]]
    if any(len(c) != 7 or not c.startswith("35") or not c.isdigit() for c in codigos):
        raise ValueError("A malha deve conter codarea municipal de SP.")
    if len(set(codigos)) != len(codigos):
        raise ValueError("Código municipal duplicado na malha.")

def gerar_carteira(codigos):
    DATA.parent.mkdir(parents=True, exist_ok=True)
    if DATA.exists():
        return
    campos = ["empresa_id", "municipio_ibge", "ano", "ead", "pd", "lgd", "default", "tipo_dado"]
    with DATA.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for codigo in codigos:
            rng = random.Random(int(codigo))
            risco_local = rng.uniform(.02, .25)
            for empresa in range(8):
                ead_base = rng.uniform(100000, 2000000)
                lgd = round(rng.uniform(.25, .70), 6)
                for ano in ANOS:
                    pd = round(min(.95, max(.01, risco_local + rng.uniform(-.03, .05)
                                              + (ano-2021)*.002)), 6)
                    w.writerow(dict(empresa_id=f"SIM_{codigo}_{empresa:02d}",
                        municipio_ibge=codigo, ano=ano,
                        ead=round(ead_base*rng.uniform(.8, 1.3), 2),
                        pd=pd, lgd=lgd, default=int(rng.random() < pd),
                        tipo_dado="SINTETICO"))
    print("Carteira criada:", DATA)

def agregar(codigos):
    dados = {}
    vistos = set()
    permitidos = set(codigos)
    with DATA.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            codigo = r["municipio_ibge"].strip()
            ano = int(r["ano"])
            chave = (r["empresa_id"], ano)
            if codigo not in permitidos or ano not in ANOS or chave in vistos:
                raise ValueError(f"Registro inválido ou duplicado: {chave}, {codigo}")
            vistos.add(chave)
            ead, pd, lgd, default = (float(r[k]) for k in ("ead", "pd", "lgd", "default"))
            if not all(math.isfinite(v) for v in (ead, pd, lgd, default)):
                raise ValueError("Valor não finito na carteira.")
            if ead < 0 or not 0 <= pd <= 1 or not 0 <= lgd <= 1 or default not in (0, 1):
                raise ValueError("EAD, PD, LGD ou default inválido.")
            g = dados.setdefault(str(ano), {}).setdefault(codigo,
                dict(n=0, inadimplencia=0, exposicao=0, pd_media=0,
                     alto_risco=0, perda_esperada=0))
            g["n"] += 1
            g["inadimplencia"] += default
            g["exposicao"] += ead
            g["pd_media"] += pd
            g["alto_risco"] += int(pd >= .15)
            g["perda_esperada"] += ead*pd*lgd
    if not dados:
        raise ValueError("Carteira vazia.")
    for municipios in dados.values():
        for g in municipios.values():
            g["inadimplencia"] /= g["n"]
            g["pd_media"] /= g["n"]
    return dados

def caminhos_svg(features):
    rings = {}
    for f in features:
        codigo = str(f["properties"]["codarea"])
        geom = f["geometry"]
        if geom["type"] == "Polygon":
            poligonos = [geom["coordinates"]]
        elif geom["type"] == "MultiPolygon":
            poligonos = geom["coordinates"]
        else:
            raise ValueError("Geometria municipal não suportada.")
        rings[codigo] = [ring for poly in poligonos for ring in poly]
    pontos = [p for rs in rings.values() for ring in rs for p in ring]
    if not pontos:
        raise ValueError("Malha sem coordenadas.")
    x0, x1 = min(p[0] for p in pontos), max(p[0] for p in pontos)
    y0, y1 = min(p[1] for p in pontos), max(p[1] for p in pontos)
    c = math.cos(math.radians((y0+y1)/2))
    escala = min(960 / max((x1-x0)*c, 1e-9), 660 / max(y1-y0, 1e-9))
    dx = (1000-(x1-x0)*c*escala)/2
    dy = (700-(y1-y0)*escala)/2
    resultado = {}
    for codigo, rs in rings.items():
        partes = []
        for ring in rs:
            xy = [(dx+(p[0]-x0)*c*escala, dy+(y1-p[1])*escala) for p in ring]
            partes.append("M" + " L".join(f"{x:.2f},{y:.2f}" for x,y in xy) + " Z")
        resultado[codigo] = " ".join(partes)
    return resultado

HTML = r"""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Crédito PJ · Mapa municipal</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101827;color:#e4edfa;font:15px Arial,sans-serif}
main{max-width:1600px;margin:auto;padding:20px}h1{font-size:26px;margin:0 0 6px}
p{color:#b7c9df}select,input,button{font:inherit;color:inherit;background:#263b56;border:1px solid #567597;border-radius:6px;padding:9px}
select{margin:4px 12px 4px 4px}.layout{display:grid;grid-template-columns:minmax(0,2fr) minmax(270px,1fr);gap:16px}
#map,aside{background:#17263a;border-radius:12px;padding:14px;min-width:0}
svg{width:100%;max-height:70vh;display:block}path{stroke:#7294b8;stroke-width:.6;cursor:pointer}
path.active{stroke:#fff;stroke-width:2.4;paint-order:stroke}
#tip{position:fixed;z-index:20;pointer-events:none;background:#101827;color:white;border:1px solid #8ab8e4;border-radius:8px;padding:10px;box-shadow:0 4px 15px #0007;max-width:260px;white-space:pre-line}
#detail{background:#263b56;border-radius:8px;padding:12px;min-height:42px}
#lista{max-height:65vh;overflow:auto;margin-top:12px}
aside h2{font-size:19px;margin:0 0 10px}aside input{width:100%}
summary{cursor:pointer;padding:9px 3px;font-weight:bold}
.row{display:flex;width:100%;gap:8px;align-items:center;text-align:left;margin:2px 0;padding:7px;font-size:13px;border-color:transparent;background:transparent}
.row:hover,.row.active{background:#304867}.sw{display:inline-block;width:14px;height:14px;border:1px solid #91aac5;border-radius:3px;flex-shrink:0}
.nome{flex:1;overflow-wrap:anywhere}.valor{white-space:nowrap;font-variant-numeric:tabular-nums}
.legend{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}.tag{display:flex;align-items:center;gap:4px;font-size:12px}
@media(max-width:850px){.layout{grid-template-columns:1fr}#lista{max-height:45vh}}
</style><main>
<h1>Corporate Credit Risk · Spatial Analysis</h1>
<p>São Paulo · Limites IBGE · Carteira de crédito sintética</p>
<label>Ano <select id="ano"></select></label>
<label>Indicador <select id="metrica"></select></label>
<div class="layout"><section id="map">
<div id="legenda" class="legend"></div>
<svg id="svg" viewBox="0 0 1000 700" role="img" aria-label="Mapa municipal de São Paulo"></svg>
<div id="detail">Passe o mouse sobre um município para ver o valor.</div>
</section><aside><h2>Classificação por município</h2>
<p id="contagem"></p><input id="busca" placeholder="Buscar município ou código" aria-label="Buscar município">
<div id="lista"></div></aside></div>
<p>Alto risco: PD ≥ 15%. Classes de intervalos iguais, com escala fixa entre anos para cada indicador. Valores de crédito simulados.</p>
</main><div id="tip" role="tooltip" hidden></div>
<script>
const caminhos=__PATHS__, dados=__DATA__, nomes=__NAMES__;
const metricas={inadimplencia:"Inadimplência",exposicao:"Exposição financeira",
pd_media:"PD média",alto_risco:"Empresas de alto risco",perda_esperada:"Perda esperada"};
const cores=["#c5e2ff","#8dbfed","#5398d5","#2874b8","#124a88"], sem="#555d69";
const $=id=>document.getElementById(id);
const ano=$("ano"), metrica=$("metrica"), svg=$("svg"), tip=$("tip");
Object.keys(dados).sort().forEach(a=>ano.add(new Option(a,a)));
Object.entries(metricas).forEach(([k,v])=>metrica.add(new Option(v,k)));
ano.value=Object.keys(dados).sort().slice(-1)[0];
const layers={}, codigos=Object.keys(caminhos);
const nome=c=>nomes[c]||("IBGE "+c);
const valor=c=>dados[ano.value]?.[c]?.[metrica.value]??null;
function formatar(v,k){
 if(v==null)return "Sem dados";
 if(k==="inadimplencia"||k==="pd_media")return (100*v).toLocaleString("pt-BR",{maximumFractionDigits:2})+"%";
 if(k==="alto_risco")return v.toLocaleString("pt-BR");
 return v.toLocaleString("pt-BR",{style:"currency",currency:"BRL",minimumFractionDigits:2,maximumFractionDigits:2});
}
function classe(v,max){return v==null?-1:max===0?0:Math.min(4,Math.max(0,Math.ceil(v/max*5)-1))}
let ativo=null, fixado=null;
function destacar(c){
 if(ativo && layers[ativo])layers[ativo].classList.remove("active");
 document.querySelectorAll(".row.active").forEach(e=>e.classList.remove("active"));
 ativo=c;
 if(c && layers[c])layers[c].classList.add("active");
 const row=c?document.getElementById("row_"+c):null;
 if(row)row.classList.add("active");
}
function mostrar(c,x,y){
 const k=metrica.value;
 tip.textContent=nome(c)+" · "+ano.value+"\n"+metricas[k]+": "+formatar(valor(c),k);
 tip.hidden=false;
 const b=tip.getBoundingClientRect();
 tip.style.left=Math.max(4,Math.min(x+14,window.innerWidth-b.width-8))+"px";
 tip.style.top=Math.max(4,Math.min(y+14,window.innerHeight-b.height-8))+"px";
}
function sair(){tip.hidden=true;destacar(fixado)}
function selecionar(c){
 fixado=c;destacar(c);
 const k=metrica.value;
 $("detail").textContent=nome(c)+" · IBGE "+c+" · "+ano.value+" · "+metricas[k]+": "+formatar(valor(c),k);
}
for(const [c,d] of Object.entries(caminhos)){
 const p=document.createElementNS("http://www.w3.org/2000/svg","path");
 p.setAttribute("d",d);p.setAttribute("fill-rule","evenodd");
 svg.appendChild(p);layers[c]=p;
 p.addEventListener("pointerenter",e=>{destacar(c);mostrar(c,e.clientX,e.clientY)});
 p.addEventListener("pointermove",e=>mostrar(c,e.clientX,e.clientY));
 p.addEventListener("pointerleave",sair);
 p.addEventListener("click",()=>{selecionar(c);tip.hidden=true});
}
let maximo=0;
function faixa(i,k){
 const a=maximo*i/5,b=maximo*(i+1)/5;
 return (i===0?"":" > ")+formatar(a,k)+" a "+formatar(b,k);
}
function tag(c,txt){
 const el=document.createElement("span");el.className="tag";
 const sw=document.createElement("span");sw.className="sw";sw.style.background=c;
 el.append(sw,document.createTextNode(txt));return el;
}
function lista(){
 const k=metrica.value, q=$("busca").value.trim().toLocaleLowerCase("pt-BR");
 const box=$("lista");box.replaceChildren();
 const grupos=Array.from({length:6},()=>[]);
 for(const c of codigos){
  const v=valor(c),cl=classe(v,maximo);
  if(!q || (nome(c)+" "+c).toLocaleLowerCase("pt-BR").includes(q))grupos[cl<0?5:cl].push(c);
 }
 for(let i=4;i>=-1;i--){
  const cs=grupos[i<0?5:i];if(!cs.length)continue;
  cs.sort((a,b)=>(valor(b)??0)-(valor(a)??0)||nome(a).localeCompare(nome(b),"pt-BR"));
  const det=document.createElement("details");det.open=true;
  const sum=document.createElement("summary");
  sum.append(tag(i<0?sem:cores[i],(i<0?"Sem dados":faixa(i,k))+" · "+cs.length));
  det.append(sum);
  for(const c of cs){
   const row=document.createElement("button");row.className="row";row.id="row_"+c;
   const sw=document.createElement("span");sw.className="sw";sw.style.background=i<0?sem:cores[i];
   const n=document.createElement("span");n.className="nome";n.textContent=nome(c);
   const v=document.createElement("span");v.className="valor";v.textContent=formatar(valor(c),k);
   row.append(sw,n,v);
   row.addEventListener("mouseenter",()=>destacar(c));
   row.addEventListener("mouseleave",()=>destacar(fixado));
   row.addEventListener("click",()=>selecionar(c));
   det.append(row);
  }
  box.append(det);
 }
 if(ativo)destacar(ativo);
}
function atualizar(){
 const k=metrica.value;
 maximo=0;
 for(const ms of Object.values(dados))for(const r of Object.values(ms))maximo=Math.max(maximo,r[k]??0);
 for(const c of codigos){
  const cl=classe(valor(c),maximo);
  layers[c].setAttribute("fill",cl<0?sem:cores[cl]);
 }
 $("legenda").replaceChildren();
 for(let i=0;i<5;i++)$("legenda").append(tag(cores[i],faixa(i,k)));
 $("legenda").append(tag(sem,"Sem dados"));
 const n=codigos.filter(c=>valor(c)!=null).length;
 $("contagem").textContent=n+" de "+codigos.length+" municípios com dados · "+ano.value;
 fixado=null;destacar(null);tip.hidden=true;
 $("detail").textContent="Passe o mouse sobre um município para ver o valor.";
 lista();
}
ano.onchange=atualizar;metrica.onchange=atualizar;$("busca").oninput=lista;
document.addEventListener("keydown",e=>{if(e.key==="Escape"){fixado=null;sair()}});
atualizar();
</script></html>"""


def carregar_nomes(codigos):
    cache = GEO.parent / "SP_nomes_municipios.json"
    try:
        if cache.exists():
            nomes = json.loads(cache.read_text(encoding="utf-8-sig"))
            if all(c in nomes for c in codigos):
                return nomes
        url = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/35/municipios"
        with urlopen(Request(url, headers={"User-Agent": "SpatialAnalysis/1.0"}), timeout=20) as r:
            lista = json.load(r)
        nomes = {str(m["id"]): m["nome"] for m in lista}
        cache.write_text(json.dumps(nomes, ensure_ascii=False), encoding="utf-8")
        return nomes
    except (OSError, ValueError, KeyError, TypeError) as erro:
        print("Nomes indisponíveis; usando códigos IBGE:", erro)
        return {}


# Configuração dos mapas PNG
ANO_PLOTS = 2025       # Use None para gerar os cinco anos.
MOSTRAR_PLOTS = True  # Mostra as figuras no Spyder.

PLOTS = {
    "inadimplencia": ("Default rate", "default_rate", "percent"),
    "exposicao": ("Financial exposure", "financial_exposure", "currency"),
    "pd_media": ("Average probability of default", "average_pd", "percent"),
    "alto_risco": ("High-risk companies", "high_risk_companies", "count"),
    "perda_esperada": ("Expected credit loss", "expected_credit_loss", "currency"),
}

def gerar_plots(features, dados):
    """Salva um mapa por indicador e ano selecionado."""
    try:
        import matplotlib.pyplot as plt
        import matplotlib as mpl
        import numpy as np
        from matplotlib.collections import PatchCollection
        from matplotlib.patches import PathPatch
        from matplotlib.path import Path as MplPath
        from matplotlib.ticker import FuncFormatter, MaxNLocator
    except ImportError as erro:
        raise RuntimeError(
            "Para gerar os PNGs, instale matplotlib no ambiente do Spyder: "
            "python -m pip install matplotlib"
        ) from erro

    anos = sorted(int(a) for a in dados) if ANO_PLOTS is None else [int(ANO_PLOTS)]
    if any(str(a) not in dados for a in anos):
        raise ValueError("Ano dos plots ausente na carteira.")

    latitudes = []
    for f in features:
        geom = f["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        latitudes.extend(p[1] for poly in polys for ring in poly for p in ring)
    fator = math.cos(math.radians((min(latitudes) + max(latitudes)) / 2))

    def caminho_poligono(polys):
        vertices, codes = [], []
        for poly in polys:
            for idx, ring in enumerate(poly):
                xy = [(p[0] * fator, p[1]) for p in ring]
                if xy[0] == xy[-1]:
                    xy = xy[:-1]
                if len(xy) < 3:
                    continue
                area = sum(x*y2 - x2*y for (x,y),(x2,y2) in zip(xy, xy[1:] + xy[:1]))
                # Orientação oposta para anéis internos.
                if (idx == 0 and area < 0) or (idx > 0 and area > 0):
                    xy.reverse()
                vertices.extend(xy + [xy[0]])
                codes.extend([MplPath.MOVETO] + [MplPath.LINETO] * (len(xy)-1)
                             + [MplPath.CLOSEPOLY])
        return MplPath(vertices, codes)

    codigos, patches = [], []
    for f in features:
        geom = f["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        codigos.append(str(f["properties"]["codarea"]))
        patches.append(PathPatch(caminho_poligono(polys)))

    def formato(v, unidade):
        if unidade == "percent":
            return f"{100*v:.1f}%"
        if unidade == "count":
            return f"{v:.0f}"
        return f"R$ {v:,.0f}".replace(",", ".")

    for ano in anos:
        municipios = dados[str(ano)]
        pasta = ROOT / "outputs" / "plots" / str(ano)
        pasta.mkdir(parents=True, exist_ok=True)
        for chave, (titulo, arquivo, unidade) in PLOTS.items():
            valores = np.array([
                municipios.get(c, {}).get(chave, float("nan")) for c in codigos
            ], dtype=float)
            # Mesma escala entre anos para cada indicador.
            maior = max((m[chave] for ms in dados.values() for m in ms.values()), default=0)
            limite = maior if maior > 0 else 1
            limites = np.linspace(0, limite, 6)
            cmap = mpl.colors.ListedColormap(
                ["#c5e2ff", "#8dbfed", "#5398d5", "#2874b8", "#124a88"]
            )
            cmap.set_bad("#555d69")
            norm = mpl.colors.BoundaryNorm(limites, cmap.N, clip=True)
            fig, ax = plt.subplots(figsize=(11, 8), facecolor="#101827")
            fig.subplots_adjust(left=.04, right=.88, top=.86, bottom=.13)
            ax.set_facecolor("#17263a")
            colecao = PatchCollection(patches, cmap=cmap, norm=norm,
                                      edgecolor="#8caacb", linewidth=.32)
            colecao.set_array(np.ma.masked_invalid(valores))
            ax.add_collection(colecao)
            ax.autoscale_view()
            ax.set_aspect("equal")
            ax.axis("off")
            cbar = fig.colorbar(colecao, ax=ax, fraction=.035, pad=.025, shrink=.76)
            cbar.ax.tick_params(colors="#e4edfa", labelsize=8)
            cbar.formatter = FuncFormatter(lambda v, pos: formato(v, unidade))
            cbar.update_ticks()
            fig.suptitle(f"{titulo} | São Paulo | {ano}",
                         color="#e4edfa", fontsize=19, fontweight="bold", y=.95)
            fig.text(.5, .055, "Synthetic credit portfolio · Municipal boundaries: IBGE",
                     color="#b7c9df", ha="center", fontsize=10)
            destino = pasta / f"{arquivo}_{ano}.png"
            fig.savefig(destino, dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
            print("PNG:", destino)
    if MOSTRAR_PLOTS:
        plt.show()
    else:
        plt.close("all")

def main():
    print("VERSÃO RÓTULOS V3 |", Path(__file__).resolve())
    features = carregar_malha()
    codigos = sorted(str(f["properties"]["codarea"]) for f in features)
    gerar_carteira(codigos)
    dados = agregar(codigos)
    caminhos = caminhos_svg(features)
    nomes = carregar_nomes(codigos)
    pagina = (HTML.replace("__PATHS__", json.dumps(caminhos))
              .replace("__DATA__", json.dumps(dados))
              .replace("__NAMES__", json.dumps(nomes).replace("<", "\\u003c")))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(pagina, encoding="utf-8")
    print("Municípios na malha:", len(codigos))
    for ano, municipios in sorted(dados.items()):
        print(f"{ano}: {len(municipios)} municípios com dados")
    print("Carteira editável:", DATA)
    print("Mapa:", OUTPUT)
    webbrowser.open(OUTPUT.as_uri())
    gerar_plots(features, dados)

if __name__ == "__main__":
    main()
