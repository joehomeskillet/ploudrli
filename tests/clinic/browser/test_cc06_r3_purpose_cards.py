"""CC-06 round 3 finding 2 (DM-17): the purpose cards keep their content inside at 200 % type."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

import v8_browser_support as support

# Every box and every text line of a card must lie inside the card's border box.
OUTSIDE = """grid => [...grid.querySelectorAll('.recorder-purpose>span')].flatMap(card => {
    const edge = card.getBoundingClientRect(), found = [];
    const inside = (r, what) => {
        if (r.width && (r.left < edge.left - .5 || r.right > edge.right + .5
                || r.top < edge.top - .5 || r.bottom > edge.bottom + .5)) {
            found.push({what, left: r.left, right: r.right, card: [edge.left, edge.right]});
        }
    };
    for (const el of card.querySelectorAll('*')) inside(el.getBoundingClientRect(), el.outerHTML.slice(0, 80));
    const walker = document.createTreeWalker(card, NodeFilter.SHOW_TEXT);
    for (let node; (node = walker.nextNode());) {
        const range = document.createRange(); range.selectNodeContents(node);
        for (const r of range.getClientRects()) inside(r, node.nodeValue.trim());
    }
    return found;
})"""


# WCAG contrast of each dispatch hint against its card; a canvas resolves any CSS colour syntax.
CONTRAST = """grid => [...grid.querySelectorAll('.recorder-routing-text')].map(text => {
    const ctx = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
    const luminance = colour => {
        ctx.fillStyle = colour; ctx.fillRect(0, 0, 1, 1);
        const [r, g, b] = [...ctx.getImageData(0, 0, 1, 1).data].slice(0, 3).map(v => v / 255)
            .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
        return .2126 * r + .7152 * g + .0722 * b;
    };
    const a = luminance(getComputedStyle(text).color);
    const b = luminance(getComputedStyle(text.closest('.recorder-purpose>span')).backgroundColor);
    return (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
})"""


@pytest.fixture(scope="module")
def app_base(tmp_path_factory):
    with support.serve_app(tmp_path_factory.mktemp("cc06-r3-purpose"), support.SERVER) as base:
        yield base


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("size,root_px", [
    ((390, 844), 16), ((390, 844), 32), ((320, 640), 16), ((320, 640), 32), ((1440, 900), 16),
])
def test_purpose_card_content_stays_inside_the_card(browser, app_base, role_states, size, root_px, theme):
    width, height = size
    with browser.new_context(
        storage_state=role_states["author"], viewport={"width": width, "height": height},
        has_touch=width < 768, is_mobile=width < 768, **support.theme_context_options(theme),
    ) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        page.goto(app_base + "/#/neu")
        support._wait_loading_overlay_gone(page)
        page.add_style_tag(content=f"html{{font-size:{root_px}px !important}}")
        grid = page.locator(".recorder-purpose-grid")
        expect(grid).to_be_visible()
        page.evaluate("document.fonts.ready")
        if out := os.environ.get("CC06_SHOTS"):
            grid.scroll_into_view_if_needed()
            page.screenshot(path=Path(out) / f"neu-{width}x{height}-{root_px * 100 // 16}-{theme}.png",
                            animations="disabled")
            tall = {"width": width, "height": 2600 if root_px == 32 else 1300}
            if width < 768:
                page.set_viewport_size(tall)
                grid.screenshot(path=Path(out) / f"karten-{width}-{root_px * 100 // 16}-{theme}.png",
                                animations="disabled")
                page.set_viewport_size({"width": width, "height": height})

        assert grid.evaluate(OUTSIDE) == []
        ratios = grid.evaluate(CONTRAST)
        print(f"contrast {theme} {width}px: " + " ".join(f"{ratio:.2f}" for ratio in ratios))
        assert len(ratios) == 4 and min(ratios) >= 4.5, ratios
        overflow = support.horizontal_overflow(page)
        assert not (overflow["document"] or overflow["body"]), overflow
        columns = grid.evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length")
        assert columns == (4 if width >= 1100 else 1 if root_px == 32 else 2), columns
        for card in grid.locator(".recorder-purpose").all():
            box = card.bounding_box()
            assert box["width"] >= 48 and box["height"] >= 48, box
