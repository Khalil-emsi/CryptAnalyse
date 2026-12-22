# -*- coding: utf-8 -*-
"""
Genere docs/presentation.pptx : support de soutenance PowerPoint anime.

Design : bleu encre (#0E1726) base, emeraude (#1FB47A) = "padding valide" /
octet recupere, corail (#EC6350) = "invalide" / l'attaque. Formes arrondies,
typo Corbel (ronde, moderne, livree avec Office). 12 slides :
  1 Hero  2 Plan  3 Problematique  4 Rappels  5 Oracle  6 Principe
  7 Exemple  8 Demo  9 Resultats  10 Outils  11 Contre-mesures  12 Conclusion

Animations :
  - transition "fondu" sur chaque diapo ;
  - cascade d'entree (fade) sur les elements de contenu, declenchee au clic
    puis enchainee automatiquement ;
  - notes orateur sur chaque diapo (mode Presentateur).

Dependances : python-pptx, Pillow. Aucun reseau requis.
Usage :  .venv/Scripts/python.exe docs/make_pptx.py
"""
from __future__ import annotations
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
OUT = os.path.join(HERE, "presentation.pptx")

# ----------------------------------------------------------------- palette
INK      = RGBColor(0x0E, 0x17, 0x26)
INK_PANEL= RGBColor(0x16, 0x22, 0x38)
PAPER    = RGBColor(0xF3, 0xF6, 0xFB)
CARD     = RGBColor(0xFF, 0xFF, 0xFF)
EMERALD  = RGBColor(0x1F, 0xB4, 0x7A)
EMER_SOFT= RGBColor(0x18, 0x3A, 0x30)
CORAL    = RGBColor(0xEC, 0x63, 0x50)
CORAL_SOFT=RGBColor(0x3A, 0x22, 0x20)
ONDARK   = RGBColor(0xE8, 0xEE, 0xF7)
ONDARKMUT= RGBColor(0x8A, 0x97, 0xAB)
ONLIGHT  = RGBColor(0x11, 0x1B, 0x2E)
ONLIGHTMUT=RGBColor(0x5A, 0x67, 0x7B)
HAIR     = RGBColor(0xD7, 0xDE, 0xEA)
CODE_BG_D= RGBColor(0x0A, 0x13, 0x24)
CODE_BG_L= RGBColor(0x10, 0x1A, 0x2E)
AMBER    = RGBColor(0xF2, 0xB8, 0x6B)

FONT_H = "Corbel"
FONT_B = "Corbel"
FONT_M = "Consolas"

SW, SH = 13.333, 7.5
P_NS = "http://schemas.openxmlformats.org/drawingml/2006/presentation"
MX = 0.9  # marge gauche


# --------------------------------------------------------------- helpers
def _no_shadow(shape):
    sp = shape._element.spPr
    if sp.find(qn('a:effectLst')) is None:
        etree.SubElement(sp, qn('a:effectLst'))


def rrect(slide, x, y, w, h, fill=None, line=None, line_w=1.0, radius=0.09):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                Inches(x), Inches(y), Inches(w), Inches(h))
    try:
        sh.adjustments[0] = radius
    except Exception:
        pass
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(line_w)
    _no_shadow(sh)
    sh.shadow.inherit = False
    return sh


def chip(slide, x, y, w, h, fill, text, txt_color, size=12, bold=True):
    sh = rrect(slide, x, y, w, h, fill=fill, radius=0.5)
    tf = sh.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.08); tf.margin_right = Inches(0.08)
    tf.margin_top = Inches(0.02); tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text
    r.font.name = FONT_B; r.font.size = Pt(size); r.font.bold = bold
    r.font.color.rgb = txt_color
    return sh


def textbox(slide, x, y, w, h, runs, align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP, line_spacing=1.0, space_after=6):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        p.space_before = Pt(0)
        for text, st in para:
            r = p.add_run(); r.text = text
            r.font.name = st.get("font", FONT_B)
            r.font.size = Pt(st.get("size", 16))
            r.font.bold = st.get("bold", False)
            r.font.italic = st.get("italic", False)
            r.font.color.rgb = st.get("color", ONLIGHT)
    return tb


def eyebrow(slide, x, y, text, color=EMERALD):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(7), Inches(0.35))
    tf = tb.text_frame; tf.word_wrap = False
    tf.margin_left = 0; tf.margin_top = 0; tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = text
    r.font.name = FONT_B; r.font.size = Pt(12.5); r.font.bold = True
    r.font.color.rgb = color
    return tb


def footer(slide, n, dark):
    col = ONDARKMUT if dark else ONLIGHTMUT
    tb = slide.shapes.add_textbox(Inches(0.9), Inches(7.02), Inches(8), Inches(0.3))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run(); r.text = f"{n:02d}  —  EMSI · Honoris United Universities"
    r.font.name = FONT_M; r.font.size = Pt(9); r.font.color.rgb = col


def bg(slide, rgb):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb


def codeblock(slide, x, y, w, h, lines, dark=True, size=12):
    box = rrect(slide, x, y, w, h,
                fill=(CODE_BG_D if dark else CODE_BG_L), radius=0.06)
    tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = Inches(0.18); tf.margin_right = Inches(0.14)
    tf.margin_top = Inches(0.14); tf.margin_bottom = Inches(0.12)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, segs in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.25
        for text, color in segs:
            r = p.add_run(); r.text = text
            r.font.name = FONT_M; r.font.size = Pt(size)
            r.font.color.rgb = color
    return box


def h_title(slide, text, dark, size=32):
    col = ONDARK if dark else ONLIGHT
    return textbox(slide, MX, 1.15, 11.5, 0.9,
                   [[(text, {"font": FONT_H, "size": size, "bold": True, "color": col})]])


# --------------------------------------------------------------- animations
def add_transition(slide, kind="fade", spd="med"):
    tr = etree.SubElement(slide._element, qn('p:transition'))
    tr.set('spd', spd)
    etree.SubElement(tr, qn('p:' + kind))


def _effect_xml(cid, spid, node_type, delay, dur=420):
    set_id = cid + 1
    anim_id = cid + 2
    return f"""
      <p:par xmlns:p="{P_NS}">
        <p:cTn id="{cid}" presetID="10" presetClass="entr" presetSubtype="0"
               fill="hold" grpId="0" nodeType="{node_type}">
          <p:stCondLst><p:cond delay="{delay}"/></p:stCondLst>
          <p:childTnLst>
            <p:set>
              <p:cBhvr>
                <p:cTn id="{set_id}" dur="1" fill="hold">
                  <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                </p:cTn>
                <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>
              </p:cBhvr>
              <p:to><p:strVal val="visible"/></p:to>
            </p:set>
            <p:animEffect transition="in" filter="fade">
              <p:cBhvr>
                <p:cTn id="{anim_id}" dur="{dur}"/>
                <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
              </p:cBhvr>
            </p:animEffect>
          </p:childTnLst>
        </p:cTn>
      </p:par>"""


def add_cascade(slide, spids, gap=140, dur=420):
    if not spids:
        return
    effects = []
    cid = 5
    for i, spid in enumerate(spids):
        node = "clickEffect" if i == 0 else "afterEffect"
        delay = "0" if i == 0 else str(gap)
        effects.append(_effect_xml(cid, spid, node, delay, dur))
        cid += 3
    bld = "".join(f'<p:bldP spid="{s}" grpId="0"/>' for s in spids)
    timing = f"""
    <p:timing xmlns:p="{P_NS}">
      <p:tnLst>
        <p:par>
          <p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">
            <p:childTnLst>
              <p:seq concurrent="1" nextAc="seek">
                <p:cTn id="2" dur="indefinite" nodeType="mainSeq">
                  <p:childTnLst>
                    <p:par>
                      <p:cTn id="3" fill="hold">
                        <p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>
                        <p:childTnLst>
                          <p:par>
                            <p:cTn id="4" fill="hold">
                              <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                              <p:childTnLst>
                                {''.join(effects)}
                              </p:childTnLst>
                            </p:cTn>
                          </p:par>
                        </p:childTnLst>
                      </p:cTn>
                    </p:par>
                  </p:childTnLst>
                </p:cTn>
                <p:prevCondLst>
                  <p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
                </p:prevCondLst>
                <p:nextCondLst>
                  <p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
                </p:nextCondLst>
              </p:seq>
            </p:childTnLst>
          </p:cTn>
        </p:par>
      </p:tnLst>
      <p:bldLst>{bld}</p:bldLst>
    </p:timing>"""
    slide._element.append(etree.fromstring(timing.encode("utf-8")))


# --------------------------------------------------------------- logos
def flat_logo(src, dst):
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    base = Image.new("RGBA", im.size, (255, 255, 255, 255))
    base.alpha_composite(im)
    base.convert("RGB").save(dst, "PNG")
    return dst


def logo_chip(slide, x, y, img, h=0.62, pad=0.14):
    from PIL import Image
    im = Image.open(img)
    ratio = im.width / im.height
    ih = h - 2 * pad
    iw = ih * ratio
    w = iw + 2 * pad
    rrect(slide, x, y, w, h, fill=CARD, radius=0.28)
    slide.shapes.add_picture(img, Inches(x + pad), Inches(y + pad),
                             Inches(iw), Inches(ih))
    return w


# =============================================================== build
def build():
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    blank = prs.slide_layouts[6]

    emsi = flat_logo(os.path.join(ASSETS, "emsi.png"),
                     os.path.join(ASSETS, "_emsi_flat.png"))
    honoris = os.path.join(ASSETS, "honoris.jpg")

    # ---------------------------------------------------------- 01 HERO
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    anim.append(eyebrow(s, MX, 1.5, "— soutenance · cryptanalyse appliquee").shape_id)
    t = textbox(s, MX, 2.0, 11.4, 2.3, [
        [("Attaque par oracle de padding", {"font": FONT_H, "size": 46, "bold": True, "color": ONDARK})],
        [("sur CBC", {"font": FONT_H, "size": 46, "bold": True, "color": ONDARK}),
         ("  —  l'attaque de Vaudenay", {"font": FONT_H, "size": 46, "bold": True, "color": EMERALD})],
    ], line_spacing=1.02, space_after=2)
    anim.append(t.shape_id)
    anim.append(textbox(s, MX, 4.25, 10.5, 0.9, [
        [("Dechiffrer un message AES-CBC complet ", {"size": 17, "color": ONDARKMUT}),
         ("sans jamais connaitre la cle", {"size": 17, "bold": True, "color": ONDARK}),
         (", un octet a la fois.", {"size": 17, "color": ONDARKMUT})],
    ]).shape_id)
    anim.append(textbox(s, MX, 6.05, 7, 0.4, [
        [("Walid BENHACHIMI", {"size": 15, "bold": True, "color": ONDARK}),
         ("   ·   ", {"size": 15, "color": ONDARKMUT}),
         ("Khalil AARABA", {"size": 15, "bold": True, "color": ONDARK})],
    ]).shape_id)
    w1 = logo_chip(s, 10.1, 5.95, emsi, h=0.66)
    logo_chip(s, 10.1 + w1 + 0.15, 5.95, honoris, h=0.66)
    footer(s, 1, True)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 02 PLAN
    s = prs.slides.add_slide(blank); bg(s, PAPER)
    anim = []
    eyebrow(s, MX, 0.8, "— plan")
    anim.append(h_title(s, "Plan de la presentation", dark=False, size=30).shape_id)
    plan = [
        ("Comprendre la faille", [
            ("1", "Problematique"), ("2", "Rappels — CBC & PKCS#7"),
            ("3", "L'oracle de padding"), ("4", "Le principe de l'attaque")]),
        ("Demontrer & defendre", [
            ("5", "Exemple & demonstration"), ("6", "Resultats mesures"),
            ("7", "Outils utilises"), ("8", "Contre-mesures & conclusion")]),
    ]
    for ci, (titre, items) in enumerate(plan):
        x = MX + ci * (5.65 + 0.3)
        card = rrect(s, x, 2.35, 5.65, 3.6, fill=CARD, radius=0.07, line=HAIR, line_w=1.0)
        anim.append(card.shape_id)
        textbox(s, x + 0.35, 2.65, 5.0, 0.5,
                [[(titre, {"font": FONT_H, "size": 17, "bold": True, "color": ONLIGHT})]])
        rows = []
        for num, lbl in items:
            rows.append([(num + "   ", {"font": FONT_H, "size": 16, "bold": True, "color": EMERALD}),
                         (lbl, {"size": 15.5, "color": ONLIGHT})])
        textbox(s, x + 0.35, 3.3, 5.0, 2.4, rows, line_spacing=1.1, space_after=11)
    footer(s, 2, False)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 03 PROBLEMATIQUE
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    eyebrow(s, MX, 0.8, "— problematique")
    anim.append(h_title(s, "Chiffrer suffit-il a proteger ?", dark=True, size=32).shape_id)
    anim.append(textbox(s, MX, 2.45, 6.1, 3.2, [
        [("Une intuition dangereuse : ", {"size": 16, "color": ONDARKMUT}),
         ("« c'est chiffre, donc c'est sur ».", {"size": 16, "bold": True, "color": ONDARK})],
        [("En realite, le chiffrement n'assure que la ", {"size": 16, "color": ONDARKMUT}),
         ("confidentialite", {"size": 16, "bold": True, "color": ONDARK}),
         (" — ni l'integrite, ni l'authenticite.", {"size": 16, "color": ONDARKMUT})],
        [("CBC est mallEable, et le destinataire trahit, par sa reaction, la validite du bourrage. ",
          {"size": 16, "color": ONDARKMUT}),
         ("Un seul bit suffit.", {"size": 16, "bold": True, "color": CORAL})],
    ], line_spacing=1.22, space_after=12).shape_id)
    q = rrect(s, MX, 5.55, 6.1, 0.95, fill=EMER_SOFT, radius=0.12)
    tf = q.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.2); tf.margin_right = Inches(0.2)
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = "Question : peut-on dechiffrer sans la cle ?  "
    r.font.name = FONT_H; r.font.size = Pt(16); r.font.bold = True; r.font.color.rgb = ONDARK
    r2 = p.add_run(); r2.text = "→  Oui."
    r2.font.name = FONT_H; r2.font.size = Pt(16); r2.font.bold = True; r2.font.color.rgb = EMERALD
    anim.append(q.shape_id)
    # carte droite : les 3 proprietes
    card = rrect(s, 7.65, 2.45, 4.8, 4.05, fill=INK_PANEL, radius=0.07)
    anim.append(card.shape_id)
    textbox(s, 7.95, 2.75, 4.2, 0.5,
            [[("Ce que couvre le chiffrement", {"font": FONT_H, "size": 16, "bold": True, "color": ONDARK})]])
    props = [("Confidentialite", True, "on ne peut pas LIRE le message"),
             ("Integrite", False, "detecter une modification"),
             ("Authenticite", False, "garantir l'origine")]
    for i, (nom, ok, desc) in enumerate(props):
        yy = 3.45 + i * 0.95
        mark = "✓" if ok else "✗"
        mc = EMERALD if ok else CORAL
        chip(s, 7.95, yy, 0.5, 0.5, (EMER_SOFT if ok else CORAL_SOFT), mark, mc, size=15)
        textbox(s, 8.6, yy - 0.02, 3.6, 0.9, [
            [(nom, {"size": 15, "bold": True, "color": (ONDARK if ok else ONDARKMUT)})],
            [(desc, {"size": 12.5, "color": ONDARKMUT})],
        ], line_spacing=1.05, space_after=0)
    footer(s, 3, True)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 04 RAPPELS
    s = prs.slides.add_slide(blank); bg(s, PAPER)
    anim = []
    eyebrow(s, MX, 0.8, "— les bases")
    anim.append(h_title(s, "CBC + PKCS#7, en deux idees", dark=False, size=32).shape_id)
    c1 = rrect(s, MX, 2.35, 5.45, 3.7, fill=CARD, radius=0.07, line=HAIR, line_w=1.0)
    anim.append(c1.shape_id)
    textbox(s, MX + 0.35, 2.7, 4.8, 3.1, [
        [("Chainage CBC", {"font": FONT_H, "size": 18, "bold": True, "color": ONLIGHT})],
        [("Chaque bloc est mele (XOR) au chiffre precedent avant AES. Donc :",
          {"size": 14.5, "color": ONLIGHTMUT})],
        [("P\u1d62 = D\u2096(C\u1d62) XOR C\u1d62\u208b\u2081",
          {"font": FONT_M, "size": 15, "bold": True, "color": ONLIGHT})],
        [("Modifier un octet du bloc precedent modifie le MEME octet du clair : CBC est mallEable.",
          {"size": 14.5, "color": ONLIGHTMUT})],
    ], line_spacing=1.12, space_after=8)
    c2 = rrect(s, MX + 5.75, 2.35, 5.45, 3.7, fill=CARD, radius=0.07, line=HAIR, line_w=1.0)
    anim.append(c2.shape_id)
    textbox(s, MX + 6.1, 2.7, 4.8, 3.1, [
        [("Bourrage PKCS#7", {"font": FONT_H, "size": 18, "bold": True, "color": ONLIGHT})],
        [("Le dernier bloc est complete par p octets valant tous p.",
          {"size": 14.5, "color": ONLIGHTMUT})],
        [("… 03 03 03   ·   02 02   ·   01",
          {"font": FONT_M, "size": 15, "bold": True, "color": EMERALD})],
        [("A la reception, on verifie ce bourrage — et c'est exactement cette verification qui fuit.",
          {"size": 14.5, "color": ONLIGHTMUT})],
    ], line_spacing=1.12, space_after=8)
    footer(s, 4, False)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 05 ORACLE
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    eyebrow(s, MX, 0.8, "— la faille")
    anim.append(h_title(s, "L'oracle de padding", dark=True, size=32).shape_id)
    c1 = rrect(s, MX, 2.4, 5.45, 3.5, fill=INK_PANEL, radius=0.07)
    anim.append(c1.shape_id)
    textbox(s, MX + 0.35, 2.7, 4.8, 0.5,
            [[("Il ne repond qu'une chose", {"font": FONT_H, "size": 17, "bold": True, "color": ONDARK})]])
    chip(s, MX + 0.35, 3.35, 1.85, 0.5, EMER_SOFT, "● 200 · valide", EMERALD, size=13)
    chip(s, MX + 2.35, 3.35, 2.0, 0.5, CORAL_SOFT, "● 403 · invalide", CORAL, size=13)
    textbox(s, MX + 0.35, 4.1, 4.8, 1.5, [
        [("Jamais le clair, jamais la cause de l'echec. ", {"size": 14.5, "color": ONDARKMUT}),
         ("Un seul bit observable", {"size": 14.5, "bold": True, "color": ONDARK}),
         (" par requete.", {"size": 14.5, "color": ONDARKMUT})],
    ], line_spacing=1.15)
    c2 = rrect(s, MX + 5.75, 2.4, 5.45, 3.5, fill=INK_PANEL, radius=0.07)
    anim.append(c2.shape_id)
    textbox(s, MX + 6.1, 2.7, 4.8, 3.0, [
        [("Ce que l'attaquant sait", {"font": FONT_H, "size": 17, "bold": True, "color": ONDARK})],
        [("Possede  ", {"size": 14.5, "bold": True, "color": EMERALD}),
         ("le chiffre (IV, C\u2081…C\u2099) et l'acces a l'oracle.", {"size": 14.5, "color": ONDARKMUT})],
        [("Ignore  ", {"size": 14.5, "bold": True, "color": CORAL}),
         ("la cle, le clair, la valeur intermediaire.", {"size": 14.5, "color": ONDARKMUT})],
        [("Un oracle, c'est TOUTE difference observable : code HTTP, message d'erreur, ou meme le temps de reponse.",
          {"size": 14.5, "color": ONDARKMUT})],
    ], line_spacing=1.15, space_after=10)
    footer(s, 5, True)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 06 PRINCIPE
    s = prs.slides.add_slide(blank); bg(s, PAPER)
    anim = []
    eyebrow(s, MX, 0.8, "— le principe")
    anim.append(h_title(s, "Recuperer la valeur intermediaire", dark=False, size=30).shape_id)
    anim.append(textbox(s, MX, 2.3, 6.1, 2.2, [
        [("I = D\u2096(C)", {"font": FONT_M, "size": 16, "bold": True, "color": ONLIGHT}),
         (" ne depend QUE de C, pas du bloc precedent.", {"size": 15.5, "color": ONLIGHTMUT})],
        [("On falsifie le bloc precedent C' : le clair devient",
          {"size": 15.5, "color": ONLIGHTMUT})],
        [("P' = I XOR C'", {"font": FONT_M, "size": 16, "bold": True, "color": ONLIGHT})],
        [("On cherche C' qui rend le bourrage valide, et on en deduit I.",
          {"size": 15.5, "color": ONLIGHTMUT})],
    ], line_spacing=1.2, space_after=10).shape_id)
    anim.append(codeblock(s, MX, 4.75, 6.1, 1.4, [
        [("cherche C'[15] | padding valide", ONDARK)],
        [("=> P'[15] = ", ONDARK), ("0x01", AMBER),
         ("  =>  I[15] = C'[15] XOR ", ONDARK), ("0x01", AMBER)],
    ], dark=False, size=12.5).shape_id)
    card = rrect(s, 7.6, 2.5, 4.85, 3.4, fill=CARD, radius=0.07, line=HAIR, line_w=1.0)
    anim.append(card.shape_id)
    textbox(s, 7.9, 2.85, 4.3, 0.5,
            [[("C' (falsifie)   XOR   I = D\u2096(C)",
               {"font": FONT_M, "size": 13.5, "color": ONLIGHTMUT})]], align=PP_ALIGN.CENTER)
    textbox(s, 7.9, 3.7, 4.3, 0.6,
            [[("P' = I XOR C'", {"font": FONT_M, "size": 16, "bold": True, "color": ONLIGHT})]],
            align=PP_ALIGN.CENTER)
    chip(s, 9.35, 4.55, 1.35, 0.5, RGBColor(0xDF, 0xF4, 0xEA), "● padding valide ?", EMERALD, size=12)
    footer(s, 6, False)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 07 EXEMPLE
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    eyebrow(s, MX, 0.8, "— exemple reel · reproductible")
    anim.append(h_title(s, "Un octet, pas a pas", dark=True, size=32).shape_id)
    anim.append(codeblock(s, MX, 2.5, 5.5, 3.1, [
        [('Message = ', ONDARK), ('"ATTACK AT DAWN!!"', EMERALD)],
        [('IV  = 0f1e2d3c … c3d2e1f0', ONDARK)],
        [('C\u2081  = 1ab7c9bf … bbfe93f9', ONDARKMUT)],
        [('', ONDARK)],
        [("C'[15] accepte par l'oracle -> ", ONDARK), ('d0', AMBER)],
        [('I\u2081[15] = d0 XOR 01 = ', ONDARK), ('d1', EMERALD)],
        [("P\u2081[15] = d1 XOR f0 = 21 = '!'", ONDARK)],
    ], dark=True, size=12.5).shape_id)
    msg = "ATTACK AT DAWN!!"
    hexes = ["41","54","54","41","43","4b","20","41","54","20","44","41","57","4e","21","21"]
    gx, gy = 6.9, 2.75
    cw, chh, gap = 1.28, 0.95, 0.14
    cells = []
    for i in range(16):
        col = i % 4; row = i // 4
        x = gx + col * (cw + gap); y = gy + row * (chh + gap)
        cell = rrect(s, x, y, cw, chh, fill=INK_PANEL, radius=0.16)
        tf = cell.text_frame; tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = hexes[i]
        r.font.name = FONT_M; r.font.size = Pt(15); r.font.bold = True; r.font.color.rgb = EMERALD
        p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run(); r2.text = msg[i] if msg[i] != " " else "·"
        r2.font.name = FONT_M; r2.font.size = Pt(11); r2.font.color.rgb = ONDARKMUT
        cells.append(cell.shape_id)
    cap = textbox(s, MX, 5.95, 11, 0.6, [
        [("16 positions plus tard : ", {"size": 15, "color": ONDARKMUT}),
         ("« ATTACK AT DAWN!! »", {"size": 15, "bold": True, "color": EMERALD}),
         ("  — sans la cle.", {"size": 15, "color": ONDARKMUT})],
    ])
    footer(s, 7, True)
    add_transition(s); add_cascade(s, anim + cells + [cap.shape_id], gap=90)

    # ---------------------------------------------------------- 08 DEMO
    s = prs.slides.add_slide(blank); bg(s, PAPER)
    anim = []
    eyebrow(s, MX, 0.8, "— la demo")
    anim.append(h_title(s, "Reproductible en direct", dark=False, size=30).shape_id)
    anim.append(codeblock(s, MX, 2.35, 11.3, 1.0, [
        [('python demo/web_app.py        ', ONDARK), ('# interface web animee', ONDARKMUT)],
    ], dark=False, size=14).shape_id)
    anim.append(codeblock(s, MX, 3.6, 11.3, 2.25, [
        [("Clair reconstruit : ", ONDARKMUT), ("Message secret EMSI", EMERALD)],
        [("Identique au secret original : ", ONDARKMUT), ("OUI", EMERALD)],
        [("Appels a l'oracle : 4118  (~217 / octet)", ONDARK)],
        [("La grille se remplit octet par octet, dans le navigateur.", ONDARK)],
        [("Fonctionne aussi via l'oracle HTTP (Flask) : independant du transport.", ONDARKMUT)],
    ], dark=False, size=13).shape_id)
    footer(s, 8, False)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 09 RESULTATS
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    eyebrow(s, MX, 0.8, "— resultats")
    anim.append(h_title(s, "Un cout lineaire, independant de la cle", dark=True, size=30).shape_id)
    anim.append(textbox(s, MX, 2.4, 4.2, 1.8,
                        [[("~128", {"font": FONT_H, "size": 72, "bold": True, "color": EMERALD})]]).shape_id)
    anim.append(textbox(s, MX, 3.85, 4.2, 1.2, [
        [("appels a l'oracle par octet de clair", {"size": 15, "color": ONDARKMUT})],
        [("81 tests verts · attaque sans la cle", {"font": FONT_M, "size": 12.5, "color": ONDARKMUT})],
    ], space_after=6).shape_id)
    data = [("16 octets", 123.9, "124"), ("48 octets", 118.1, "118"), ("100 octets", 138.2, "138")]
    bx, by, bw = 5.7, 2.65, 6.6
    bars = []
    for i, (lbl, val, txt) in enumerate(data):
        y = by + i * 1.0
        textbox(s, bx, y, 3, 0.35, [[(lbl, {"size": 12.5, "color": ONDARKMUT})]])
        textbox(s, bx, y, bw, 0.35, [[(txt + " / octet", {"font": FONT_M, "size": 12.5, "color": ONDARK})]],
                align=PP_ALIGN.RIGHT)
        rrect(s, bx, y + 0.4, bw, 0.22, fill=INK_PANEL, radius=0.5)
        frac = max(0.12, min(1.0, (val - 100) / 40.0))
        bars.append(rrect(s, bx, y + 0.4, bw * frac, 0.22, fill=EMERALD, radius=0.5).shape_id)
    anim.append(textbox(s, bx, by + 3.15, bw, 0.6,
                        [[("Mesure 118–138 pour une theorie de ~128. Le cout croit avec la taille du chiffre, jamais avec la cle.",
                           {"size": 13, "color": ONDARKMUT})]], line_spacing=1.1).shape_id)
    footer(s, 9, True)
    add_transition(s); add_cascade(s, anim + bars, gap=120)

    # ---------------------------------------------------------- 10 OUTILS
    s = prs.slides.add_slide(blank); bg(s, PAPER)
    anim = []
    eyebrow(s, MX, 0.8, "— outils")
    anim.append(h_title(s, "Outils & technologies", dark=False, size=30).shape_id)
    outils = [
        ("Langage", "Python 3"),
        ("Cryptographie", "cryptography (AES bloc)"),
        ("Oracle & reseau", "Flask · requests (HTTP)"),
        ("Tests", "pytest — 81 tests"),
        ("Demonstration", "rich (CLI) · Flask + SSE (web)"),
        ("Docs & versioning", "LaTeX · Markdown · python-pptx · Git/GitHub"),
    ]
    cw2 = 3.6
    for i, (cat, tool) in enumerate(outils):
        col = i % 3; row = i // 3
        x = MX + col * (cw2 + 0.22); y = 2.4 + row * 1.85
        c = rrect(s, x, y, cw2, 1.65, fill=CARD, radius=0.08, line=HAIR, line_w=1.0)
        anim.append(c.shape_id)
        textbox(s, x + 0.3, y + 0.3, cw2 - 0.6, 0.5,
                [[(cat, {"font": FONT_H, "size": 16, "bold": True, "color": EMERALD})]])
        textbox(s, x + 0.3, y + 0.82, cw2 - 0.6, 0.7,
                [[(tool, {"font": FONT_M, "size": 13, "color": ONLIGHT})]], line_spacing=1.12)
    footer(s, 10, False)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 11 CONTRE-MESURES
    s = prs.slides.add_slide(blank); bg(s, PAPER)
    anim = []
    eyebrow(s, MX, 0.8, "— defense")
    anim.append(h_title(s, "Supprimer la cause, pas le symptome", dark=False, size=30).shape_id)
    cards = [
        ("Encrypt-then-MAC", "Verifier le MAC AVANT le padding : un chiffre falsifie est rejete avant tout dechiffrement. L'oracle disparait."),
        ("AEAD · AES-GCM", "Integrite par construction, plus de bourrage du tout. La norme depuis TLS 1.3."),
        ("Temps constant", "Erreurs indistinctes et verifications a temps fixe — sinon renait un oracle temporel (Lucky 13)."),
    ]
    cw2 = 3.6
    for i, (title, body) in enumerate(cards):
        x = MX + i * (cw2 + 0.22)
        c = rrect(s, x, 2.4, cw2, 3.2, fill=CARD, radius=0.07, line=HAIR, line_w=1.0)
        anim.append(c.shape_id)
        textbox(s, x + 0.3, 2.7, cw2 - 0.6, 0.5,
                [[(title, {"font": FONT_H, "size": 17, "bold": True, "color": ONLIGHT})]])
        textbox(s, x + 0.3, 3.35, cw2 - 0.6, 2.1,
                [[(body, {"size": 14, "color": ONLIGHTMUT})]], line_spacing=1.18)
    anim.append(textbox(s, MX, 5.85, 11.4, 0.6, [
        [("2011 BEAST", {"font": FONT_M, "size": 12.5, "bold": True, "color": EMERALD}),
         ("  ·  2013 Lucky Thirteen  ·  2014 POODLE  ·  ", {"font": FONT_M, "size": 12.5, "color": ONLIGHTMUT}),
         ("2018 TLS 1.3 supprime CBC", {"font": FONT_M, "size": 12.5, "bold": True, "color": ONLIGHT})],
    ]).shape_id)
    footer(s, 11, False)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 12 CONCLUSION
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    anim.append(textbox(s, 1.4, 2.1, 10.5, 2.2, [
        [("Chiffrer ne suffit pas :", {"font": FONT_H, "size": 40, "bold": True, "color": ONDARK})],
        [("il faut ", {"font": FONT_H, "size": 40, "bold": True, "color": ONDARK}),
         ("authentifier.", {"font": FONT_H, "size": 40, "bold": True, "color": EMERALD})],
    ], align=PP_ALIGN.CENTER, line_spacing=1.05).shape_id)
    anim.append(textbox(s, 2.4, 4.3, 8.5, 1.1, [
        [("Un seul bit de fuite dechiffre tout, sans la cle. La faille est ", {"size": 16, "color": ONDARKMUT}),
         ("structurelle", {"size": 16, "bold": True, "color": ONDARK}),
         (" — dans la composition mode + protocole, jamais dans AES. La reponse tient en un mot : AEAD.",
          {"size": 16, "color": ONDARKMUT})],
    ], align=PP_ALIGN.CENTER, line_spacing=1.2).shape_id)
    w1 = logo_chip(s, 5.25, 5.55, emsi, h=0.66)
    logo_chip(s, 5.25 + w1 + 0.15, 5.55, honoris, h=0.66)
    anim.append(textbox(s, 2.4, 6.45, 8.5, 0.4, [
        [("Merci de votre attention — Questions ?", {"font": FONT_M, "size": 12.5, "color": ONDARKMUT}),
         ("     Walid BENHACHIMI & Khalil AARABA", {"font": FONT_M, "size": 12.5, "color": ONDARK})],
    ], align=PP_ALIGN.CENTER).shape_id)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- notes orateur
    NOTES = [
        # 1 Hero
        "Bonjour. Nous sommes Walid Benhachimi et Khalil Aaraba, et nous vous "
        "presentons aujourd'hui notre projet de cryptanalyse, le sujet 15 : "
        "l'attaque par oracle de padding sur le mode CBC, communement appelee "
        "l'attaque de Vaudenay, du nom du chercheur Serge Vaudenay qui l'a publiee "
        "en 2002 lors de la conference Eurocrypt.\n\n"
        "Notre propos repose sur un constat souvent sous-estime. On suppose "
        "volontiers qu'un message chiffre est, de ce seul fait, un message "
        "protege. Nous nous proposons de montrer qu'il n'en est rien : dans des "
        "conditions parfaitement realistes, un adversaire peut dechiffrer un "
        "message AES-CBC dans son integralite, sans jamais connaitre la cle "
        "secrete, en ne recueillant qu'un seul bit d'information par requete.\n\n"
        "Au cours de cette presentation, nous expliquerons le mecanisme de cette "
        "attaque, nous en ferons la demonstration, nous en mesurerons le cout, et "
        "nous exposerons enfin les moyens de s'en premunir.",
        # 2 Plan
        "Permettez-nous d'abord de presenter le deroulement de notre expose, qui "
        "s'organise en deux parties.\n\n"
        "La premiere partie est consacree a la comprehension de la faille. Nous "
        "aborderons successivement la problematique, c'est-a-dire les raisons pour "
        "lesquelles le chiffrement ne suffit pas, puis deux rappels indispensables "
        "sur le mode CBC et le bourrage PKCS#7. Nous definirons ensuite la notion "
        "d'oracle de padding, avant d'exposer le principe mathematique de "
        "l'attaque.\n\n"
        "La seconde partie est consacree a sa demonstration et a sa defense. Nous "
        "deroulerons un exemple concret, octet par octet, suivi d'une demonstration "
        "en direct. Nous presenterons ensuite les resultats mesures, les outils "
        "mobilises pour la realisation du projet, et nous conclurons par les "
        "contre-mesures.\n\n"
        "L'objectif de cet expose est que vous saisissiez a la fois l'origine de la "
        "faille et la maniere dont on la corrige.",
        # 3 Problematique
        "Abordons la problematique, qui constitue le fondement de notre travail.\n\n"
        "Une intuition largement repandue, et pourtant trompeuse, consiste a "
        "considerer qu'un message chiffre est automatiquement securise. En realite, "
        "le chiffrement ne garantit qu'une seule propriete : la confidentialite, "
        "c'est-a-dire l'impossibilite de lire le message. Il ne garantit en "
        "revanche ni l'integrite, qui permet de detecter une modification, ni "
        "l'authenticite, qui garantit l'origine du message. Le tableau de droite "
        "l'illustre : sur les trois proprietes, une seule est effectivement "
        "assuree.\n\n"
        "C'est precisement de cette lacune que nait la vulnerabilite. Le mode CBC "
        "est malleable : un adversaire peut modifier le chiffre de maniere "
        "controlee. Et le destinataire, lorsqu'il recoit un message, verifie le "
        "bourrage et revele ainsi, par sa seule reaction, si celui-ci est valide. "
        "Autrement dit, il laisse fuir un bit d'information. Et ce seul bit, repete, "
        "se revelera suffisant.\n\n"
        "La question centrale de notre projet est donc la suivante : est-il "
        "possible de dechiffrer un message sans en connaitre la cle ? C'est ce que "
        "nous allons etablir.",
        # 4 Rappels
        "Avant d'exposer l'attaque elle-meme, deux rappels sont necessaires ; on "
        "peut les considerer comme les deux ingredients de la faille.\n\n"
        "A gauche, le mode CBC, pour Cipher Block Chaining, soit chainage de blocs. "
        "Son principe est le suivant : avant d'etre chiffre par AES, chaque bloc "
        "est combine, au moyen d'un XOR, avec le bloc chiffre precedent. La formule "
        "centrale le resume : le clair du bloc i est egal au dechiffrement AES du "
        "bloc chiffre i, combine par XOR avec le bloc chiffre precedent. La "
        "consequence est essentielle : modifier un octet du bloc chiffre precedent "
        "modifie exactement le meme octet du clair, et de maniere entierement "
        "previsible. C'est ce que l'on nomme la malleabilite de CBC, et c'est la "
        "notre levier.\n\n"
        "A droite, le bourrage PKCS#7. Puisque AES opere sur des blocs de taille "
        "fixe, le dernier bloc doit etre complete. La regle est simple : s'il "
        "manque p octets, on ajoute p octets valant tous la valeur p. Pour un octet "
        "manquant : 01 ; pour deux : 02 02 ; pour trois : 03 03 03. A la reception, "
        "le destinataire verifie la validite de ce bourrage. Retenons bien ce "
        "point : c'est precisement cette verification qui va trahir de "
        "l'information.",
        # 5 Oracle
        "Nous en venons au coeur du probleme : l'oracle de padding.\n\n"
        "Un oracle de padding designe tout systeme qui, par sa reaction, indique si "
        "le bourrage d'un message dechiffre est valide ou non. Dans l'exemple de "
        "gauche, il repond par un code 200 lorsque le bourrage est valide, et 403 "
        "dans le cas contraire. Le point determinant est le suivant : il ne revele "
        "jamais le clair, ni meme la cause de l'echec. Il ne fournit qu'un unique "
        "bit d'information par requete.\n\n"
        "Placons-nous a present du point de vue de l'adversaire. Il dispose du "
        "message chiffre complet — le vecteur d'initialisation et les blocs —, par "
        "exemple intercepte, ainsi que d'un acces a l'oracle. Il ignore en "
        "revanche, et c'est tout l'interet de la demonstration, la cle, le texte "
        "clair et la valeur intermediaire.\n\n"
        "Il importe enfin de souligner qu'un oracle ne se reduit pas a un code "
        "d'erreur explicite. Il s'agit de toute difference observable : un message "
        "d'erreur distinct, un code HTTP, une exception, une rupture de connexion, "
        "ou meme un ecart dans le temps de reponse. Le systeme n'a nul besoin de "
        "vouloir renseigner l'adversaire ; il suffit qu'il laisse fuir ce bit "
        "involontairement.",
        # 6 Principe
        "Venons-en au principe mathematique de l'attaque, qui en constitue la "
        "partie la plus technique.\n\n"
        "Introduisons la valeur intermediaire, notee I : il s'agit du dechiffrement "
        "AES du bloc chiffre C, avant le XOR final. Le point essentiel est que "
        "cette valeur I ne depend que du bloc C et de la cle ; elle ne depend "
        "nullement du bloc precedent.\n\n"
        "De la decoule le raisonnement de l'attaque. A la place du veritable bloc "
        "precedent, l'adversaire substitue un bloc qu'il forge lui-meme, note C "
        "prime. Le clair obtenu devient alors P prime, egal a I combine par XOR "
        "avec C prime. L'adversaire maitrisant entierement C prime, il recherche la "
        "valeur qui rend le bourrage valide.\n\n"
        "Concretement, pour le dernier octet, il teste les 256 valeurs possibles "
        "jusqu'a obtenir une reponse positive de l'oracle. Dans ce cas, c'est "
        "presque toujours parce que le dernier octet du clair vaut 01, soit le "
        "bourrage le plus court. Connaissant alors P prime, egal a 01, et C prime, "
        "qu'il a choisi, il en deduit l'octet de I par un simple XOR. Une fois I "
        "connu, le veritable clair se retrouve a l'aide du vrai bloc precedent — et "
        "ce, sans jamais recourir a la cle.",
        # 7 Exemple
        "Afin d'illustrer concretement ce mecanisme, voici un exemple "
        "reproductible, qui s'execute reellement dans notre projet.\n\n"
        "Le message clair est ATTACK AT DAWN, suivi de deux points d'exclamation. "
        "On distingue a gauche le vecteur d'initialisation et le premier bloc "
        "chiffre. Nous attaquons en premier lieu le dernier octet, en position "
        "quinze.\n\n"
        "Parmi toutes les valeurs testees, une seule valeur de C prime en position "
        "quinze est acceptee par l'oracle : la valeur d0. Nous en deduisons "
        "immediatement que I, en position quinze, est egal a d0 combine par XOR "
        "avec 01, soit d1. Le veritable clair s'obtient ensuite en combinant d1 "
        "avec l'octet correspondant du vrai bloc precedent, ce qui donne la valeur "
        "21 en hexadecimal, c'est-a-dire le caractere point d'exclamation. Un "
        "premier caractere est ainsi retrouve, sans la cle.\n\n"
        "La meme operation est ensuite reiteree pour l'octet precedent, puis le "
        "suivant, de la droite vers la gauche. A droite, la grille se complete "
        "progressivement, et au terme des seize positions, le message tout entier "
        "reapparait, integralement reconstruit sans la cle.",
        # 8 Demo
        "Passons a la demonstration, car nous avons tenu a rendre cette theorie "
        "pleinement visible.\n\n"
        "Nous avons developpe une interface web. L'utilisateur y saisit un message, "
        "lance l'attaque, et l'observe se derouler en direct dans le navigateur. La "
        "grille se remplit octet par octet, de la droite vers la gauche, "
        "conformement a ce que nous venons de decrire, tandis qu'un compteur "
        "affiche en temps reel le nombre d'appels adresses a l'oracle. La "
        "reconstruction du message se donne ainsi a voir directement.\n\n"
        "Il convient de preciser que la meme attaque s'applique egalement a un "
        "veritable serveur HTTP, que nous avons developpe avec Flask. Cela "
        "demontre que l'attaque est independante du transport : qu'il s'agisse "
        "d'une fonction en memoire ou d'un serveur sur le reseau, le principe "
        "demeure identique, ce qui correspond exactement a une situation reelle.\n\n"
        "[Si la demonstration est presentee en direct : la lancer a ce moment et "
        "commenter le remplissage de la grille ainsi que la progression du "
        "compteur.]",
        # 9 Resultats
        "Examinons a present les resultats, car une attaque se doit d'etre "
        "quantifiee.\n\n"
        "Le resultat principal figure a gauche : la recuperation d'un octet de "
        "clair necessite environ 128 appels a l'oracle. Ce nombre n'est pas "
        "fortuit : un octet pouvant prendre 256 valeurs, on en teste en moyenne la "
        "moitie, soit 128.\n\n"
        "A droite, nos mesures effectives, pour differentes tailles de message, se "
        "situent entre 118 et 138 appels par octet, ce qui correspond fidelement a "
        "la prediction theorique de 128.\n\n"
        "Deux conclusions s'imposent. En premier lieu, le cout croit de maniere "
        "lineaire avec la taille du message : un message deux fois plus long "
        "requiert deux fois plus d'appels, sans explosion de complexite. En second "
        "lieu, et c'est l'enseignement le plus notable, ce cout est totalement "
        "independant de la cle : qu'il s'agisse d'AES-128, 192 ou 256, le travail "
        "demeure identique. Cela confirme que la faille ne reside pas dans "
        "l'algorithme AES, mais dans la maniere de l'employer. L'ensemble est par "
        "ailleurs valide par une suite de 81 tests automatises.",
        # 10 Outils
        "Quelques mots sur les outils et technologies mobilises pour la realisation "
        "de ce projet.\n\n"
        "L'ensemble est ecrit en Python 3. Pour la primitive de chiffrement, nous "
        "nous appuyons sur la bibliotheque cryptography, mais uniquement comme une "
        "boite noire operant bloc par bloc : nous avons reconstruit nous-memes le "
        "mode CBC et le bourrage, afin de maitriser chaque etape.\n\n"
        "L'oracle expose sur le reseau est un serveur Flask, que nous interrogeons "
        "au moyen de la bibliotheque requests. La qualite du code est garantie par "
        "pytest, a travers nos 81 tests automatises.\n\n"
        "Les demonstrations reposent sur deux interfaces : l'une en ligne de "
        "commande, fondee sur la bibliotheque rich, l'autre sous la forme d'une "
        "interface web animee en temps reel, egalement avec Flask. Enfin, "
        "l'ensemble de la documentation — le rapport, la fiche de revision et cette "
        "presentation — a ete produit avec LaTeX, Markdown et python-pptx, le tout "
        "versionne sous Git et heberge sur GitHub.",
        # 11 Contre-mesures
        "Au-dela de l'attaque, l'essentiel reside dans les moyens de s'en premunir, "
        "qui sont aujourd'hui bien etablis. Nous en distinguons trois niveaux, du "
        "plus efficace au plus prudent.\n\n"
        "Le premier niveau est le schema Encrypt-then-MAC : un code "
        "d'authentification est calcule sur le chiffre, et verifie avant tout "
        "traitement du bourrage. Un message falsifie est ainsi rejete avant meme "
        "d'etre dechiffre, et l'oracle disparait.\n\n"
        "Le deuxieme niveau est le chiffrement authentifie, ou AEAD, dont AES-GCM "
        "constitue un exemple. L'integrite y est garantie par construction, et le "
        "bourrage disparait entierement. Il s'agit de la norme actuelle, adoptee "
        "par TLS 1.3.\n\n"
        "Le troisieme niveau, en dernier recours lorsque le mode CBC doit etre "
        "conserve, consiste a rendre les erreurs indiscernables et a proceder a des "
        "verifications a temps constant. A defaut, le seul temps de reponse "
        "recreerait un oracle, ainsi que l'a illustre l'attaque Lucky Thirteen en "
        "2013.\n\n"
        "La frise chronologique en bas de diapositive rappelle qu'il ne s'agit pas "
        "d'une preoccupation theorique : BEAST, Lucky Thirteen ou POODLE ont affecte "
        "des systemes reels, jusqu'au retrait definitif de CBC par TLS 1.3 en 2018.",
        # 12 Conclusion
        "En guise de conclusion, resumons l'enseignement central de ce projet.\n\n"
        "Nous avons etabli, preuve a l'appui, qu'un seul bit de fuite suffit a "
        "dechiffrer un message entier, sans connaissance de la cle. Nous avons par "
        "ailleurs insiste sur le caractere structurel de cette faille : elle ne "
        "provient pas d'AES, qui demeure robuste, mais de la maniere dont le mode "
        "operatoire et le protocole sont combines.\n\n"
        "L'enseignement tient en une phrase : chiffrer ne suffit pas. Le "
        "chiffrement n'assure que la confidentialite ; en l'absence d'integrite et "
        "d'authenticite, le destinataire devient lui-meme, a son insu, un "
        "instrument de dechiffrement. Il convient donc de toujours authentifier les "
        "donnees, et dans le bon ordre. La reponse appropriee, aujourd'hui, se "
        "resume en un terme : AEAD.\n\n"
        "Nous vous remercions de votre attention et nous tenons a votre disposition "
        "pour repondre a vos questions.",
    ]
    for sl, note in zip(prs.slides, NOTES):
        sl.notes_slide.notes_text_frame.text = note

    prs.save(OUT)
    try:
        os.remove(os.path.join(ASSETS, "_emsi_flat.png"))
    except OSError:
        pass
    return OUT


if __name__ == "__main__":
    path = build()
    print("ecrit:", path)
    prs = Presentation(path)
    print("slides:", len(prs.slides._sldIdLst))
