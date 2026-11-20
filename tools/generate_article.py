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
import json
import random
import argparse
import textwrap
from datetime import datetime

# ---------------------------------------------------------------------------
# Dependência: google-genai (SDK atual)
# ---------------------------------------------------------------------------
try:
    from google import genai
    from google.genai import types as genai_types
except ImportError:
    print("Instalando google-genai...")
    os.system(f"{sys.executable} -m pip install google-genai --quiet")
    from google import genai
    from google.genai import types as genai_types

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTIGO_HTML = os.path.join(BASE_DIR, "artigo.html")
BLOG_HTML   = os.path.join(BASE_DIR, "blog.html")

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
- Categoria (ex: "Prospecção B2B", "Gestão de Vendas", "Estratégia", "SDR & BDR", "CRM & Tecnologia")
- Resumo de 1 frase (máximo 180 chars) — usado como meta description
- Conteúdo HTML completo do artigo com:
  * Lead (parágrafo de abertura forte em <p class="lead ...">)
  * 3 a 4 seções com <h2> e parágrafos <p>
  * 1 lista <ul> com insights práticos
  * 1 caixa de conclusão/recomendação no final
  * Tom: especialista, direto, sem floreios, com dados e exemplos reais do mercado BR
  * Use as classes CSS exatamente como no exemplo abaixo

CLASSES CSS A USAR (não mude):
  Lead:       class="lead text-lg text-slate-700 font-light leading-relaxed mb-8"
  H2:         class="text-2xl md:text-3xl font-bold text-slate-950 uppercase font-heading mt-12 mb-6 border-b border-slate-200 pb-3"
  Parágrafo:  class="text-slate-700 font-light leading-relaxed mb-6"
  Lista:      class="space-y-3 text-slate-700 font-light mb-8 list-disc list-inside bg-slate-50 p-6 rounded-2xl border border-slate-200"
  Conclusão:  class="glass-card p-6 rounded-2xl border border-nexxus-mint-500/30 my-8" (com h3 class="text-xl font-bold text-nexxus-mint-400 uppercase font-heading mb-3")

RETORNE APENAS um JSON válido (sem markdown, sem ```):
{{
  "title": "...",
  "category": "...",
  "summary": "...",
  "readTime": "X min de leitura",
  "content_html": "<p class=\\"lead ...\\">...</p>\\n<h2 ...>...</h2>..."
}}
"""


def generate_article(topic: str, api_key: str) -> dict:
    client = genai.Client(api_key=api_key)

    prompt = ARTICLE_PROMPT.format(topic=topic, year=datetime.now().year)
    print(f"  Gerando artigo: '{topic}'...")

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=genai_types.GenerateContentConfig(
            temperature=0.7,
            max_output_tokens=4096,
        )
    )

    raw = response.text.strip()
    # Remove markdown code fences se vier
    raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
    raw = re.sub(r'\s*```$', '', raw, flags=re.MULTILINE)

    data = json.loads(raw)
    return data

# ---------------------------------------------------------------------------
# Injeção no artigo.html
# ---------------------------------------------------------------------------

COVER_PLACEHOLDER = "nexxusagencia.com.br/assets/article-checklist-terceirizacao-b2b.jpg"

def build_post_entry(slug, title, category, date_str, read_time_str, summary, content_html):
    # Escapa backticks no content_html para não quebrar o template literal JS
    content_escaped = content_html.replace('`', "'").replace('${', '$_{')
    return f'''    {{
      "slug": "{slug}",
      "title": "{title}",
      "category": "{category}",
      "date": "{date_str}",
      "readTime": "{read_time_str}",
      "coverImage": "{COVER_PLACEHOLDER}",
      "summary": "{summary}",
      "seoTitle": "{title} | Nexxus",
      "seoDescription": "{summary}",
      "content": `
{textwrap.indent(content_escaped, "        ")}
      `
    }}'''


def inject_into_artigo_html(artigo_path, post_entry):
    with open(artigo_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Insere como PRIMEIRO item do array BLOG_POSTS_DB
    # Encontra: const BLOG_POSTS_DB = [
    pattern = r'(const BLOG_POSTS_DB\s*=\s*\[)'
    replacement = r'\1\n' + post_entry + ',\n'
    new_content = re.sub(pattern, replacement, content, count=1)

    if new_content == content:
        print("  [WARN] Não encontrou BLOG_POSTS_DB no artigo.html — verifique o arquivo.")
        return False

    with open(artigo_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    return True


# ---------------------------------------------------------------------------
# Atualizar blog.html (adiciona card no topo da grade)
# ---------------------------------------------------------------------------

def build_blog_card(slug, title, category, date_str, read_time_str, summary):
    return f'''              <!-- {title} -->
              <article class="glass-card rounded-2xl overflow-hidden border border-white/10 hover:border-nexxus-blue-500/40 transition-all group flex flex-col">
                <div class="relative overflow-hidden aspect-video bg-slate-900">
                  <img src="{COVER_PLACEHOLDER}" alt="{title}" class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 opacity-80">
                  <div class="absolute top-3 left-3">
                    <span class="px-3 py-1 rounded-full bg-nexxus-blue-500/80 text-white text-xs font-semibold backdrop-blur-sm">{category}</span>
                  </div>
                </div>
                <div class="p-6 flex flex-col flex-1 gap-3">
                  <div class="flex items-center gap-3 text-xs text-slate-500 font-mono">
                    <span>{date_str}</span>
                    <span>·</span>
                    <span>{read_time_str}</span>
                  </div>
                  <h3 class="text-white font-bold text-lg font-heading leading-snug group-hover:text-nexxus-blue-400 transition-colors">{title}</h3>
                  <p class="text-slate-400 text-sm font-light leading-relaxed flex-1">{summary}</p>
                  <a href="artigo.html?slug={slug}" class="inline-flex items-center gap-2 text-nexxus-blue-400 hover:text-white text-sm font-semibold transition-colors mt-auto pt-2 border-t border-white/10">
                    Ler artigo completo
                    <iconify-icon icon="solar:arrow-right-bold"></iconify-icon>
                  </a>
                </div>
              </article>'''


def inject_into_blog_html(blog_path, card_html):
    with open(blog_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Encontra o início da grade de artigos (primeira div com grid)
    pattern = r'(<!-- Grade de Artigos -->|id="blog-grid"|class="[^"]*grid[^"]*grid-cols[^"]*")'
    match = re.search(pattern, content)
    if not match:
        print("  [WARN] Não encontrou grade de artigos no blog.html — card não adicionado.")
        return False

    # Insere o card logo após o container da grade
    insert_pos = content.find('>', match.end()) + 1
    new_content = content[:insert_pos] + '\n' + card_html + '\n' + content[insert_pos:]
    with open(blog_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    return True

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Gera artigo automático para o blog Nexxus")
    parser.add_argument('--topic', type=str, default='', help='Tema do artigo (opcional)')
    parser.add_argument('--dry-run', action='store_true', help='Apenas mostra o que seria gerado')
    args = parser.parse_args()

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

    # Monta a entrada JS
    post_entry = build_post_entry(slug, title, category, date_str, rt, summary, content_html)

    # Injeta no artigo.html
    ok1 = inject_into_artigo_html(ARTIGO_HTML, post_entry)
    print(f"  artigo.html: {'[OK]' if ok1 else '[FALHOU]'}")

    # Adiciona card no blog.html
    card = build_blog_card(slug, title, category, date_str, rt, summary)
    ok2 = inject_into_blog_html(BLOG_HTML, card)
    print(f"  blog.html:   {'[OK]' if ok2 else '[FALHOU]'}")

    if ok1:
        print(f"\n  Artigo gerado com sucesso!")
        print(f"  URL: artigo.html?slug={slug}")


if __name__ == '__main__':
    main()

