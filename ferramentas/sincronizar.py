#!/usr/bin/env python3
"""Atualiza o catálogo do site da Nale a partir dos produtos do app "Controle de Vendas".

Uso (a partir da raiz do repositório):
    python3 ferramentas/sincronizar.py --produtos PASTA_COM_JSON [--fotos-novas PASTA] [--data AAAA-MM-DD]

--produtos     pasta com um .json por produto, exportada do banco do app (coleção "products").
--fotos-novas  pasta com as fotos originais (<id>.jpg) que ainda não estão no site.
               Se faltar alguma, o script lista os ids em "fotos_faltando" e não altera nada.

O que faz: gera a lista PRODUTOS dentro de site/index.html, atualiza a data do estoque,
cria as fotos novas (versão da vitrine + versão grande para o zoom), e gera
build/artifact.html (a mesma página no formato do link do Claude).
Nunca inventa dados: preço, cores, tamanhos e estoque vêm do app.
Produtos sem foto ficam fora do site até receberem uma foto.
Produtos marcados como ocultos na aba "Site" do app (campo ocultoSite) também ficam fora; ao desmarcar, voltam como estavam.
Imprime um resumo em JSON no final.
"""
import argparse, datetime, glob, json, os, re, shutil, sys, unicodedata
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(RAIZ, "site", "index.html")
IMG = os.path.join(RAIZ, "site", "img")
CONF = os.path.join(RAIZ, "ferramentas", "catalogo-config.json")
BUILD = os.path.join(RAIZ, "build")
SIZES = ["PP", "P", "M", "G", "GG"]
ORDEM = ["busy", "active", "full", "shop", "shower", "macaquito", "clean"]
# cabeçalho da página no formato do link do Claude (o site completo tem o <head> do Netlify)
CABECALHO_ARTIFACT = '<title>Nale Oficial</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def aid(u):
    m = re.search(r"([0-9a-f]{32})", u or "")
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--produtos", required=True)
    ap.add_argument("--fotos-novas", default="")
    ap.add_argument("--data", default="")
    a = ap.parse_args()
    conf = json.load(open(CONF))
    mapa, cor_fotos, fixos = conf["mapa_fotos"], conf["cor_das_fotos"], conf["ids_fixos"]
    novas_criadas, faltando, avisos = [], [], []

    def foto(asset, nome):
        if not asset:
            return None
        if asset in mapa:
            return "img/" + mapa[asset]
        orig = os.path.join(a.fotos_novas, asset + ".jpg") if a.fotos_novas else ""
        if not orig or not os.path.exists(orig):
            faltando.append(asset)
            return None
        fn = nome + ".jpg"
        n = 2
        while fn in mapa.values():
            fn = f"{nome}-{n}.jpg"; n += 1
        im = Image.open(orig).convert("RGB")
        w0 = im.size
        im.thumbnail((1100, 1100))
        im.save(os.path.join(IMG, fn), quality=82, optimize=True)
        novas_criadas.append("img/" + fn)
        if w0[0] > im.size[0]:
            shutil.copy(orig, os.path.join(IMG, "hd", fn))
            novas_criadas.append("img/hd/" + fn)
        mapa[asset] = fn
        return "img/" + fn

    prods, vistos, sem_foto, ocultos = [], {}, [], []
    arquivos = sorted(f for f in glob.glob(os.path.join(a.produtos, "*.json")) if not os.path.basename(f).startswith("."))
    for f in arquivos:
        k = os.path.basename(f)[:-5]
        d = json.load(open(f))
        if d.get("exemplo"):
            continue
        if d.get("ocultoSite"):          # a Nalanda escolheu ocultar do site (aba Site do app); nada é apagado
            ocultos.append(d.get("nome", "").strip())
            continue
        vs = d.get("variantes") or [{"cor": d.get("cor") or "Única", "estoque": d.get("estoque", {})}]
        sig = (d.get("nome", "").strip().lower(), json.dumps(vs, sort_keys=True))
        if sig in vistos:
            avisos.append(f"produto duplicado ignorado: {d.get('nome')}")
            continue
        vistos[sig] = k
        pid = fixos.get(k) or slug(d["nome"])
        if any(p["id"] == pid for p in prods):
            pid = pid + "-" + slug(vs[0].get("cor", "x"))
        capa = foto(aid(d.get("foto")), pid)
        cores = []
        for v in vs:
            est = {z: int((v.get("estoque") or {}).get(z) or 0) for z in SIZES if z in (v.get("estoque") or {})}
            c = {"cor": v.get("cor", "Única"), "estoque": est}
            vf = foto(aid(v.get("foto")), pid + "-" + slug(c["cor"]))
            if vf and vf != capa:
                c["foto"] = vf
            cores.append(c)
        p = {"id": pid, "nome": d["nome"].strip(), "preco": float(d.get("preco") or 0), "foto": capa or "", "cores": cores}
        nomes = {c["cor"] for c in cores}
        fontes = [(fo.get("url"), fo.get("cor", "")) for fo in d.get("fotos") or []] or [(d.get("foto"), "")]
        fl = []
        for j, (u, cr) in enumerate(fontes):
            src = foto(aid(u), pid + ("-" + str(j + 1) if d.get("fotos") else ""))
            if not src:
                continue
            if not cr:
                cr = cor_fotos.get(aid(u), "")
            if cr and cr not in nomes:
                cr = ""
            if src not in [x["src"] for x in fl]:
                fl.append({"src": src, "cor": cr})
        for c in cores:
            if c.get("foto") and c["foto"] not in [x["src"] for x in fl]:
                fl.append({"src": c.pop("foto"), "cor": c["cor"]})
            elif c.get("foto"):
                for x in fl:
                    if x["src"] == c["foto"] and not x["cor"]:
                        x["cor"] = c["cor"]
                c.pop("foto")
        if fl:
            p["fotos"] = fl
            p["foto"] = fl[0]["src"]
        if d.get("criadoEm"):
            p["cad"] = d["criadoEm"]
        if isinstance(d.get("novidade"), bool):
            p["novidade"] = d["novidade"]
        if not p["foto"]:
            sem_foto.append(p["nome"])
            continue
        prods.append(p)

    if faltando:
        print(json.dumps({"ok": False, "fotos_faltando": sorted(set(faltando))}, ensure_ascii=False))
        sys.exit(3)

    prods.sort(key=lambda p: (ORDEM.index(p["id"]) if p["id"] in ORDEM else 99, p["nome"]))

    def js(p):
        s = json.dumps(p, ensure_ascii=False)
        s = re.sub(r'"(\w+)":', r"\1:", s)
        return "  " + s.replace(".0,", ",").replace(".0}", "}")

    novo = "const PRODUTOS=[\n" + ",\n".join(js(p) for p in prods) + "\n];"
    html = open(SITE).read()
    m = re.search(r"const PRODUTOS=\[.*?\n\];", html, re.S)
    antigo = eval_produtos(m.group(0))
    html = html[: m.start()] + novo + html[m.end() :]
    data = a.data or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-4))).strftime("%Y-%m-%d")  # horário de Porto Velho
    html = re.sub(r'const ESTOQUE_DATA="[\d-]+";', f'const ESTOQUE_DATA="{data}";', html)
    hd = sorted(f for f in os.listdir(os.path.join(IMG, "hd")) if f.endswith(".jpg"))
    html = re.sub(r"const HD=new Set\(\[.*?\]\)", "const HD=new Set(" + json.dumps(hd) + ")", html)
    cores_conhecidas = set(re.findall(r'"([^"]+)":"#[0-9A-Fa-f]{6}"', re.search(r"const CORES=\{.*?\};", html).group(0)))
    cores_sem_tom = sorted({c["cor"] for p in prods for c in p["cores"]} - cores_conhecidas)
    open(SITE, "w").write(html)
    conf["mapa_fotos"] = mapa
    json.dump(conf, open(CONF, "w"), ensure_ascii=False, indent=1, sort_keys=True)

    # página no formato do link do Claude
    os.makedirs(BUILD, exist_ok=True)
    corpo = html[html.find('<link rel="preconnect"') :].replace("</head>\n<body>\n", "", 1)
    corpo = corpo[: corpo.rfind("\n</body>\n</html>")] + "\n"
    open(os.path.join(BUILD, "artifact.html"), "w").write(CABECALHO_ARTIFACT + corpo)

    print(json.dumps({"ok": True, "data_estoque": data, "produtos_no_site": len(prods),
                      "mudancas": comparar(antigo, prods), "sem_foto_fora_do_site": sem_foto, "ocultos_pela_nalanda": sorted(ocultos),
                      "cores_sem_tom_definido": cores_sem_tom, "fotos_novas": novas_criadas, "avisos": avisos},
                     ensure_ascii=False, indent=1))


def eval_produtos(bloco):
    """Lê a lista PRODUTOS atual (formato JS simples) para comparar com a nova."""
    corpo = bloco[len("const PRODUTOS="):].rstrip(";")
    corpo = re.sub(r"([{,]\s*)(\w+):", r'\1"\2":', corpo)
    try:
        return json.loads(corpo)
    except Exception:
        return []


def comparar(antes, depois):
    A = {p["id"]: p for p in antes}
    D = {p["id"]: p for p in depois}
    out = []
    for i, p in D.items():
        q = A.get(i)
        if not q:
            out.append(f"NOVO: {p['nome']} (R$ {p['preco']:.2f})")
            continue
        if q["preco"] != p["preco"]:
            out.append(f"PREÇO: {p['nome']} R$ {q['preco']:.2f} -> R$ {p['preco']:.2f}")
        if q["nome"] != p["nome"]:
            out.append(f"NOME: {q['nome']} -> {p['nome']}")
        ea = {c["cor"]: c["estoque"] for c in q["cores"]}
        ed = {c["cor"]: c["estoque"] for c in p["cores"]}
        if ea != ed:
            out.append(f"ESTOQUE: {p['nome']}: {ea} -> {ed}")
        if [f["src"] for f in q.get("fotos", [])] != [f["src"] for f in p.get("fotos", [])]:
            out.append(f"FOTOS: {p['nome']}")
    for i, q in A.items():
        if i not in D:
            out.append(f"SAIU DO SITE: {q['nome']}")
    return out


if __name__ == "__main__":
    main()
