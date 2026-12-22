"""gera tudo que é card do perfil, no tema claro e no escuro: títulos, sobre, skills, projetos e contato.

todos os cards têm uma folga transparente à direita, então no readme eles ficam colados (sem espaço entre as tags)
e as bordas de todas as linhas se alinham. a abertura (assets/perfil/abertura.webp) é uma gravação do portfólio: início e sobre mim.

uso: python scripts/cards.py  (precisa de: pip install fonttools brotli)
     python scripts/cards.py skills contato  (gera só essas pastas de assets/)
"""
import base64, io, re, sys, urllib.request
from functools import lru_cache
from html import escape, unescape
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

RAIZ = Path(__file__).resolve().parent.parent
# stix two text em tudo (licença ofl, github.com/stipub/stixfonts), sempre em itálico: a mesma letra do portfólio.
# o github não deixa trocar a fonte do readme, então cada svg leva dentro dele só as letras que usa.
RESERVA = 'Georgia,serif'
CORTES = {'titulo': 'STIXTwoText-BoldItalic', 'forte': 'STIXTwoText-BoldItalic', 'normal': 'STIXTwoText-MediumItalic'}



@lru_cache
def corte(nome):
    return (RAIZ / 'scripts' / 'arte' / 'fontes' / f'{CORTES[nome]}.ttf').read_bytes()


@lru_cache
def metrica(nome):
    f = TTFont(io.BytesIO(corte(nome)))
    return f.getBestCmap(), f['hmtx'], f['head'].unitsPerEm


def largura(txt, nome, tam):
    """largura do texto em px, letra por letra (cada letra tem a sua)."""
    mapa, hmtx, em = metrica(nome)
    return sum(hmtx[mapa[ord(c)]][0] for c in txt) * tam / em


def quebra(txt, nome, tam, maximo):
    """quebra o texto em linhas parecidas que cabem na largura máxima, sem deixar palavra sozinha no fim."""
    def linhas(limite):
        saida = ['']
        for p in txt.split():
            junto = f'{saida[-1]} {p}'.strip()
            if largura(junto, nome, tam) <= limite:
                saida[-1] = junto
            else:
                saida.append(p)
        return saida

    melhor = linhas(maximo)
    while len(tenta := linhas(maximo - 4)) == len(melhor):
        melhor, maximo = tenta, maximo - 4
    return melhor


def com_fonte(svg):
    """embute no svg os cortes das fontes que ele usa, só com as letras que aparecem."""
    letras = ''.join(unescape(x) for x in re.findall(r'>([^<>{}]+)<', svg))
    faces = ''
    for nome in CORTES:
        if f'font-family:{nome},' not in svg:
            continue
        f = TTFont(io.BytesIO(corte(nome)))
        op = Options(flavor='woff2', layout_features=['kern'])
        sub = Subsetter(op)
        sub.populate(text=letras)
        sub.subset(f)
        f.flavor = 'woff2'
        buf = io.BytesIO()
        f.save(buf)
        faces += f'@font-face{{font-family:{nome};font-weight:100 900;src:url(data:font/woff2;base64,{base64.b64encode(buf.getvalue()).decode()}) format("woff2")}}'
    return svg.replace('<style>', '<style>' + faces, 1)


PROJETOS = [
    ('taubate', 'azul', 'taubaté esportes',
     'portal esportivo que dá visibilidade a modalidades com pouco destaque na mídia local: handebol, tênis de mesa e vôlei.',
     'react.js · tailwind css · vite'),
    ('he4rt-quiz', 'roxo', 'he4rt quiz',
     'bot de discord que publica uma pergunta diária sobre tecnologia para a comunidade he4rt developers.',
     'python · discord'),
    ('f1', 'vermelho', 'fórmula 1: lights out',
     'site interativo com largada animada, som de motor v6 sintetizado no navegador e volta simulada em interlagos.',
     'html · css · javascript'),
    ('buzina', 'vermelho', 'buzina de bibi',
     'portfólio pessoal com animações, efeitos sonoros e alternância entre os temas vermelho e roxo.',
     'html · css · javascript'),
]

TEMAS = {
    'dark': dict(bg='#09090c', borda='#1d1d23', tx='#f5f1f0', mu='#968e93', ac='#e10600'),
    'light': dict(bg='#ffffff', borda='#f5d4d2', tx='#1f1416', mu='#6b5c5f', ac='#e10600'),
}

CORES = {
    'azul': {'dark': '#3b82f6', 'light': '#2563eb'},
    'vermelho': {'dark': '#e10600', 'light': '#e10600'},
    'roxo': {'dark': '#a855f7', 'light': '#7c3aed'},
}

L, A = 420, 208
FOLGA = 10  # respiro transparente à direita do card; a esquerda fica rente, para tudo se alinhar por ela


def caixa(l, a):
    return f'width="{l + FOLGA}" height="{a}" viewBox="0 0 {l + FOLGA} {a}"'


# animação: o github mostra svg como imagem, então só roda o que é css dentro do próprio arquivo (sem js, sem hover).
# o que fica parado é sempre a versão completa, para quem desliga animações no sistema.
ICONES_CSS = '''.i{opacity:0;transform-box:fill-box;transform-origin:center;animation:entra .5s cubic-bezier(.2,.8,.2,1.3) var(--d) forwards,pula 6s ease-in-out calc(var(--d) + 2s) infinite}
@keyframes entra{from{opacity:0;transform:scale(.4)}to{opacity:1;transform:none}}
@keyframes pula{0%,12%,100%{transform:none}6%{transform:translateY(-7px)}}
@media (prefers-reduced-motion:reduce){.i{animation:none;opacity:1}}'''


def luz(l, a, rx, cor, atraso=0, dur=7):
    """uma luz que dá a volta na borda do card, como um carro na pista."""
    tracos = ''.join(
        f'<rect class="luz" x="1" y="1" width="{l - 2}" height="{a - 2}" rx="{rx}" pathLength="100" fill="none" stroke="{cor}" '
        f'stroke-width="2" stroke-linecap="round" stroke-opacity="{op}" stroke-dasharray="{tam} {100 - tam}" stroke-dashoffset="{tam}"/>'
        for tam, op in ((16, .25), (10, .45), (4, 1)))
    # todas as camadas terminam no mesmo ponto: o rastro some para trás
    return f'''<style>.luz{{animation:volta {dur}s linear {-atraso}s infinite}}@keyframes volta{{to{{stroke-dashoffset:var(--f)}}}}
@media (prefers-reduced-motion:reduce){{.luz{{display:none}}}}</style>''' + re.sub(
        r'class="luz"(.*?)stroke-dashoffset="(\d+)"', lambda m: f'class="luz" style="--f:{int(m[2]) - 100}"{m[1]}stroke-dashoffset="{m[2]}"', tracos)


def card(titulo, desc, stack, cor, tema, atraso=0):
    t = TEMAS[tema]
    ac = CORES[cor][tema]
    corpo = f'<text class="t" x="30" y="75">{escape(titulo)}</text>'
    corpo += ''.join(f'<text class="d" x="30" y="{105 + 21 * i}">{escape(l)}</text>' for i, l in enumerate(quebra(desc, 'normal', 17, L - 60)))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" {caixa(L, A)} role="img" aria-label="{escape(titulo)}: {escape(desc)}">
<defs><radialGradient id="brilho" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(35 34) scale(260 170)">
<stop offset="0" stop-color="{ac}" stop-opacity="{.16 if tema == "dark" else .09}"/><stop offset="1" stop-color="{ac}" stop-opacity="0"/></radialGradient></defs>
<style>
text{{font-family:normal,{RESERVA}}}
.t{{font-family:titulo,{RESERVA};font-size:28px;fill:{t["tx"]}}} .d{{font-size:17px;fill:{t["mu"]}}} .s{{font-family:forte,{RESERVA};font-size:16.5px;font-weight:700;fill:{ac}}}
.conteudo{{opacity:0;animation:sobe .7s cubic-bezier(.2,.8,.2,1) .1s forwards}}
.ponto{{animation:pisca 2.4s ease-in-out infinite}}
.seta{{animation:vai 2.4s ease-in-out infinite}}
@keyframes vai{{50%{{transform:translate(4px,-4px)}}}}
@keyframes sobe{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
@keyframes pisca{{50%{{opacity:.35}}}}
@media (prefers-reduced-motion:reduce){{.conteudo{{animation:none;opacity:1}}.ponto,.seta{{animation:none}}}}
</style>
<rect x=".5" y=".5" width="{L - 1}" height="{A - 1}" rx="28" fill="{t["bg"]}"/>
<rect x=".5" y=".5" width="{L - 1}" height="{A - 1}" rx="28" fill="url(#brilho)" stroke="{ac}" stroke-opacity="{.45 if tema == "dark" else .35}"/>
{luz(L, A, 27.5, ac, atraso)}
<g class="conteudo">
<circle class="ponto" cx="35" cy="34" r="4" fill="{ac}"/>
<path class="seta" d="M{L - 41} 39l9-9m-7 0h7v7" fill="none" stroke="{ac}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
{corpo}
<text class="s" x="30" y="{A - 24}">{escape(stack)}</text>
</g>
</svg>'''


SKILLS = [
    ('front-end', 'front-end', ['html', 'css', 'js', 'react', 'tailwind']),
    ('back-end', 'back-end', ['php', 'mysql', 'mariadb', 'python']),
    ('ferramentas', 'ferramentas', ['git', 'github', 'figma', 'vscode', 'npm', 'claude']),
]

AS, ICONE, VAO = 74, 30, 9


def icone(nome, tema):
    # mariadb e claude não existem no skillicons: vêm do portfólio
    local = RAIZ / 'scripts' / 'arte' / 'icones' / f'{nome}.svg'
    if local.exists():
        return base64.b64encode(local.read_bytes()).decode()
    url = f'https://skillicons.dev/icons?i={nome}&theme={tema}'
    req = urllib.request.Request(url, headers={'User-Agent': 'buzina-cards'})
    return base64.b64encode(urllib.request.urlopen(req).read()).decode()


def card_skill(titulo, icones, tema):
    t = TEMAS[tema]
    lado, vao = ICONE, VAO
    x0 = 22
    # o card tem a largura do que está dentro; no readme, a largura de cada um é (LS + FOLGA) / 870 * 99%
    LS = 2 * x0 + len(icones) * lado + (len(icones) - 1) * vao
    imgs = ''.join(
        f'<image class="i" style="--d:{.15 + i * .12:.2f}s" x="{x0 + i * (lado + vao):.1f}" y="{(AS - lado) / 2:.0f}" '
        f'width="{lado}" height="{lado}" href="data:image/svg+xml;base64,{icone(n, tema)}"><title>{n}</title></image>'
        for i, n in enumerate(icones))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" {caixa(LS, AS)} role="img" aria-label="{titulo}: {", ".join(icones)}">
<style>
{ICONES_CSS}
</style>
<rect x=".5" y=".5" width="{LS - 1}" height="{AS - 1}" rx="28" fill="{t["bg"]}" stroke="{t["borda"]}"/>
{imgs}
</svg>'''


# (arquivo, linha de cima, linha de baixo, ícone, é link?)
CONTATOS = [
    ('portfolio', 'portfólio', 'buzina de bibi', 'portfolio', True),
    ('linkedin', 'linkedin', 'in/biancavs', 'linkedin', True),
    ('instagram', 'instagram', '@biibii_crf', 'instagram', True),
]

# marcas desenhadas numa caixa de 24×24, em branco sobre o círculo da cor da marca
MARCAS = {
    'linkedin': ('#0a66c2', '''<g fill="#fff" transform="translate(-1.6 0)"><circle cx="8" cy="6.9" r="1.95"/><rect x="6.3" y="10" width="3.4" height="8.6" rx=".5"/>
<path d="M11.6 10h3.2v1.5c.6-1 1.7-1.8 3.3-1.8 2.6 0 3.6 1.7 3.6 4.4v4.5h-3.3v-4c0-1.2-.4-2-1.5-2-1.2 0-1.8.9-1.8 2v4h-3.5z"/></g>'''),
    'instagram': ('url(#ig)', '''<g fill="none" stroke="#fff" stroke-width="1.9"><rect x="5" y="5" width="14" height="14" rx="4.3"/><circle cx="12" cy="12" r="3.3"/></g>
<circle cx="16.1" cy="7.9" r="1.1" fill="#fff"/>'''),
    'portfolio': (None, '''<g fill="none" stroke="#fff" stroke-width="1.7"><circle cx="12" cy="12" r="7"/><ellipse cx="12" cy="12" rx="3" ry="7"/><path d="M5 12h14"/></g>'''),
}

LP, AP, R = 280, 76, 18


def pilula(cima, baixo, marca, link, tema, atraso=0):
    t = TEMAS[tema]
    cor, desenho = MARCAS[marca]
    cor = cor or t['ac']
    seta = f'<path class="seta" d="M246 43l9-9m-7 0h7v7" fill="none" stroke="{t["mu"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>' if link else ''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" {caixa(LP, AP)} role="img" aria-label="{escape(cima)}: {escape(baixo)}">
<defs><radialGradient id="ig" cx="30%" cy="107%" r="150%"><stop offset="0" stop-color="#fdf497"/><stop offset=".05" stop-color="#fdf497"/><stop offset=".45" stop-color="#fd5949"/><stop offset=".6" stop-color="#d6249f"/><stop offset=".9" stop-color="#285aeb"/></radialGradient></defs>
<style>text{{font-family:normal,{RESERVA}}}.v{{font-family:titulo,{RESERVA}}}
.seta{{animation:vai 2.4s ease-in-out {atraso:.1f}s infinite}}@keyframes vai{{50%{{transform:translate(4px,-4px)}}}}
@media (prefers-reduced-motion:reduce){{.seta{{animation:none}}}}</style>
<rect x=".5" y=".5" width="{LP - 1}" height="{AP - 1}" rx="{(AP - 1) / 2}" fill="{t["bg"]}" stroke="{t["borda"]}"/>
<circle cx="42" cy="38" r="{R}" fill="{cor}"/>
<g transform="translate({42 - R} {38 - R}) scale({2 * R / 24:.4f})">{desenho}</g>
<text x="74" y="33" font-size="16" fill="{t["mu"]}">{escape(cima)}</text>
<text class="v" x="74" y="55" font-size="19" fill="{t["tx"]}">{escape(baixo)}</text>{seta}
</svg>'''


# (arquivo, texto) dos títulos de cada parte do readme
TITULOS = [('sobre', 'sobre mim'), ('stack', 'linguagens e ferramentas'), ('projetos', 'projetos em destaque'), ('contato', 'contato')]


def titulo(txt, tema):
    t = TEMAS[tema]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" {caixa(860, 50)} role="img" aria-label="{escape(txt)}">
<style>text{{font-family:titulo,{RESERVA};font-size:38px;fill:{t["tx"]}}}</style>
<text x="4" y="36">{escape(txt)}</text>
</svg>'''


# o texto do sobre mim, um parágrafo por item; o que está entre asteriscos fica em destaque
SOBRE = [
    'transformo layout em *produto de verdade*. sou *formada em front-end* e entrego *interfaces responsivas* com javascript, react e tailwind, com precisão visual, componentes reutilizáveis e animações que orientam sem atrapalhar a leitura.',
    'em paralelo, estudo *back-end* com php, sql e mariadb para me tornar *full-stack developer*.',
]


def sobre(tema):
    """o texto do sobre mim, com a barra vermelha do lado, como no portfólio."""
    t = TEMAS[tema]
    linhas, y = '', 24
    for paragrafo in SOBRE:
        aberto = False
        # mede tudo em negrito, que é mais largo, por isso o limite passa um pouco dos 836 livres
        for l in quebra(paragrafo, 'titulo', 20.5, 870):
            # um destaque que passa de uma linha para a outra é fechado e reaberto
            l = '*' * aberto + l
            aberto = l.count('*') % 2 == 1
            l += '*' * aberto
            linhas += f'<text x="24" y="{y}">' + re.sub(r'\*(.+?)\*', r'<tspan class="b">\1</tspan>', escape(l)) + '</text>\n'
            y += 29
        y += 13
    alt = y - 29
    return f'''<svg xmlns="http://www.w3.org/2000/svg" {caixa(860, alt)} role="img" aria-label="{escape(' '.join(SOBRE).replace('*', ''))}">
<style>text{{font-family:normal,{RESERVA};font-size:20.5px;fill:{t["mu"]}}}.b{{font-family:titulo,{RESERVA};fill:{t["tx"]}}}
.barra{{transform-box:fill-box;transform-origin:top;animation:desce .9s cubic-bezier(.2,.8,.2,1)}}
@keyframes desce{{from{{transform:scaleY(0)}}}}
@media (prefers-reduced-motion:reduce){{.barra{{animation:none}}}}</style>
<rect class="barra" x="4" y="3" width="3" height="{alt - 6}" rx="1.5" fill="{t["ac"]}"/>
{linhas}</svg>'''


def grava(pasta, nome, desenha):
    if sys.argv[1:] and pasta not in sys.argv[1:]:
        return
    d = RAIZ / 'assets' / pasta
    d.mkdir(parents=True, exist_ok=True)
    for tema, fim in (('light', ''), ('dark', '-dark')):
        (d / f'{nome}{fim}.svg').write_text(com_fonte(desenha(tema)), encoding='utf-8')


def main():
    for i, (nome, cor, tit, desc, stack) in enumerate(PROJETOS):
        grava('projetos', nome, lambda tema: card(tit, desc, stack, cor, tema, i * 1.75))
    for nome, tit, icones in SKILLS:
        grava('skills', nome, lambda tema: card_skill(tit, icones, tema))
    for i, (nome, cima, baixo, marca, link) in enumerate(CONTATOS):
        grava('contato', nome, lambda tema: pilula(cima, baixo, marca, link, tema, i * .3))
    for nome, txt in TITULOS:
        grava('titulos', nome, lambda tema: titulo(txt, tema))
    grava('sobre', 'sobre', sobre)
    print('cards gerados')


if __name__ == '__main__':
    main()
