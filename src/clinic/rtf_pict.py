"""Embed validated PNG bytes as RTF 1.x ``\\pict\\pngblip`` groups.

Used by the clinic RTF export so supported local graphics round-trip into a
readable RTF file. Import of untrusted RTF still rejects embedded pictures.
"""

from __future__ import annotations

from src.clinic.richtext_graphics import _dimensions

# HIMETRIC: 1 pixel at 96 dpi ≈ 26.4583 himetric units; RTF picw/pich use that scale.
_HIMETRIC_PER_PX = 2540 / 96
# Twips: 1 pixel at 96 dpi = 15 twips (1440/96).
_TWIPS_PER_PX = 15


def png_pict_group(data: bytes, *, alt_text: str = "") -> str:
    """Return one RTF paragraph body with a PNG picture group.

    ``data`` must be a PNG already accepted by ``richtext_graphics`` (signature,
    IHDR, bounded size). Alt text is kept as a trailing plain fallback line so
    readers without picture support still see the label.
    """
    width, height = _dimensions(data)
    picw = max(1, int(round(width * _HIMETRIC_PER_PX)))
    pich = max(1, int(round(height * _HIMETRIC_PER_PX)))
    goal_w = max(1, int(width * _TWIPS_PER_PX))
    goal_h = max(1, int(height * _TWIPS_PER_PX))
    hex_data = data.hex()
    # Wrap long hex lines for readability; Word/LibreOffice accept either form.
    wrapped = "\r\n".join(hex_data[i:i + 128] for i in range(0, len(hex_data), 128))
    return (
        r"{\*\shppict{\pict\pngblip"
        rf"\picw{picw}\pich{pich}\picwgoal{goal_w}\pichgoal{goal_h} "
        + wrapped
        + "}}"
        r"{\nonshppict{\pard\f0\fs20 "
        + _escape_fallback(alt_text)
        + r"\par}}"
    )


def _escape_fallback(text: str) -> str:
    from src.clinic.output_rtf import rtf_escape

    label = text.strip() or "Grafik"
    return rtf_escape(f"[graphic: {label}]")
