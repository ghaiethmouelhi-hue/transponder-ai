# -*- coding: utf-8 -*-
"""Génère presentation.pptx — Transponder AI (12 slides, FR, thème bleu foncé/blanc)."""

import os

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_AUTO_SIZE
from PIL import Image

SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots")

# ---------------------------------------------------------------- palette
NAVY = RGBColor(0x0A, 0x1F, 0x35)      # fond principal
NAVY_CARD = RGBColor(0x10, 0x2A, 0x43)  # cartes
NAVY_LINE = RGBColor(0x1E, 0x3A, 0x5F)  # bordures / séparateurs
ACCENT = RGBColor(0x38, 0xB6, 0xF3)     # cyan accent
ACCENT_DK = RGBColor(0x1B, 0x6C, 0xA8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0x9F, 0xB3, 0xC8)
GREEN = RGBColor(0x2E, 0xCC, 0x71)
AMBER = RGBColor(0xF3, 0x9C, 0x12)
RED = RGBColor(0xE7, 0x4C, 0x3C)

FONT = "Segoe UI"
SW, SH = Inches(13.333), Inches(7.5)

prs = Presentation()
prs.slide_width = SW
prs.slide_height = SH
BLANK = prs.slide_layouts[6]


# ---------------------------------------------------------------- helpers
def add_slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = NAVY
    return s


def rect(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
         line_w=1.0, adj=None):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(line_w)
    sp.shadow.inherit = False
    if adj is not None and sp.adjustments:
        try:
            sp.adjustments[0] = adj
        except (IndexError, ValueError):
            pass
    sp.text_frame.word_wrap = True
    return sp


def txbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return tf


def para(tf, text, size=14, color=WHITE, bold=False, align=PP_ALIGN.LEFT,
         space_after=6, space_before=0, first=False, italic=False, line_spacing=1.1):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_after = Pt(space_after)
    p.space_before = Pt(space_before)
    p.line_spacing = line_spacing
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.name = FONT
    r.font.color.rgb = color
    return p


def shape_text(sp, text, size=13, color=WHITE, bold=False, align=PP_ALIGN.CENTER,
               anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.0):
    tf = sp.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = FONT
    r.font.color.rgb = color
    return tf


def header(slide, num, title, subtitle=None):
    """Bandeau supérieur : barre accent + titre + sous-titre."""
    rect(slide, 0, 0, 13.333, 0.14, fill=ACCENT, shape=MSO_SHAPE.RECTANGLE)
    tf = txbox(slide, 0.7, 0.42, 11.0, 1.0)
    para(tf, title, size=30, bold=True, first=True, space_after=2)
    if subtitle:
        para(tf, subtitle, size=13.5, color=MUTED, space_after=0)
    # pied de page
    rect(slide, 0.7, 7.06, 11.93, 0.015, fill=NAVY_LINE, shape=MSO_SHAPE.RECTANGLE)
    ftf = txbox(slide, 0.7, 7.13, 6.0, 0.3)
    para(ftf, "Transponder AI · Maintenance prédictive", size=9.5, color=MUTED, first=True)
    ntf = txbox(slide, 11.6, 7.13, 1.03, 0.3)
    para(ntf, f"{num:02d} / 12", size=9.5, color=MUTED, align=PP_ALIGN.RIGHT, first=True)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def bullet(tf, text, size=14, color=WHITE, bold_prefix=None, first=False,
           space_after=8, indent=0):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.space_after = Pt(space_after)
    p.line_spacing = 1.12
    p.level = indent
    r0 = p.add_run()
    r0.text = "▸ "
    r0.font.size = Pt(size)
    r0.font.name = FONT
    r0.font.color.rgb = ACCENT
    r0.font.bold = True
    if bold_prefix:
        rb = p.add_run()
        rb.text = bold_prefix
        rb.font.size = Pt(size)
        rb.font.name = FONT
        rb.font.bold = True
        rb.font.color.rgb = WHITE
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.name = FONT
    r.font.color.rgb = color
    return p


def card(slide, x, y, w, h, title, body, tsize=14, bsize=12, accent=ACCENT,
         num=None):
    c = rect(slide, x, y, w, h, fill=NAVY_CARD, line=NAVY_LINE)
    # liseré accent
    rect(slide, x, y, 0.07, h, fill=accent, shape=MSO_SHAPE.RECTANGLE)
    tf = txbox(slide, x + 0.28, y + 0.18, w - 0.5, h - 0.3)
    head = f"{num}  {title}" if num else title
    para(tf, head, size=tsize, bold=True, color=WHITE, first=True, space_after=5)
    if isinstance(body, str):
        body = [body]
    for i, b in enumerate(body):
        para(tf, b, size=bsize, color=MUTED, space_after=3, line_spacing=1.08)
    return c


def down_arrow(slide, cx, y, h=0.32, w=0.34):
    a = rect(slide, cx - w / 2, y, w, h, fill=ACCENT, shape=MSO_SHAPE.DOWN_ARROW)
    return a


def add_shot(slide, name, x, y, w):
    """Insère une capture d'écran avec cadre + retourne sa hauteur (in)."""
    path = os.path.join(SHOTS, name)
    iw, ih = Image.open(path).size
    h = w * ih / iw
    rect(slide, x - 0.035, y - 0.035, w + 0.07, h + 0.07,
         fill=None, line=ACCENT_DK, shape=MSO_SHAPE.RECTANGLE, line_w=1.5)
    slide.shapes.add_picture(path, Inches(x), Inches(y), width=Inches(w))
    return h


def caption(slide, text, x, y, w):
    tf = txbox(slide, x, y, w, 0.3)
    para(tf, text, size=10.5, color=MUTED, align=PP_ALIGN.CENTER, first=True,
         space_after=0)


# ================================================================ SLIDE 1
s = add_slide()
# décor : grille de points / lignes techniques
for i in range(7):
    rect(s, 9.4 + i * 0.55, 0.0, 0.012, 7.5, fill=NAVY_LINE, shape=MSO_SHAPE.RECTANGLE)
for i in range(8):
    rect(s, 9.4, 0.7 + i * 0.85, 3.6, 0.012, fill=NAVY_LINE, shape=MSO_SHAPE.RECTANGLE)
rect(s, 9.62, 1.05, 1.1, 1.1, fill=None, line=ACCENT, shape=MSO_SHAPE.OVAL, line_w=2.0)
rect(s, 11.0, 2.6, 0.7, 0.7, fill=ACCENT_DK, shape=MSO_SHAPE.OVAL)
rect(s, 10.1, 3.9, 1.5, 1.5, fill=None, line=ACCENT_DK, shape=MSO_SHAPE.HEXAGON, line_w=1.5)
rect(s, 11.3, 5.4, 0.9, 0.9, fill=None, line=ACCENT, shape=MSO_SHAPE.DIAMOND, line_w=1.5)
rect(s, 9.7, 6.0, 0.4, 0.4, fill=ACCENT, shape=MSO_SHAPE.OVAL)

rect(s, 0.85, 1.35, 1.6, 0.09, fill=ACCENT, shape=MSO_SHAPE.RECTANGLE)
tf = txbox(s, 0.85, 1.7, 8.1, 3.0)
para(tf, "Transponder AI", size=48, bold=True, first=True, space_after=6)
para(tf, "Plateforme de Maintenance Prédictive\n& Détection d'Anomalies",
     size=24, color=ACCENT, space_after=14, line_spacing=1.15)
para(tf, "De la donnée Excel brute à la décision de maintenance",
     size=16, color=MUTED, italic=True, space_after=0)

# bandeau stack
b = rect(s, 0.85, 5.15, 7.6, 0.62, fill=NAVY_CARD, line=NAVY_LINE)
shape_text(b, "React 18 + TypeScript   ·   FastAPI   ·   scikit-learn (Isolation Forest)",
           size=13, color=WHITE, bold=True)

tf = txbox(s, 0.85, 6.15, 8.0, 0.8)
para(tf, "Projet d'ingénierie logicielle  ·  Présentation technique  ·  12 slides",
     size=12, color=MUTED, first=True)

notes(s, "Bonjour. Aujourd'hui je vous présente Transponder AI, une plateforme web qui "
         "transforme des fichiers Excel bruts de transpondeurs en recommandations de "
         "maintenance priorisées. Le tout full-stack : React côté client, FastAPI côté "
         "serveur, scikit-learn pour le machine learning. La présentation couvre le "
         "problème, les objectifs, la méthodologie, l'architecture, les résultats, "
         "la conclusion et les perspectives.")

# ================================================================ SLIDE 2
s = add_slide()
header(s, 2, "Sommaire", "Plan de la présentation")

items = [
    ("01", "Introduction", "Contexte et vision du projet"),
    ("02", "Problématique", "Données éparpillées, maintenance réactive"),
    ("03", "Objectifs", "4 objectifs d'ingénierie mesurables"),
    ("04", "Méthodologie", "Pipeline de traitement & détection"),
    ("05", "Architecture technique", "Frontend · API · ML · Rapports"),
    ("06", "Composants", "Stack logicielle et API REST"),
    ("07", "Résultats", "Stabilité du modèle & KPI parc"),
    ("08", "Validation & démonstration", "Tests, pages, qualité de livraison"),
    ("09", "Conclusion", "Bilan du système livré"),
    ("10", "Perspectives", "Évolution vers la vraie prédiction"),
]
for i, (n, t, d) in enumerate(items):
    col, row = i // 5, i % 5
    x = 0.7 + col * 6.2
    y = 1.75 + row * 1.03
    c = rect(s, x, y, 5.8, 0.88, fill=NAVY_CARD, line=NAVY_LINE)
    nb = rect(s, x + 0.16, y + 0.17, 0.55, 0.55, fill=ACCENT_DK, shape=MSO_SHAPE.OVAL)
    shape_text(nb, n, size=13, bold=True, color=WHITE)
    tf = txbox(s, x + 0.9, y + 0.13, 4.7, 0.65)
    para(tf, t, size=14.5, bold=True, first=True, space_after=1)
    para(tf, d, size=11, color=MUTED, space_after=0)

notes(s, "Plan en dix parties : je commence par le contexte et la problématique "
         "industrielle, puis les objectifs et la méthodologie. La moitié de la "
         "présentation est consacrée à l'architecture technique, aux composants "
         "logiciels et aux résultats obtenus. Je terminerai par la validation, "
         "la conclusion et les perspectives d'évolution.")

# ================================================================ SLIDE 3
s = add_slide()
header(s, 3, "Introduction", "Contexte & vision du projet")

tf = txbox(s, 0.7, 1.7, 6.9, 3.6)
bullet(tf, "Parc industriel de ", first=True, size=14.5)
tf.paragraphs[-1].runs[-1].text = ("Parc industriel de transpondeurs : batterie, "
                                    "communication, resets, événements techniques.")
bullet(tf, "Données réelles stockées dans des fichiers Excel multi-feuilles, "
           "sans consolidation ni historique exploitable.", size=14.5)
bullet(tf, "Plateforme web full-stack qui transforme ces données brutes en "
           "diagnostics et priorités de maintenance.", size=14.5)
bullet(tf, "Interface professionnelle bilingue FR/EN, seuils configurables, "
           "exports Excel/CSV et rapports PDF.", size=14.5)
bullet(tf, "Approche ", size=14.5)
tf.paragraphs[-1].runs[-1].text = ("Approche transparente : formules affichées, "
                                   "limites méthodologiques assumées dans l'application.")

# capture d'écran du dashboard
h1 = add_shot(s, "dashboard.png", 7.95, 1.7, 4.65)
caption(s, "Figure 1 — Tableau de bord : KPI, score de santé, distributions",
        7.95, 1.7 + h1 + 0.1, 4.65)

# KPI cards (2x2)
kpis = [("4 745", "lignes brutes"), ("18", "feuilles Excel"),
        ("8", "pages applicatives"), ("14", "endpoints API")]
for i, (v, l) in enumerate(kpis):
    x = 7.95 + (i % 2) * 2.42
    y = 4.75 + (i // 2) * 1.02
    c = rect(s, x, y, 2.23, 0.9, fill=NAVY_CARD, line=NAVY_LINE)
    tf2 = txbox(s, x + 0.18, y + 0.13, 1.9, 0.65)
    para(tf2, v, size=18, bold=True, color=ACCENT, first=True, space_after=0)
    para(tf2, l, size=10, color=MUTED, space_after=0)

b = rect(s, 0.7, 5.5, 6.9, 1.3, fill=NAVY_CARD, line=ACCENT_DK)
tf = txbox(s, 1.0, 5.68, 6.4, 1.0)
para(tf, "« De la donnée Excel brute à la décision de maintenance »",
     size=15, bold=True, color=ACCENT, first=True, space_after=4)
para(tf, "Une chaîne complète : ingestion → nettoyage → détection d'anomalies → "
         "diagnostic → rapport de maintenance priorisé.",
     size=12, color=MUTED, space_after=0)

notes(s, "Le point de départ est un parc industriel de transpondeurs dont les données "
         "existent mais sont dispersées. Transponder AI est une plateforme web full-stack "
         "qui prend ces fichiers Excel bruts et produit des diagnostics et des priorités "
         "de maintenance. Quatre chiffres résument le périmètre : 4 745 lignes brutes "
         "réparties sur 18 feuilles, 8 pages applicatives et 14 endpoints API. Notre "
         "ligne directrice est la transparence : les formules sont affichées et les "
         "limites méthodologiques sont assumées jusque dans l'interface.")

# ================================================================ SLIDE 4
s = add_slide()
header(s, 4, "Problématique", "Le constat de départ")

# flux du problème
steps = [
    ("18 feuilles Excel", "Données éparpillées,\ncolonnes incohérentes"),
    ("Aucune vue consolidée", "Doublons, valeurs\nmanquantes, redondances"),
    ("Maintenance réactive", "Intervention après\nla panne"),
    ("Arrêts non planifiés", "Coût de production\nélevé"),
]
for i, (t, d) in enumerate(steps):
    x = 0.7 + i * 3.15
    c = rect(s, x, 1.85, 2.75, 1.55, fill=NAVY_CARD, line=NAVY_LINE)
    rect(s, x, 1.85, 2.75, 0.09, fill=RED, shape=MSO_SHAPE.RECTANGLE)
    tf = txbox(s, x + 0.18, 2.05, 2.4, 1.2)
    para(tf, t, size=14, bold=True, first=True, space_after=5, align=PP_ALIGN.CENTER)
    for line in d.split("\n"):
        para(tf, line, size=11.5, color=MUTED, space_after=0, align=PP_ALIGN.CENTER)
    if i < 3:
        a = rect(s, x + 2.82, 2.45, 0.28, 0.35, fill=ACCENT, shape=MSO_SHAPE.RIGHT_ARROW)

# besoin
b = rect(s, 0.7, 3.75, 11.93, 1.0, fill=NAVY_CARD, line=ACCENT)
rect(s, 0.7, 3.75, 0.08, 1.0, fill=ACCENT, shape=MSO_SHAPE.RECTANGLE)
tf = txbox(s, 1.05, 3.93, 11.3, 0.7)
para(tf, "Besoin exprimé : passer d'une maintenance réactive à une maintenance proactive",
     size=15, bold=True, color=ACCENT, first=True, space_after=3)
para(tf, "Détecter tôt les comportements anormaux et dire au technicien quoi contrôler en premier.",
     size=12.5, color=WHITE, space_after=0)

# deux colonnes : causes / conséquences
c1 = rect(s, 0.7, 5.0, 5.85, 1.85, fill=NAVY_CARD, line=NAVY_LINE)
tf = txbox(s, 1.0, 5.18, 5.3, 1.6)
para(tf, "Causes racines", size=13.5, bold=True, color=WHITE, first=True, space_after=6)
for t in ["Formats hétérogènes entre feuilles (22 doublons, colonnes manquantes)",
          "Aucun socle de données unique ni historique exploitable",
          "Seuils de contrôle implicites, non documentés"]:
    bullet(tf, t, size=11.5, color=MUTED, space_after=4)

c2 = rect(s, 6.78, 5.0, 5.85, 1.85, fill=NAVY_CARD, line=NAVY_LINE)
tf = txbox(s, 7.08, 5.18, 5.3, 1.6)
para(tf, "Conséquences", size=13.5, bold=True, color=WHITE, first=True, space_after=6)
for t in ["Pannes détectées trop tard, arrêts non planifiés",
          "Priorisation subjective des interventions",
          "Aucune traçabilité des lignes invalides ou exclues"]:
    bullet(tf, t, size=11.5, color=MUTED, space_after=4)

notes(s, "Le point de départ est un problème industriel classique. Les données existent, "
         "mais elles sont dispersées sur 18 feuilles Excel, avec des colonnes "
         "incohérentes, des doublons et des valeurs manquantes. Résultat : personne n'a "
         "une vue d'ensemble, et l'intervention se fait après la panne. On retrouve les "
         "causes racines — formats hétérogènes, aucun socle unique, seuils implicites — "
         "et leurs conséquences : arrêts non planifiés, priorisation subjective, aucune "
         "traçabilité. L'objectif est de passer à une maintenance proactive.")

# ================================================================ SLIDE 5
s = add_slide()
header(s, 5, "Objectifs", "4 objectifs d'ingénierie")

objs = [
    ("01", "Détection précoce",
     ["Modèle non supervisé entraîné sur le parc réel",
      "Score d'anomalie continu 0 → 100",
      "5 niveaux : Normal · Low · Medium · High · Critical"], ACCENT),
    ("02", "Priorisation des contrôles",
     ["Liste de maintenance classée par criticité",
      "Comparaison aux transpondeurs pairs du même segment",
      "Seuils re-scorables immédiatement depuis l'UI"], ACCENT),
    ("03", "Diagnostic traçable",
     ["Moteur de règles : tension, No Ack, retransmissions, resets",
      "Chaque diagnostic devient une solution concrète",
      "Aucun facteur caché : formule affichée au dashboard"], GREEN),
    ("04", "Décision actionnable",
     ["Rapport PDF par transpondeur + exports Excel/CSV",
      "Interface FR/EN, 8 pages, 14 endpoints REST",
      "Lignes invalides exclues du scoring mais comptées"], GREEN),
]
for i, (n, t, body, acc) in enumerate(objs):
    col, row = i % 2, i // 2
    x = 0.7 + col * 6.15
    y = 1.8 + row * 2.6
    card(s, x, y, 5.85, 2.35, t, body, tsize=16, bsize=12, accent=acc, num=n)

notes(s, "Nos objectifs sont organisés en quatre blocs. Le premier est la détection "
         "précoce : un modèle non supervisé entraîné sur le parc réel, un score de 0 à "
         "100 et cinq niveaux de risque. Le deuxième est la priorisation : une liste de "
         "maintenance classée par criticité, une comparaison aux pairs et des seuils "
         "reconfigurables. Le troisième est le diagnostic traçable : un moteur de règles "
         "qui transforme le score en solution concrète, sans facteur caché. Le quatrième "
         "est la décision actionnable : rapports PDF, exports, interface bilingue et "
         "traçabilité des lignes invalides.")

# ================================================================ SLIDE 6
s = add_slide()
header(s, 6, "Méthodologie", "Pipeline de traitement & détection")

steps = [
    ("1", "Ingestion", ["Lecture multi-feuilles (OpenPyXL)", "Harmonisation des colonnes"]),
    ("2", "Nettoyage", ["Déduplication (22 doublons)", "Filtre d'invalidité (377 lignes)"]),
    ("3", "Features", ["7 variables techniques", "StandardScaler avant scoring"]),
    ("4", "Détection", ["Isolation Forest (non supervisé)", "Seuils statistiques IQR / MAD"]),
    ("5", "Diagnostic", ["Score 0–100 → 5 niveaux", "Règles métier → solution"]),
    ("6", "Restitution", ["Dashboard & recommandations", "Exports + rapport PDF"]),
]
for i, (n, t, body) in enumerate(steps):
    x = 0.7 + (i % 3) * 4.12
    y = 1.8 + (i // 3) * 2.05
    c = rect(s, x, y, 3.8, 1.8, fill=NAVY_CARD, line=NAVY_LINE)
    nb = rect(s, x + 0.2, y + 0.2, 0.5, 0.5, fill=ACCENT, shape=MSO_SHAPE.OVAL)
    shape_text(nb, n, size=14, bold=True, color=NAVY)
    tf = txbox(s, x + 0.85, y + 0.24, 2.75, 1.4)
    para(tf, t, size=15, bold=True, first=True, space_after=4)
    for b in body:
        para(tf, b, size=11.5, color=MUTED, space_after=2, line_spacing=1.05)
    # flèche entre colonnes
    if i % 3 < 2:
        rect(s, x + 3.85, y + 0.72, 0.22, 0.36, fill=ACCENT, shape=MSO_SHAPE.RIGHT_ARROW)
# flèche retour ligne 1 → ligne 2
rect(s, 12.5, 3.72, 0.3, 0.3, fill=ACCENT, shape=MSO_SHAPE.LEFT_ARROW)

b = rect(s, 0.7, 5.95, 11.93, 0.9, fill=NAVY_CARD, line=NAVY_LINE)
tf = txbox(s, 1.0, 6.1, 11.4, 0.65)
para(tf, "Principe méthodologique : le jeu de données ne contient AUCUN label de panne "
         "→ détection d'anomalies non supervisée, pas de prédiction de pannes.",
     size=12.5, color=AMBER, bold=True, first=True, space_after=2)
para(tf, "L'évaluation mesure la stabilité du modèle (K-Fold), jamais une accuracy "
         "sur des défaillences réelles.", size=11.5, color=MUTED, space_after=0)

notes(s, "La méthodologie suit six étapes. L'ingestion lit les 18 feuilles et harmonise "
         "les colonnes. Le nettoyage supprime les doublons et filtre les lignes invalides, "
         "qui sont comptées séparément pour la traçabilité. Le calcul de features retient "
         "7 variables techniques mises à l'échelle. La détection utilise Isolation Forest "
         "avec des seuils statistiques IQR et MAD. Le moteur de règles transforme le score "
         "en diagnostic et en solution. Enfin la restitution passe par le dashboard, les "
         "exports et le PDF. Point crucial : il n'y a aucun label de panne dans le jeu de "
         "données, donc c'est de la détection d'anomalies, pas de la prédiction.")

# ================================================================ SLIDE 7
s = add_slide()
header(s, 7, "Architecture technique", "3 couches découplées, 1 pipeline de données")

# Frontend
f = rect(s, 0.9, 1.75, 11.5, 0.85, fill=NAVY_CARD, line=ACCENT, line_w=1.5)
rect(s, 0.9, 1.75, 0.09, 0.85, fill=ACCENT, shape=MSO_SHAPE.RECTANGLE)
tf = txbox(s, 1.25, 1.88, 11.0, 0.65)
para(tf, "FRONTEND  —  React 18 · TypeScript · Vite · Tailwind CSS 4 · Recharts · Lucide",
     size=13.5, bold=True, first=True, space_after=1)
para(tf, "Dashboard · Monitoring · AI Diagnostic · Training · Import · Recommendations · Settings",
     size=11, color=MUTED, space_after=0)
down_arrow(s, 6.65, 2.68)

# API
f = rect(s, 0.9, 3.05, 11.5, 0.8, fill=NAVY_CARD, line=ACCENT, line_w=1.5)
rect(s, 0.9, 3.05, 0.09, 0.8, fill=ACCENT, shape=MSO_SHAPE.RECTANGLE)
tf = txbox(s, 1.25, 3.17, 11.0, 0.6)
para(tf, "API REST  —  FastAPI : 14 endpoints, validation automatique, docs /docs",
     size=13.5, bold=True, first=True, space_after=1)
para(tf, "GET /dashboard · /transponders · /recommendations · /export · POST /model/train · /import · /report/pdf",
     size=10.5, color=MUTED, space_after=0)
down_arrow(s, 6.65, 3.9)

# 3 modules
mods = [
    ("Data Processing", ["Pandas · NumPy · OpenPyXL",
                         "Harmonisation, dédup",
                         "Split train / holdout"]),
    ("ML Model", ["scikit-learn IsolationForest",
                  "StandardScaler · 7 features",
                  "Sérialisation joblib"]),
    ("Diagnostic Engine", ["Règles : tension, No Ack,",
                           "retransmissions, resets",
                           "→ solution de maintenance"]),
]
for i, (t, body) in enumerate(mods):
    x = 0.9 + i * 3.9
    c = rect(s, x, 4.35, 3.6, 1.55, fill=NAVY_CARD, line=NAVY_LINE)
    rect(s, x, 4.35, 3.6, 0.08, fill=GREEN, shape=MSO_SHAPE.RECTANGLE)
    tf = txbox(s, x + 0.22, 4.55, 3.2, 1.3)
    para(tf, t, size=13.5, bold=True, color=WHITE, first=True, space_after=4)
    for b in body:
        para(tf, b, size=11, color=MUTED, space_after=2, line_spacing=1.05)
down_arrow(s, 6.65, 5.95)

# sortie
f = rect(s, 0.9, 6.3, 11.5, 0.6, fill=ACCENT_DK, line=ACCENT)
shape_text(f, "RESTITUTION  —  Dashboard interactif · Exports Excel/CSV · Rapport PDF (ReportLab)",
           size=13, bold=True, color=WHITE)

notes(s, "L'architecture est en trois couches bien séparées. Le frontend React/Vite/"
         "Tailwind appelle une API FastAPI. Côté serveur, le pipeline pandas nettoie les "
         "données, le modèle ML calcule les scores, le moteur de règles produit les "
         "diagnostics, et le tout est servi au dashboard ou converti en PDF via "
         "ReportLab. Cette séparation est importante : chaque couche est remplaçable "
         "indépendamment. Par exemple, remplacer le chargement Excel par une base temps "
         "réel ne touche qu'une seule fonction.")

# ================================================================ SLIDE 8
s = add_slide()
header(s, 8, "Composants", "Stack logicielle & interface")

comps = [
    ("Frontend", ["React 18 + TypeScript", "Vite · Tailwind CSS 4",
                  "Recharts (graphiques)", "Lucide (icônes)",
                  "8 pages · FR/EN"], ACCENT),
    ("Backend", ["Python FastAPI", "Pandas · NumPy", "OpenPyXL (Excel)",
                 "14 endpoints REST", "Client API typé TS"], ACCENT),
    ("Machine Learning", ["IsolationForest", "StandardScaler", "7 features",
                          "joblib (modèle sérialisé)",
                          "CLI : python -m app.train"], GREEN),
    ("Rapports & Qualité", ["ReportLab (PDF)", "Exports Excel / CSV",
                            "4 fichiers de tests",
                            "README + note de livraison",
                            "Scripts .bat de lancement"], GREEN),
]
for i, (t, body, acc) in enumerate(comps):
    x = 0.7 + i * 3.12
    card(s, x, 1.75, 2.9, 3.3, t, body, tsize=14.5, bsize=11.5, accent=acc)

# bandeau endpoints
b = rect(s, 0.7, 5.3, 11.93, 1.5, fill=NAVY_CARD, line=NAVY_LINE)
tf = txbox(s, 1.0, 5.45, 11.4, 1.25)
para(tf, "API REST — 14 endpoints", size=13.5, bold=True, color=ACCENT, first=True,
     space_after=5)
para(tf, "GET /api/dashboard  ·  /api/segments  ·  /api/transponders (search, segment, "
         "risk, sort, page)  ·  /api/transponders/{id}  ·  /api/recommendations",
     size=11, color=WHITE, space_after=3)
para(tf, "POST /api/model/train  ·  /api/model/evaluate  ·  /api/import  ·  "
         "/api/analyses/{id}/activate  ·  GET /api/model/info  ·  /api/analyses  ·  "
         "/api/export  ·  /api/report/pdf", size=11, color=WHITE, space_after=3)
para(tf, "GET | POST /api/config  —  configuration des seuils de détection",
     size=11, color=MUTED, space_after=0)

notes(s, "Les composants sont répartis en quatre blocs. Le frontend React/TypeScript "
         "regarde 8 pages en français et anglais. Le backend FastAPI expose 14 endpoints "
         "REST documentés automatiquement sur /docs, consommés par un client API typé en "
         "TypeScript. Le bloc machine learning contient Isolation Forest, le "
         "StandardScaler, les 7 features et le modèle sérialisé en joblib, ré-entraînable "
         "en ligne de commande. Le dernier bloc regroupe les rapports PDF, les exports et "
         "la qualité de livraison : 4 fichiers de tests et une documentation complète.")

# ================================================================ SLIDE 9
s = add_slide()
header(s, 9, "Résultats", "Stabilité du modèle & indicateurs du parc")

kpis = [
    ("4 723", "lignes propres après\nnettoyage & déduplication", ACCENT),
    ("377", "lignes invalides exclues\net comptées (traçabilité)", AMBER),
    ("30,1 % ± 1,7", "taux d'anomalies K-Fold\n(modèle stable)", GREEN),
    ("33,8 %", "taux d'anomalies\nsur le jeu holdout", ACCENT),
]
for i, (v, l, acc) in enumerate(kpis):
    x = 0.7 + i * 3.12
    c = rect(s, x, 1.75, 2.9, 1.7, fill=NAVY_CARD, line=NAVY_LINE)
    rect(s, x, 1.75, 2.9, 0.09, fill=acc, shape=MSO_SHAPE.RECTANGLE)
    tf = txbox(s, x + 0.22, 2.0, 2.5, 1.4)
    para(tf, v, size=24, bold=True, color=acc, first=True, space_after=4)
    for line in l.split("\n"):
        para(tf, line, size=11.5, color=MUTED, space_after=0, line_spacing=1.05)

# split & formule
c1 = rect(s, 0.7, 3.65, 5.85, 1.55, fill=NAVY_CARD, line=NAVY_LINE)
tf = txbox(s, 1.0, 3.8, 5.3, 1.3)
para(tf, "Jeu de données", size=13.5, bold=True, color=WHITE, first=True, space_after=5)
para(tf, "3 479 lignes d'entraînement  ·  870 holdout  ·  374 exclues",
     size=12, color=MUTED, space_after=3)
para(tf, "7 features : energy_mah · battery_voltage · no_ack_ratio · retrans_ratio · "
         "resets · events · timing_packets", size=11, color=MUTED, space_after=0)

c2 = rect(s, 6.78, 3.65, 5.85, 1.55, fill=NAVY_CARD, line=NAVY_LINE)
tf = txbox(s, 7.08, 3.8, 5.3, 1.3)
para(tf, "Score de santé du parc (affiché au dashboard)", size=13.5, bold=True,
     color=WHITE, first=True, space_after=5)
para(tf, "Santé = 100 − (Σ pondération des risques / effectif) × 100",
     size=12, color=ACCENT, space_after=3)
para(tf, "Critical 1,0 · High 0,6 · Medium 0,3 · Low 0,1 — aucun facteur caché",
     size=11, color=MUTED, space_after=0)

# honnêteté méthodologique
b = rect(s, 0.7, 5.4, 11.93, 1.45, fill=NAVY_CARD, line=AMBER, line_w=1.5)
rect(s, 0.7, 5.4, 0.09, 1.45, fill=AMBER, shape=MSO_SHAPE.RECTANGLE)
tf = txbox(s, 1.05, 5.55, 11.3, 1.2)
para(tf, "⚠  Honnêteté méthodologique", size=13.5, bold=True, color=AMBER, first=True,
     space_after=4)
para(tf, "Aucun label de panne dans le dataset → c'est de la détection d'anomalies, "
         "pas de la prédiction de pannes.", size=12, color=WHITE, space_after=3)
para(tf, "L'évaluation K-Fold valide la stabilité (±1,7 point entre les folds), pas une "
         "accuracy. Les diagnostics sont des hypothèses à vérifier — cette limite est "
         "affichée dans l'application elle-même.", size=11.5, color=MUTED, space_after=0)

notes(s, "Côté résultats : le pipeline part de 4 745 lignes et produit 4 723 lignes "
         "propres après déduplication. 377 lignes invalides ne sont pas silencieusement "
         "jetées : elles sont exclues et comptées séparément, pour la traçabilité. Le "
         "split donne 3 479 lignes d'entraînement et 870 de holdout sur 7 features. Le "
         "taux d'anomalies est stable à ±1,7 point en K-Fold, ce qui valide la cohérence "
         "du modèle, et le holdout donne 33,8 %. Point méthodologique crucial : le "
         "dataset ne contient aucune colonne de défaillance réelle. Donc le modèle est "
         "non supervisé et l'évaluation mesure la stabilité, pas une accuracy. Les "
         "diagnostics sont des hypothèses à vérifier, pas des causes certaines, et nous "
         "affichons cette limite dans l'application.")

# ================================================================ SLIDE 10
s = add_slide()
header(s, 10, "Validation & démonstration", "Qualité logicielle et parcours utilisateur")

# galerie de captures (3 pages clés de l'application)
shots = [
    ("monitoring.png", "Figure 2 — Surveillance : recherche, filtres, tri"),
    ("recommendations.png", "Figure 3 — Recommandations : liste priorisée"),
    ("training.png", "Figure 4 — Entraînement IA : features & paramètres"),
]
shot_w = 3.817
for i, (fn, cap) in enumerate(shots):
    x = 0.7 + i * (shot_w + 0.24)
    hh = add_shot(s, fn, x, 1.68, shot_w)
    caption(s, cap, x, 1.68 + hh + 0.1, shot_w)

# carte : démo 8 pages
c = rect(s, 0.7, 4.4, 5.85, 2.35, fill=NAVY_CARD, line=NAVY_LINE)
rect(s, 0.7, 4.4, 5.85, 0.09, fill=ACCENT, shape=MSO_SHAPE.RECTANGLE)
tf = txbox(s, 1.0, 4.6, 5.3, 2.1)
para(tf, "Démonstration — 8 pages", size=14, bold=True, color=ACCENT, first=True,
     space_after=4)
demo = [
    ("Tableau de bord", "KPI, score de santé, distributions"),
    ("Surveillance", "recherche, filtres, tri, pagination"),
    ("AI Diagnostic", "facteurs IA, diagnostic, PDF"),
    ("Entraînement IA", "features, Train / Evaluate / Retrain"),
    ("Import de données", "import Excel → vérif → analyse"),
    ("Recommandations", "liste priorisée à contrôler"),
    ("Seuils & Configuration", "seuils ; PLC/MES/SCADA non connectés"),
    ("À propos", "stack technique et avertissements"),
]
for t, d in demo:
    p = tf.add_paragraph()
    p.space_after = Pt(2)
    p.line_spacing = 1.0
    r = p.add_run()
    r.text = f"▸ {t} — "
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.name = FONT
    r.font.color.rgb = WHITE
    r2 = p.add_run()
    r2.text = d
    r2.font.size = Pt(10.5)
    r2.font.name = FONT
    r2.font.color.rgb = MUTED

# carte : validation & livraison
c = rect(s, 6.78, 4.4, 5.85, 2.35, fill=NAVY_CARD, line=NAVY_LINE)
rect(s, 6.78, 4.4, 5.85, 0.09, fill=GREEN, shape=MSO_SHAPE.RECTANGLE)
tf = txbox(s, 7.08, 4.6, 5.3, 2.1)
para(tf, "Validation & livraison", size=14, bold=True, color=GREEN, first=True,
     space_after=4)
for t in ["test_unit · test_processing · test_api · test_integration",
          "stat_analysis.py (analyse statistique du parc)",
          "README · DELIVERY_NOTE · PUBLIC_DELIVERY_README",
          "Lancement : start-backend.bat / start-frontend.bat",
          "Modèle ré-entraînable : python -m app.train",
          "API REST documentée sur http://localhost:8000/docs"]:
    bullet(tf, t, size=11, color=MUTED, space_after=3)

notes(s, "La démo suit le parcours utilisateur réel sur 8 pages : le Dashboard avec les "
         "KPI globaux et le score de santé, le Monitoring pour explorer le parc, la page "
         "AI Diagnostic avec les facteurs qui déclenchent l'anomalie et le rapport PDF, "
         "l'entraînement du modèle, l'import Excel, la liste priorisée de maintenance, "
         "les Settings pour les seuils — notez que les intégrations PLC/MES/SCADA y "
         "figurent explicitement comme non connectées car elles ne sont pas "
         "implémentées — et enfin la page About. Côté qualité : quatre fichiers de tests "
         "couvrant l'unitaire, le traitement, l'API et l'intégration, une documentation "
         "complète et un lancement en deux scripts.")

# ================================================================ SLIDE 11
s = add_slide()
header(s, 11, "Conclusion", "Bilan du système livré")

b = rect(s, 0.7, 1.7, 11.93, 1.15, fill=NAVY_CARD, line=ACCENT, line_w=1.5)
tf = txbox(s, 1.05, 1.87, 11.3, 0.9)
para(tf, "Une plateforme complète, honnête et démontrable", size=17, bold=True,
     color=ACCENT, first=True, space_after=4)
para(tf, "De l'Excel brut au rapport de maintenance priorisé — avec un modèle stable, "
         "des seuils transparents et une UI professionnelle FR/EN, tout en assumant "
         "clairement ses limites méthodologiques.", size=12.5, color=WHITE, space_after=0)

pts = [
    ("Chaîne complète", ["Ingestion → nettoyage → détection",
                          "→ diagnostic → rapport PDF",
                          "et exports Excel/CSV"], ACCENT),
    ("Modèle stable", ["Isolation Forest non supervisé",
                        "30,1 % ± 1,7 pt en K-Fold",
                        "7 features, seuils IQR/MAD"], GREEN),
    ("Transparence", ["Formule de santé affichée",
                      "Seuils modifiables et re-scorés",
                      "Limites assumées dans l'UI"], GREEN),
    ("Livraison prête", ["Tests unitaires à intégration",
                         "Documentation + scripts .bat",
                         "API REST documentée"], ACCENT),
]
for i, (t, body, acc) in enumerate(pts):
    x = 0.7 + i * 3.12
    card(s, x, 3.1, 2.9, 2.3, t, body, tsize=14, bsize=11.5, accent=acc)

b = rect(s, 0.7, 5.7, 11.93, 1.15, fill=NAVY_CARD, line=NAVY_LINE)
tf = txbox(s, 1.0, 5.88, 11.4, 0.9)
para(tf, "Limites assumées", size=13, bold=True, color=AMBER, first=True, space_after=4)
para(tf, "ACT.xlsx exclu de la livraison publique (confidentialité industrielle)  ·  "
         "diagnostics = hypothèses à vérifier  ·  PLC / MES / SCADA : pas implémentées, "
         "affichées honnêtement dans l'UI  ·  prêt pour une vraie base temps réel "
         "(TimescaleDB / InfluxDB).", size=11.5, color=MUTED, space_after=0)

notes(s, "Pour conclure, Transponder AI couvre toute la chaîne : de l'Excel brut jusqu'au "
         "rapport de maintenance priorisé, avec un modèle statistiquement stable à "
         "±1,7 point en K-Fold, des seuils et une formule transparents, et une interface "
         "professionnelle en français et anglais. La livraison est prête : tests, "
         "documentation, scripts de lancement et API documentée. Et surtout, elle le fait "
         "en assumant honnêtement ses limites méthodologiques : le fichier de données "
         "réelles n'est pas livré, les diagnostics restent des hypothèses et les "
         "intégrations industrielles ne sont pas présentées comme implémentées.")

# ================================================================ SLIDE 12
s = add_slide()
header(s, 12, "Perspectives", "De la détection d'anomalies à la vraie prédiction")

persp = [
    ("01", "Supervision du modèle",
     ["Collecter des labels de panne réels",
      "Passer de la détection à la prédiction",
      "Survie & time-to-failure par transpondeur"], ACCENT),
    ("02", "Historique temporel",
     ["Intégration IoT / SCADA",
      "Tendances par transpondeur dans le temps",
      "Détection de dérive progressive"], ACCENT),
    ("03", "Industrialisation",
     ["Déploiement Docker conteneurisé",
      "Base temps réel (TimescaleDB / InfluxDB)",
      "Remplacement localisé dans load_excel"], GREEN),
    ("04", "Alerting & pilotage",
     ["Alertes email / webhook sur seuil Critical",
      "Tableaux de bord par segment",
      "Reporting périodique automatisé"], GREEN),
]
for i, (n, t, body, acc) in enumerate(persp):
    x = 0.7 + i * 3.12
    card(s, x, 1.8, 2.9, 3.1, t, body, tsize=14.5, bsize=11.5, accent=acc, num=n)

# trajectoire
b = rect(s, 0.7, 5.25, 11.93, 1.55, fill=NAVY_CARD, line=NAVY_LINE)
tf = txbox(s, 1.0, 5.42, 11.4, 1.3)
para(tf, "Trajectoire d'évolution", size=13.5, bold=True, color=ACCENT, first=True,
     space_after=6)
para(tf, "Aujourd'hui : détection non supervisée & diagnostic par règles",
     size=12, color=WHITE, space_after=4)
para(tf, "Demain : apprentissage supervisé sur historique de pannes → prédiction du "
         "temps avant panne, corrélée aux flux IoT/SCADA, avec alerting automatique et "
         "déploiement conteneurisé.", size=11.5, color=MUTED, space_after=0)

notes(s, "Pour la suite, la priorité est d'obtenir des labels de panne réels : avec un "
         "historique d'échecs, on pourrait passer de la détection d'anomalies à de la "
         "vraie prédiction de temps avant panne. Ensuite, brancher un historique "
         "temporel IoT/SCADA pour suivre l'évolution de chaque transpondeur, "
         "containeriser le déploiement en Docker avec une base temps réel comme "
         "TimescaleDB ou InfluxDB, et ajouter des alertes automatiques email ou webhook "
         "dès qu'un transpondeur atteint le niveau Critical. La trajectoire est claire : "
         "d'aujourd'hui à demain, de la détection à la prédiction.")

# ---------------------------------------------------------------- save
out = r"C:\Users\gaith\Desktop\battfinal\presentation.pptx"
prs.save(out)
print(f"OK: {out} ({len(prs.slides.__iter__.__self__._sldIdLst)} slides)")
