"""
add_hamburger_menu.py
Adiciona ou atualiza o menu hambúrguer mobile em todos os HTMLs do projeto NEXXUS.

Estratégia:
- Ajusta o espaçamento do <nav> no mobile (evita botão CTA/WhatsApp grudado no hambúrguer)
- Injeta ou atualiza o botão hambúrguer (#mobile-menu-btn) antes de </nav>
- Injeta ou atualiza o drawer mobile (#mobile-menu-drawer) após </header>
- Injeta ou atualiza o script window.toggleMobileMenu antes de </body>
"""
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PAGES = [
    "index.html",
    "sobre.html",
    "servicos.html",
    "contato.html",
    "blog.html",
    "artigo.html",
    "links.html",
    "por-que-terceirizar-operacao-comercial.html",
    "quantas-reunioes-sdr-por-mes.html",
    "quanto-custa-terceirizar-time-de-vendas.html",
    "quem-fecha-a-venda-prospeccao-terceirizada.html",
    "tendencias-mercado-comercial-b2b.html",
    "terceirizar-ou-estruturar-comercial-interno.html",
]

# ------------------------------------------------------------------
# Botão hambúrguer — inserido DENTRO do <nav>, antes do </nav>
# Visível apenas em < lg (mobile/tablet)
# ------------------------------------------------------------------
HAMBURGER_BTN = """        <!-- Botão Hambúrguer (Mobile) -->
        <button
          id="mobile-menu-btn"
          type="button"
          class="lg:hidden flex items-center justify-center w-10 h-10 rounded-full bg-slate-900 border border-slate-700 hover:border-nexxus-blue-500 text-white transition-all ml-3 shrink-0"
          aria-label="Abrir menu"
          aria-expanded="false"
          aria-controls="mobile-menu-drawer"
          onclick="toggleMobileMenu()"
        >
          <span id="hamburger-icon">
            <svg xmlns="http://www.w3.org/2000/svg" class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M4 6h16M4 12h16M4 18h16"/>
            </svg>
          </span>
          <span id="close-icon" class="hidden">
            <svg xmlns="http://www.w3.org/2000/svg" class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12"/>
            </svg>
          </span>
        </button>"""

# ------------------------------------------------------------------
# Drawer mobile — inserido APÓS </header>
# ------------------------------------------------------------------
MOBILE_DRAWER = """    <!-- ============================================================
         MENU MOBILE DRAWER (hambúrguer)
         ============================================================ -->
    <div
      id="mobile-menu-drawer"
      class="fixed inset-0 z-40 lg:hidden pointer-events-none"
      aria-hidden="true"
    >
      <!-- Overlay backdrop -->
      <div
        id="mobile-menu-backdrop"
        class="absolute inset-0 bg-slate-950/80 backdrop-blur-sm opacity-0 transition-opacity duration-300"
        onclick="toggleMobileMenu()"
      ></div>

      <!-- Painel do menu -->
      <div
        id="mobile-menu-panel"
        class="relative z-10 bg-slate-950/95 backdrop-blur-xl border-b border-slate-800/80 shadow-2xl px-5 pt-24 pb-8 flex flex-col gap-2 -translate-y-full transition-transform duration-300 ease-out max-h-[100dvh] overflow-y-auto"
      >

        <!-- Links de Navegação -->
        <nav class="flex flex-col gap-1">
          <a href="index.html"   class="mobile-nav-link flex items-center gap-3 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/60 font-medium text-sm transition-all">
            <iconify-icon icon="solar:home-2-bold" class="text-nexxus-blue-400 text-lg shrink-0"></iconify-icon> Início
          </a>
          <a href="sobre.html"   class="mobile-nav-link flex items-center gap-3 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/60 font-medium text-sm transition-all">
            <iconify-icon icon="solar:users-group-rounded-bold" class="text-nexxus-blue-400 text-lg shrink-0"></iconify-icon> Sobre a Nexxus
          </a>
          <a href="servicos.html" class="mobile-nav-link flex items-center gap-3 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/60 font-medium text-sm transition-all">
            <iconify-icon icon="solar:chart-bold" class="text-nexxus-blue-400 text-lg shrink-0"></iconify-icon> Serviços
          </a>
          <a href="blog.html"    class="mobile-nav-link flex items-center gap-3 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/60 font-medium text-sm transition-all">
            <iconify-icon icon="solar:document-text-bold" class="text-nexxus-blue-400 text-lg shrink-0"></iconify-icon> Blog & Artigos
          </a>
          <a href="links.html"   class="mobile-nav-link flex items-center gap-3 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/60 font-medium text-sm transition-all">
            <iconify-icon icon="solar:link-circle-bold" class="text-nexxus-blue-400 text-lg shrink-0"></iconify-icon> Central de Links
          </a>
          <a href="contato.html" class="mobile-nav-link flex items-center gap-3 px-4 py-3 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800/60 font-medium text-sm transition-all">
            <iconify-icon icon="solar:chat-round-dots-bold" class="text-nexxus-blue-400 text-lg shrink-0"></iconify-icon> Contato
          </a>
        </nav>

        <!-- Divisor -->
        <div class="border-t border-slate-800 my-2"></div>

        <!-- CTA WhatsApp -->
        <a
          href="https://wa.me/5511999999999?text=Ol%C3%A1%2C+gostaria+de+um+diagn%C3%B3stico+comercial"
          target="_blank" rel="noopener noreferrer"
          class="flex items-center justify-center gap-2 px-5 py-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20 font-bold text-sm transition-all"
        >
          <iconify-icon icon="mdi:whatsapp" class="text-xl"></iconify-icon>
          Falar no WhatsApp
        </a>

        <a
          href="contato.html"
          class="flex items-center justify-center gap-2 px-5 py-3.5 rounded-xl bg-nexxus-blue-500/10 border border-nexxus-blue-500/30 text-nexxus-blue-400 hover:bg-nexxus-blue-500/20 font-bold text-sm transition-all"
        >
          <iconify-icon icon="solar:target-bold"></iconify-icon>
          Solicitar Diagnóstico Comercial
        </a>

        <!-- Status operacional -->
        <div class="flex items-center justify-center gap-2 pt-2 text-[11px] font-mono text-slate-500">
          <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          Operação Comercial B2B Ativa • São Paulo
        </div>
      </div>
    </div>"""

# ------------------------------------------------------------------
# Script de toggle — injetado antes de </body>
# ------------------------------------------------------------------
TOGGLE_SCRIPT = """    <script id="mobile-menu-script">
      /* ---- Mobile Menu Toggle (Hambúrguer) ---- */
      window.toggleMobileMenu = function(forceClose) {
        var drawer    = document.getElementById('mobile-menu-drawer');
        var panel     = document.getElementById('mobile-menu-panel');
        var backdrop  = document.getElementById('mobile-menu-backdrop');
        var btn       = document.getElementById('mobile-menu-btn');
        var hamIcon   = document.getElementById('hamburger-icon');
        var closeIcon = document.getElementById('close-icon');
        if (!drawer || !panel || !btn) return;

        var isOpen = drawer.getAttribute('aria-hidden') === 'false';
        var shouldClose = forceClose === true || isOpen;

        if (shouldClose) {
          drawer.classList.add('pointer-events-none');
          drawer.classList.remove('pointer-events-auto');
          panel.classList.add('-translate-y-full');
          panel.classList.remove('translate-y-0');
          if (backdrop) {
            backdrop.classList.remove('opacity-100');
            backdrop.classList.add('opacity-0');
          }
          drawer.setAttribute('aria-hidden', 'true');
          btn.setAttribute('aria-expanded', 'false');
          btn.setAttribute('aria-label', 'Abrir menu');
          if (hamIcon) hamIcon.classList.remove('hidden');
          if (closeIcon) closeIcon.classList.add('hidden');
          document.body.style.overflow = '';
        } else {
          drawer.classList.remove('pointer-events-none');
          drawer.classList.add('pointer-events-auto');
          panel.classList.remove('-translate-y-full');
          panel.classList.add('translate-y-0');
          if (backdrop) {
            backdrop.classList.remove('opacity-0');
            backdrop.classList.add('opacity-100');
          }
          drawer.setAttribute('aria-hidden', 'false');
          btn.setAttribute('aria-expanded', 'true');
          btn.setAttribute('aria-label', 'Fechar menu');
          if (hamIcon) hamIcon.classList.add('hidden');
          if (closeIcon) closeIcon.classList.remove('hidden');
          document.body.style.overflow = 'hidden';
        }
      };

      document.addEventListener('DOMContentLoaded', function() {
        document.querySelectorAll('#mobile-menu-drawer a').forEach(function(link) {
          link.addEventListener('click', function() {
            window.toggleMobileMenu(true);
          });
        });
      });

      document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
          var drawer = document.getElementById('mobile-menu-drawer');
          if (drawer && drawer.getAttribute('aria-hidden') === 'false') {
            window.toggleMobileMenu(true);
          }
        }
      });

      window.addEventListener('resize', function() {
        if (window.innerWidth >= 1024) {
          var drawer = document.getElementById('mobile-menu-drawer');
          if (drawer && drawer.getAttribute('aria-hidden') === 'false') {
            window.toggleMobileMenu(true);
          }
        }
      });
    </script>"""


def fix_header_spacing(header_html: str) -> str:
    """Ajusta paddings e margens no <header> para dar respiro no mobile."""
    # Reduz padding lateral/vertical da pill apenas no mobile
    header_html = header_html.replace(
        'glass-card rounded-full px-4 md:px-6 py-3.5 flex items-center justify-between',
        'glass-card rounded-full px-3.5 sm:px-4 md:px-6 py-2.5 sm:py-3.5 flex items-center justify-between',
    )
    # Logo: menos margem direita no mobile e altura levemente mais compacta em telas pequenas
    header_html = header_html.replace(
        'class="flex items-center gap-3 shrink-0 mr-4 xl:mr-8"',
        'class="flex items-center gap-2 sm:gap-3 shrink-0 mr-2 lg:mr-4 xl:mr-8"',
    )
    header_html = header_html.replace(
        'class="h-7 sm:h-8 w-auto select-none"',
        'class="h-6 sm:h-8 w-auto select-none"',
    )
    # Index CTA WhatsApp: remove pl-6 no mobile (mantém só em lg+) e deixa padding mais limpo
    header_html = header_html.replace(
        'class="flex items-center gap-3 shrink-0 ml-auto pl-6"',
        'class="flex items-center gap-2 sm:gap-3 shrink-0 ml-auto lg:pl-6"',
    )
    header_html = header_html.replace(
        'inline-flex items-center gap-2 px-4 py-2 rounded-full bg-slate-900 border border-slate-700',
        'inline-flex items-center gap-1.5 sm:gap-2 px-3 sm:px-4 py-2 rounded-full bg-slate-900 border border-slate-700',
    )
    # Outras páginas CTA wrapper: garante ml-auto para alinhar à direita junto ao hambúrguer (com gap ml-3 no botão)
    header_html = header_html.replace(
        'class="flex items-center gap-2 sm:gap-3 shrink-0"',
        'class="flex items-center gap-2 sm:gap-3 shrink-0 ml-auto"',
    )
    # CTA conic-spin nas páginas internas: mais compacto em < sm para não colidir no mobile
    header_html = header_html.replace(
        'class="btn-conic-spin text-xs uppercase tracking-wider px-5 py-2.5"',
        'class="btn-conic-spin text-[11px] sm:text-xs uppercase tracking-wider px-3.5 sm:px-5 py-2 sm:py-2.5"',
    )
    return header_html


def inject_or_update_hamburger(content: str, filename: str) -> str:
    """Injeta ou atualiza botão hambúrguer, espaçamento do header, drawer e script."""
    # Só processa páginas com <header ...><nav class="glass-card ...">
    header_match = re.search(r'<header[\s\S]*?</header>', content)
    if not header_match or 'glass-card' not in header_match.group(0):
        print(f"  [SKIP] Sem header padrão glass-card: {filename}")
        return content

    # 1. Ajusta espaçamento do header
    fixed_header = fix_header_spacing(header_match.group(0))

    # 2. Atualiza ou injeta botão hambúrguer dentro do header
    btn_pattern = re.compile(
        r'[ \t]*<!-- Botão Hambúrguer \(Mobile\) -->[\s\S]*?<button[\s\S]*?id="mobile-menu-btn"[\s\S]*?</button>',
        re.DOTALL,
    )
    if btn_pattern.search(fixed_header):
        fixed_header = btn_pattern.sub(lambda _: HAMBURGER_BTN, fixed_header, count=1)
    else:
        fixed_header = re.sub(
            r'(</nav>\s*</header>)',
            lambda m: HAMBURGER_BTN + '\n      ' + m.group(1),
            fixed_header,
            count=1,
        )

    content = content[:header_match.start()] + fixed_header + content[header_match.end():]

    # 3. Atualiza ou injeta drawer mobile após </header>
    drawer_pattern = re.compile(
        r'[ \t]*<!-- =+\s*MENU MOBILE DRAWER \(hambúrguer\)\s*=+ -->[\s\S]*?Operação Comercial B2B Ativa • São Paulo\s*</div>\s*</div>\s*</div>',
        re.DOTALL,
    )
    if drawer_pattern.search(content):
        content = drawer_pattern.sub(lambda _: MOBILE_DRAWER, content, count=1)
    else:
        content = re.sub(
            r'(</header>)',
            lambda m: m.group(1) + '\n' + MOBILE_DRAWER,
            content,
            count=1,
        )

    # 4. Atualiza ou injeta script antes de </body>
    script_pattern = re.compile(
        r'[ \t]*<script[^>]*id="mobile-menu-script"[^>]*>[\s\S]*?</script>',
        re.DOTALL,
    )
    if script_pattern.search(content):
        content = script_pattern.sub(lambda _: TOGGLE_SCRIPT, content, count=1)
    elif 'window.toggleMobileMenu =' not in content and 'function toggleMobileMenu' not in content:
        content = content.replace('</body>', TOGGLE_SCRIPT + '\n</body>', 1)

    print(f"  [OK] Menu mobile atualizado: {filename}")
    return content


def main():
    print("=== Atualizando Menu Hambúrguer Mobile ===\n")
    for fname in PAGES:
        fpath = os.path.join(BASE_DIR, fname)
        if not os.path.exists(fpath):
            print(f"  [X] Não encontrado: {fname}")
            continue
        with open(fpath, 'r', encoding='utf-8') as f:
            content = f.read()
        updated = inject_or_update_hamburger(content, fname)
        if updated != content:
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(updated)

    print("\n[DONE] Menu hambúrguer atualizado em todas as páginas!")


if __name__ == '__main__':
    main()
