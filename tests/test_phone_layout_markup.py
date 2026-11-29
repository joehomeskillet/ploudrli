"""Guard the retained phone stylesheet's inclusion and selector cost."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES = os.path.join(ROOT, 'templates')


def _read(*parts):
    with open(os.path.join(*parts), encoding='utf-8') as f:
        return f.read()

def test_the_stylesheet_is_linked_and_has_no_has_selector():
    index = _read(TEMPLATES, 'index.html')
    assert "filename='css/phone.css', v=app_version" in index
    assert index.index('css/primitives.css') < index.index('css/phone.css') < index.index('css/tailwind.css')
    css = re.sub(r'/\*.*?\*/', '', _read(ROOT, 'static', 'css', 'phone.css'), flags=re.S)
    assert ':has(' not in css
    for name in ('cards', 'classic', 'desk', 'focus', 'workspace'):
        theme = _read(ROOT, 'static', 'css', 'themes', f'{name}.css')
        section = re.sub(r'/\*.*?\*/', '', theme[theme.index('Phone layout (below 768px)'):], flags=re.S)
        assert ':has(' not in section, name
