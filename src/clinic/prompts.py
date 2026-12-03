"""German clinic defaults for the summary and title prompts.

Clinic dictation summaries use the templates by recording type. The generic
prompt resolution still uses the German defaults if no custom prompt wins.
"""

from __future__ import annotations

SUMMARY_AGENT_PROMPT_KEY = 'clinic_summary_agent_prompt'
SUMMARY_AGENT_PROMPT_MAX_CHARS = 8000
CLINIC_DEFAULT_SUMMARY_AGENT_PROMPT = (
    'Du bist der Schreibassistent der Klinik Südhang. Du fasst die Aufnahme sachlich und knapp '
    'auf Deutsch zusammen. Gib nur Markdown aus, ohne Codeblöcke, ohne Einleitung und ohne Kommentar. '
    'Halte dich an die Vorlage der Aufnahmeart.'
)


def summary_agent_prompt() -> str:
    """Return the active global instruction, falling back to the clinic default."""
    from src.models import SystemSetting

    return SystemSetting.get_setting(SUMMARY_AGENT_PROMPT_KEY, CLINIC_DEFAULT_SUMMARY_AGENT_PROMPT)


SUMMARY_RULES = """Regeln:
- Verwende ausschliesslich Inhalte aus dem Transkript. Erfinde nichts.
- Lasse einen Abschnitt vollständig weg, wenn das Diktat dazu nichts sagt.
- Füge keine zusätzlichen Diagnosen, Dosierungen oder Empfehlungen hinzu.
- Übernimm Zahlen, Dosierungen, Daten und Namen exakt wie diktiert.
- Markiere unsichere oder unverständliche Passagen der Spracherkennung mit «[bitte prüfen]», statt zu raten."""

CLINIC_DEFAULT_SUMMARY_PROMPT = f"""Fasse das ärztliche Diktat aus einer Suchtklinik (Entzugs- und Suchtbehandlung) als strukturierte Klinik-Zusammenfassung auf Deutsch zusammen. Schreibe in medizinischem Deutsch, knapp, in Stichpunkten oder kurzen Sätzen.

Gliedere in Markdown mit diesen Überschriften, in dieser Reihenfolge:

### Anlass / Fragestellung

### Suchtanamnese
Substanzen, Konsummuster, letzte Einnahme, frühere Entzüge und Therapien.

### Aktueller Befund / Psychischer Status
Einschliesslich Entzugssymptomen und genannter Scores (z. B. CIWA-Ar, COWS).

### Diagnosen
Wie diktiert; ICD-10-Codes nur, wenn sie genannt werden.

### Medikation / Entzugsbehandlung

### Procedere / Nächste Schritte

### Offene Punkte / Unklarheiten
Unklare oder widersprüchliche Stellen im Diktat.

{SUMMARY_RULES}"""

SUMMARY_TEMPLATES: dict[str, str] = {
    'bericht': CLINIC_DEFAULT_SUMMARY_PROMPT,
    'sitzung': f"""Fasse die Sitzung knapp auf Deutsch zusammen. Verwende diese Markdown-Überschriften:

### Teilnehmende
### Themen
### Besprochenes
### Beschlüsse
### Aufgaben (wer, was, bis wann)
### Offene Punkte
### Nächster Termin

{SUMMARY_RULES}""",
    'patientengespraech': f"""Fasse das Patientengespräch knapp auf Deutsch zusammen. Erwähne Diagnosen nur, wenn sie im Gespräch genannt werden. Verwende diese Markdown-Überschriften:

### Anlass des Gesprächs
### Anliegen der Patientin oder des Patienten
### Wichtigste Inhalte
### Vereinbarungen
### Nächste Schritte
### Offene Punkte

{SUMMARY_RULES}""",
    'notiz': f"""Fasse die persönlichen Notizen auf Deutsch in kurzen Stichpunkten zusammen. Verwende diese Markdown-Überschriften und keine klinischen Überschriften:

### Gedanken
### Ideen
### Zu erledigen

{SUMMARY_RULES}""",
}

CLINIC_DEFAULT_TITLE_PROMPT = """- Titel auf Deutsch
- Höchstens 8 Wörter
- Keine Wendungen wie "Diktat zu" oder "Bericht über"
- Nur das Hauptthema nennen (z. B. Aufnahme, Verlauf, Entzug, Austritt)"""


def shipped_summary_prompt() -> str:
    """The shipped summary default: the German clinic prompt."""
    return CLINIC_DEFAULT_SUMMARY_PROMPT


def shipped_title_prompt() -> str:
    """The shipped title default: the German clinic prompt."""
    return CLINIC_DEFAULT_TITLE_PROMPT


def admin_summary_prompt(value):
    """Admin summary prompt; an unset or upstream-default value becomes the clinic default."""
    from src.config.prompts import DEFAULT_SUMMARY_PROMPT
    if not value or str(value).strip() == DEFAULT_SUMMARY_PROMPT.strip():
        return CLINIC_DEFAULT_SUMMARY_PROMPT
    return value


def admin_title_prompt(value):
    """Admin title prompt; same rule as admin_summary_prompt."""
    from src.config.prompts import DEFAULT_TITLE_PROMPT
    if not value or str(value).strip() == DEFAULT_TITLE_PROMPT.strip():
        return CLINIC_DEFAULT_TITLE_PROMPT
    return value
