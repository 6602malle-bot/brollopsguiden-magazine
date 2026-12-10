"""Bygger webbplatsens index.html ur src/index.html (artefaktens version).
Git-versionen körs alltid i publikt läge: admin, statistik och databas används inte."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = open(os.path.join(ROOT, 'src', 'index.html')).read()
html = html.replace('<head>', '<head>\n<script>window.DT_STATIC = true;</script>', 1)
html = html.replace('    <a class="nl" href="#admin" data-nav="admin" id="nav-admin" hidden>Admin</a>\n', '', 1)
html = html.replace('<title>Digital tidning</title>', '<title>Bröllopsguiden – Digital Magazine</title>', 1)
open(os.path.join(ROOT, 'index.html'), 'w').write(html)
open(os.path.join(ROOT, '.nojekyll'), 'a').close()
print('index.html byggd')
