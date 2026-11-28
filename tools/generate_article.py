"""
generate_article.py
===================
Gera automaticamente um novo artigo para o blog da Nexxus usando a API do Gemini.

Como funciona:
  1. Lê os slugs existentes em artigo.html para não repetir temas
  2. Chama a API Gemini para gerar um artigo completo em HTML
  3. Injeta o novo artigo no array BLOG_POSTS_DB de artigo.html
  4. Atualiza blog.html para listar o novo artigo na grade
  5. Salva e está pronto para commit + push

Uso:
  python tools/generate_article.py                   # tema aleatório/trend
  python tools/generate_article.py --topic "cold email B2B"  # tema específico

Variáveis de ambiente:
  GEMINI_API_KEY   — chave da API Gemini (obrigatório)
  GITHUB_TOKEN     — token para push automático (opcional, usado no CI)
"""

import os
import re
import sys
import html
import json
import time
import random
import argparse
import textwrap
from datetime import datetime

# ---------------------------------------------------------------------------
# Dependência: google-genai (SDK atual, importada sob demanda na geração)
# ---------------------------------------------------------------------------
def _load_genai():
    try:
        from google import genai
        from google.genai import types as genai_types
    except ImportError:
        print("Instalando google-genai...")
        os.system(f"{sys.executable} -m pip install google-genai --quiet")
        from google import genai
        from google.genai import types as genai_types
    return genai, genai_types

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTIGO_HTML = os.path.join(BASE_DIR, "artigo.html")
BLOG_HTML   = os.path.join(BASE_DIR, "blog.html")
INDEX_HTML  = os.path.join(BASE_DIR, "index.html")

MESES_PT = {
    1:"Janeiro",2:"Fevereiro",3:"Março",4:"Abril",5:"Maio",6:"Junho",
    7:"Julho",8:"Agosto",9:"Setembro",10:"Outubro",11:"Novembro",12:"Dezembro"
}

# ---------------------------------------------------------------------------
# Banco de temas (IA escolhe um diferente dos existentes)
# ---------------------------------------------------------------------------
TOPIC_POOL = [
    "Como montar um ICP (Ideal Customer Profile) perfeito para vendas B2B",
    "Cold Calling 2.0: roteiro de ligação que converte para operações B2B",
    "Sales Velocity: como medir e aumentar a velocidade do seu pipeline",
    "Fluxo de cadência multicanal: e-mail + LinkedIn + WhatsApp + ligação",
    "Como reduzir o no-show em reuniões de vendas B2B",
    "SPIN Selling na prática: perguntas que fecham contratos B2B",
    "Account-Based Marketing (ABM) aplicado à prospecção outbound",
    "Como estruturar um playbook de vendas do zero",
    "Métricas de SDR: quais indicadores realmente importam",
    "Handoff SDR → Closer: como fazer a passagem de bastão sem perder deals",
    "Precificação de serviços B2B: estratégias para aumentar o ticket médio",
    "CRM na prática: como configurar o Kommo para operações outbound",
    "Scripts de prospecção para LinkedIn que geram respostas",
    "Como contratar e treinar SDRs de alta performance",
    "Objeções de vendas B2B: como contornar 'não temos budget' e 'já temos fornecedor'",
    "Inteligência de mercado: como usar sinais de compra para prospectar melhor",
    "Revenue Operations (RevOps): o que é e como implementar",
    "Sales Enablement: como preparar sua equipe para vender mais",
    "Pipeline review semanal: o ritual que separa times de alta performance",
    "Como calcular o LTV (Lifetime Value) e usá-lo para priorizar clientes",
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_existing_slugs(html_content: str) -> list[str]:
    return re.findall(r'"slug":\s*"([^"]+)"', html_content)


def slugify(text: str) -> str:
    text = text.lower()
    replacements = {
        "á":"a","à":"a","ã":"a","â":"a","é":"e","ê":"e","í":"i","ó":"o",
        "ô":"o","õ":"o","ú":"u","ü":"u","ç":"c","ñ":"n"," ":"-","(":"",
        ")":"","'":"","\"":"",",":"","?":"","!":"",":":""
    }
    for k,v in replacements.items():
        text = text.replace(k,v)
    text = re.sub(r'[^a-z0-9\-]','', text)
    text = re.sub(r'-+','-', text).strip('-')
    return text[:60]


def date_pt() -> str:
    now = datetime.now()
    return f"{now.day:02d} de {MESES_PT[now.month]} de {now.year}"


def read_time(content_html: str) -> str:
    words = len(re.sub('<[^>]+>','', content_html).split())
    minutes = max(3, round(words / 200))
    return f"{minutes} min de leitura"

# ---------------------------------------------------------------------------
# Geração via Gemini
# ---------------------------------------------------------------------------

ARTICLE_PROMPT = """\
Você é um especialista sênior em vendas B2B e operações comerciais no Brasil.
Escreva um artigo aprofundado e prático para o blog da Nexxus Agência Comercial.

TEMA: {topic}
ANO ATUAL: {year}

INSTRUÇÕES:
- Título chamativo, direto ao ponto (máximo 70 chars)
- Categoria: escolha EXATAMENTE UMA entre "Terceirização Comercial", "Vendas B2B", "Estratégia" ou "Métricas & SDR"
- Resumo de 1 frase (máximo 180 chars) — usado como meta description
- Conteúdo HTML completo do artigo com:
  * Lead (parágrafo de abertura forte em <p class="text-lg ...">)
  * 3 a 4 seções com <h2> e parágrafos <p>
  * 1 lista <ul> com insights práticos
  * 1 caixa de conclusão/recomendação no final
  * Tom: especialista, direto, sem floreios, com dados e exemplos reais do mercado BR
  * Use as classes CSS exatamente como no exemplo abaixo

CLASSES CSS A USAR (não mude):
  Lead:       class="text-lg text-slate-700 font-normal leading-relaxed mb-8"
  H2:         class="text-2xl md:text-3xl font-bold text-slate-950 uppercase font-heading mt-10 mb-4 border-b border-slate-200 pb-3"
  Parágrafo:  class="text-slate-700 font-light leading-relaxed mb-6"
  Lista:      class="space-y-3 text-slate-700 font-light mb-8 list-disc list-inside bg-slate-50 p-6 rounded-2xl border border-slate-200"
  Conclusão:  <div class="bg-slate-50 p-6 rounded-2xl border border-nexxus-blue-500/30 my-8"> com <h3 class="text-xl font-bold text-nexxus-blue-600 uppercase font-heading mb-3"> e <p class="text-slate-700 text-sm font-light leading-relaxed">

RETORNE APENAS um JSON válido (sem markdown, sem ```):
{{
  "title": "...",
  "category": "...",
  "summary": "...",
  "readTime": "X min de leitura",
  "content_html": "<p class=\\"text-lg text-slate-700 font-normal leading-relaxed mb-8\\">...</p>\\n<h2 ...>...</h2>..."
}}
"""

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
FALLBACK_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.8-flash-lite",
    "gemini-2.5-flash-lite",
]


def _candidate_models(client) -> list[str]:
    candidates = [GEMINI_MODEL] + [m for m in FALLBACK_MODELS if m != GEMINI_MODEL]
    try:
        discovered = []
        for m in client.models.list():
            name = (getattr(m, "name", "") or "").replace("models/", "")
            actions = getattr(m, "supported_actions", None) or []
            if (
                "gemini" in name
                and "flash" in name
                and not any(x in name for x in ("audio", "tts", "image", "embedding", "live", "thinking", "001"))
                and (not actions or "generateContent" in actions)
            ):
                discovered.append(name)
        for name in sorted(set(discovered), reverse=True):
            if name not in candidates:
                candidates.append(name)
    except Exception as e:
        print(f"  [WARN] Não foi possível listar modelos disponíveis: {e}")
    return candidates


def generate_article(topic: str, api_key: str) -> dict:
    genai, genai_types = _load_genai()
    client = genai.Client(api_key=api_key)

    prompt = ARTICLE_PROMPT.format(topic=topic, year=datetime.now().year)
    candidates = _candidate_models(client)
    last_error = None

    for model_name in candidates:
        for attempt in range(1, 4):
            try:
                print(f"  Gerando artigo com {model_name} (tentativa {attempt}/3): '{topic}'...")
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=genai_types.GenerateContentConfig(
                        temperature=0.7,
                        max_output_tokens=8192,
                        response_mime_type="application/json",
                    )
                )
                raw = response.text.strip()
                raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
                raw = re.sub(r'\s*```$', '', raw, flags=re.MULTILINE)
                return json.loads(raw)
            except Exception as e:
                last_error = e
                msg = str(e)
                print(f"  [WARN] Falha em {model_name} (tentativa {attempt}/3): {msg[:240]}")
                # Erro 404 (modelo inexistente/descontinuado): pula direto para o próximo modelo
                if "404" in msg or "NOT_FOUND" in msg:
                    break
                # Erro transitório (503/429/overloaded/unavailable): aguarda e tenta novamente
                if any(k in msg for k in ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "high demand")):
                    if attempt < 3:
                        wait_s = attempt * 8
                        print(f"  Aguardando {wait_s}s antes de tentar novamente...")
                        time.sleep(wait_s)
                        continue
                break

    raise RuntimeError(f"Não foi possível gerar artigo com nenhum modelo ({candidates}): {last_error}")

# ---------------------------------------------------------------------------
# Injeção no artigo.html
# ---------------------------------------------------------------------------

COVER_PLACEHOLDER = "nexxusagencia.com.br/assets/article-checklist-terceirizacao-b2b.jpg"

COVER_POOL = [
    "nexxusagencia.com.br/assets/article-cadencia-multicanal.jpg",
    "nexxusagencia.com.br/assets/article-inteligencia-sinais.jpg",
    "nexxusagencia.com.br/assets/article-handoff-sdr-closer.jpg",
    "nexxusagencia.com.br/assets/article-benchmark-sdr-metricas.jpg",
    "nexxusagencia.com.br/assets/article-reducao-noshow-reuniao.jpg",
    "nexxusagencia.com.br/assets/article-closer-fechando-contrato.jpg",
    "nexxusagencia.com.br/assets/article-matriz-decisao-b2b.jpg",
    "nexxusagencia.com.br/assets/article-janela-rampa-vendas.jpg",
    "nexxusagencia.com.br/assets/article-custos-clt-vs-bpo.jpg",
    "nexxusagencia.com.br/assets/article-precificacao-bpo.jpg",
    COVER_PLACEHOLDER,
]


def pick_cover_image(artigo_content: str) -> str:
    unused = [img for img in COVER_POOL if img not in artigo_content]
    pool = unused if unused else COVER_POOL
    return random.choice(pool)


def map_data_category(category: str) -> str:
    norm = category.lower()
    if "terceir" in norm or "bpo" in norm:
        return "terceirizacao"
    if "métric" in norm or "metric" in norm or "sdr" in norm or "bdr" in norm:
        return "metricas"
    if "estrat" in norm or "gest" in norm or "playbook" in norm or "revops" in norm:
        return "estrategia"
    return "vendas-b2b"


def build_post_entry(slug, title, category, date_str, read_time_str, summary, content_html, cover_image=COVER_PLACEHOLDER):
    # Escapa caracteres especiais para não quebrar o template literal JS
    content_escaped = (
        content_html
        .replace('\\', '\\\\')
        .replace('`', '\\`')
        .replace('${', '\\${')
    )
    js_str = lambda v: json.dumps(v, ensure_ascii=False)
    return f'''      {{
        "slug": {js_str(slug)},
        "title": {js_str(title)},
        "category": {js_str(category)},
        "date": {js_str(date_str)},
        "readTime": {js_str(read_time_str)},
        "coverImage": {js_str(cover_image)},
        "summary": {js_str(summary)},
        "seoTitle": {js_str(f"{title} | Nexxus")},
        "seoDescription": {js_str(summary)},
        "content": `
{textwrap.indent(content_escaped, "          ")}
        `
      }}'''


def inject_into_artigo_html(artigo_path, post_entry):
    with open(artigo_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Insere como PRIMEIRO item do array BLOG_POSTS_DB
    # Encontra: const BLOG_POSTS_DB = [
    pattern = r'(const BLOG_POSTS_DB\s*=\s*\[)'
    new_content = re.sub(
        pattern,
        lambda m: m.group(1) + '\n' + post_entry + ',',
        content,
        count=1,
    )

    if new_content == content:
        print("  [WARN] Não encontrou BLOG_POSTS_DB no artigo.html — verifique o arquivo.")
        return False

    with open(artigo_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    return True


# ---------------------------------------------------------------------------
# Atualizar blog.html (adiciona card no topo da grade)
# ---------------------------------------------------------------------------

def build_blog_card(slug, title, category, date_str, read_time_str, summary, cover_image=COVER_PLACEHOLDER):
    data_cat = map_data_category(category)
    title_esc = html.escape(title)
    cat_esc = html.escape(category)
    summary_esc = html.escape(summary)
    return f'''            <!-- {title_esc} -->
            <article data-category="{data_cat}" class="article-card spotlight-card bg-slate-50/90 border border-slate-200/90 p-5 rounded-3xl relative shadow-sm hover:shadow-xl transition-all flex flex-col justify-between reveal-scale delay-1 group">
              <div class="space-y-4">
                <a href="artigo.html?slug={slug}" class="block relative rounded-2xl overflow-hidden h-[210px] border border-slate-200">
                  <img src="{cover_image}" alt="{title_esc}" loading="lazy" width="400" height="210" class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700">
                  <div class="absolute top-3 left-3 px-3 py-1 rounded-full bg-slate-950/85 backdrop-blur-md border border-white/10 text-white text-[11px] font-mono font-bold uppercase">
                    {cat_esc}
                  </div>
                </a>

                <div class="text-xs font-mono text-slate-500">{date_str} • {read_time_str}</div>

                <h2 class="text-lg font-bold text-slate-950 uppercase font-heading leading-tight group-hover:text-nexxus-blue-600 transition-colors">
                  <a href="artigo.html?slug={slug}">{title_esc}</a>
                </h2>

                <p class="text-xs text-slate-600 font-light leading-relaxed">
                  {summary_esc}
                </p>
              </div>

              <a href="artigo.html?slug={slug}" class="inline-flex items-center gap-1.5 text-xs font-bold text-nexxus-blue-600 hover:text-nexxus-blue-700 transition-colors pt-4 mt-4 border-t border-slate-200/80">
                <span>LER ARTIGO COMPLETO</span>
                <iconify-icon icon="solar:arrow-right-linear"></iconify-icon>
              </a>
            </article>'''


def inject_into_blog_html(blog_path, card_html):
    with open(blog_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Procura primeiro o grid dentro da seção #artigos-grid
    section_match = re.search(r'id="artigos-grid".*?(<div[^>]*class="[^"]*grid[^"]*grid-cols[^"]*"[^>]*>)', content, flags=re.DOTALL)
    if section_match:
        insert_pos = section_match.end(1)
    else:
        pattern = r'(<!-- Grade de Artigos -->|id="blog-grid"|class="[^"]*grid[^"]*grid-cols[^"]*")'
        match = re.search(pattern, content)
        if not match:
            print("  [WARN] Não encontrou grade de artigos no blog.html — card não adicionado.")
            return False
        insert_pos = content.find('>', match.end()) + 1

    new_content = content[:insert_pos] + '\n\n' + card_html + '\n' + content[insert_pos:]
    with open(blog_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    return True


# ---------------------------------------------------------------------------
# Atualizar index.html (mantém os 3 artigos mais recentes na home)
# ---------------------------------------------------------------------------

def extract_recent_posts(artigo_path: str, limit: int = 3) -> list[dict]:
    with open(artigo_path, 'r', encoding='utf-8') as f:
        content = f.read()

    db_match = re.search(r'const BLOG_POSTS_DB\s*=\s*\[(.*?)\];', content, flags=re.DOTALL)
    if not db_match:
        return []

    db_block = db_match.group(1)
    # Quebra cada post a partir de "slug": até "content":
    post_chunks = re.findall(r'("slug":.*?)"content":', db_block, flags=re.DOTALL)
    fields = ("slug", "title", "category", "date", "readTime", "coverImage", "summary")
    posts = []

    for chunk in post_chunks[:limit]:
        post = {}
        for field in fields:
            m = re.search(rf'"{field}"\s*:\s*("(?:\\.|[^"\\])*")', chunk)
            if m:
                post[field] = json.loads(m.group(1))
        if post.get("slug") and post.get("title"):
            posts.append(post)

    return posts


def resolve_post_href(slug: str) -> str:
    static_file = os.path.join(BASE_DIR, f"{slug}.html")
    if os.path.exists(static_file):
        return f"{slug}.html"
    return f"artigo.html?slug={slug}"


def build_home_blog_card(post: dict, index_num: int) -> str:
    href = resolve_post_href(post["slug"])
    title_esc = html.escape(post["title"])
    cat_esc = html.escape(post.get("category", "Vendas B2B"))
    summary_esc = html.escape(post.get("summary", ""))
    date_esc = html.escape(post.get("date", ""))
    rt_esc = html.escape(post.get("readTime", "5 min de leitura"))
    cover = html.escape(post.get("coverImage", COVER_PLACEHOLDER))

    return f'''            <!-- Card {index_num} -->
            <div class="min-w-[82vw] sm:min-w-[320px] md:min-w-0 snap-start spotlight-card bg-slate-50/90 border border-slate-200/90 p-5 rounded-3xl relative shadow-sm hover:shadow-xl transition-all flex flex-col justify-between reveal-scale delay-{index_num} group">
              <div class="space-y-4">
                <a href="{href}" class="block relative rounded-2xl overflow-hidden h-[200px] border border-slate-200">
                  <img src="{cover}" alt="{title_esc}" loading="lazy" width="400" height="200" class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700">
                  <div class="absolute top-3 left-3 px-3 py-1 rounded-full bg-slate-950/85 backdrop-blur-md border border-white/10 text-white text-[11px] font-mono font-bold uppercase">
                    {cat_esc}
                  </div>
                </a>

                <div class="text-xs font-mono text-slate-500">{date_esc} • {rt_esc}</div>

                <h3 class="text-lg font-bold text-slate-950 uppercase font-heading leading-tight group-hover:text-nexxus-blue-600 transition-colors">
                  <a href="{href}">{title_esc}</a>
                </h3>

                <p class="text-xs text-slate-600 font-light leading-relaxed">
                  {summary_esc}
                </p>
              </div>

              <a href="{href}" class="inline-flex items-center gap-1.5 text-xs font-bold text-nexxus-blue-600 hover:text-nexxus-blue-700 transition-colors pt-4 mt-4 border-t border-slate-200/80">
                <span>LER ARTIGO</span>
                <iconify-icon icon="solar:arrow-right-linear"></iconify-icon>
              </a>
            </div>'''


def sync_home_blog_cards(index_path: str, artigo_path: str, limit: int = 3) -> bool:
    if not os.path.exists(index_path):
        print("  [WARN] index.html não encontrado — destaques da home não atualizados.")
        return False

    posts = extract_recent_posts(artigo_path, limit=limit)
    if not posts:
        print("  [WARN] Nenhum post encontrado em artigo.html para atualizar a home.")
        return False

    with open(index_path, 'r', encoding='utf-8') as f:
        content = f.read()

    start_marker = "<!-- HOME_BLOG_CARDS_START -->"
    end_marker = "<!-- HOME_BLOG_CARDS_END -->"
    pattern = re.compile(re.escape(start_marker) + r'.*?' + re.escape(end_marker), flags=re.DOTALL)

    if not pattern.search(content):
        print("  [WARN] Marcadores HOME_BLOG_CARDS_START/END não encontrados no index.html.")
        return False

    cards_html = "\n\n".join(build_home_blog_card(post, i + 1) for i, post in enumerate(posts))
    replacement = f"{start_marker}\n\n{cards_html}\n\n            {end_marker}"
    new_content = pattern.sub(lambda _: replacement, content, count=1)

    with open(index_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    return True

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Gera artigo automático para o blog Nexxus")
    parser.add_argument('--topic', type=str, default='', help='Tema do artigo (opcional)')
    parser.add_argument('--dry-run', action='store_true', help='Apenas mostra o que seria gerado')
    parser.add_argument('--sync-home', action='store_true', help='Apenas sincroniza os 3 artigos mais recentes na home (index.html)')
    args = parser.parse_args()

    if args.sync_home:
        ok3 = sync_home_blog_cards(INDEX_HTML, ARTIGO_HTML)
        print(f"  index.html:  {'[OK]' if ok3 else '[FALHOU]'}")
        return

    api_key = os.environ.get('GEMINI_API_KEY', '')
    if not api_key:
        print("ERRO: Variável GEMINI_API_KEY não definida.")
        print("  Export: set GEMINI_API_KEY=sua_chave_aqui")
        sys.exit(1)

    # Escolhe o tema
    with open(ARTIGO_HTML, 'r', encoding='utf-8') as f:
        artigo_content = f.read()

    existing_slugs = get_existing_slugs(artigo_content)
    print(f"  Artigos existentes: {len(existing_slugs)}")

    if args.topic:
        topic = args.topic
    else:
        # Filtra temas já usados (aproximação por palavras-chave)
        available = [t for t in TOPIC_POOL if slugify(t.split(":")[0]) not in ' '.join(existing_slugs)]
        topic = random.choice(available if available else TOPIC_POOL)

    print(f"  Tema selecionado: {topic}")

    if args.dry_run:
        print("  [DRY RUN] Nenhum arquivo modificado.")
        return

    # Gera o artigo via Gemini
    data = generate_article(topic, api_key)

    slug         = slugify(data['title'])
    title        = data['title']
    category     = data.get('category', 'Vendas B2B')
    summary      = data.get('summary', '')
    content_html = data.get('content_html', '')
    date_str     = date_pt()
    rt           = read_time(content_html)

    print(f"  Slug: {slug}")
    print(f"  Título: {title}")
    print(f"  Categoria: {category}")
    print(f"  Read time: {rt}")

    cover_image = pick_cover_image(artigo_content)
    print(f"  Capa: {cover_image}")

    # Monta a entrada JS
    post_entry = build_post_entry(slug, title, category, date_str, rt, summary, content_html, cover_image)

    # Injeta no artigo.html
    ok1 = inject_into_artigo_html(ARTIGO_HTML, post_entry)
    print(f"  artigo.html: {'[OK]' if ok1 else '[FALHOU]'}")

    # Adiciona card no blog.html
    card = build_blog_card(slug, title, category, date_str, rt, summary, cover_image)
    ok2 = inject_into_blog_html(BLOG_HTML, card)
    print(f"  blog.html:   {'[OK]' if ok2 else '[FALHOU]'}")

    # Atualiza os 3 destaques da home (index.html)
    ok3 = sync_home_blog_cards(INDEX_HTML, ARTIGO_HTML)
    print(f"  index.html:  {'[OK]' if ok3 else '[FALHOU]'}")

    if ok1:
        print(f"\n  Artigo gerado com sucesso!")
        print(f"  URL: artigo.html?slug={slug}")


if __name__ == '__main__':
    main()

