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
        "Bonjour a toutes et a tous. Nous sommes Walid Benhachimi et Khalil "
        "Aaraba, et nous allons vous presenter notre projet de cryptanalyse, le "
        "sujet 15 : l'attaque par oracle de padding sur le mode CBC, aussi appelee "
        "l'attaque de Vaudenay, du nom du chercheur Serge Vaudenay qui l'a publiee "
        "en 2002, lors de la conference Eurocrypt.\n\n"
        "L'idee de depart va peut-etre vous surprendre. On a tendance a penser "
        "qu'un message chiffre est un message protege. Nous allons montrer le "
        "contraire : dans certaines conditions tres realistes, un attaquant peut "
        "dechiffrer un message AES-CBC entierement, du premier au dernier "
        "caractere, SANS jamais connaitre la cle secrete. Et pour cela, il lui "
        "suffit de recolter un seul bit d'information a chaque requete.\n\n"
        "Pendant cette presentation, nous allons vous expliquer comment c'est "
        "possible, vous le montrer en direct, le mesurer, et surtout vous dire "
        "comment s'en proteger. C'est parti.",
        # 2 Plan
        "Voici comment nous allons proceder. Notre presentation se divise en deux "
        "grandes parties.\n\n"
        "Dans la premiere partie, nous allons comprendre la faille. Nous "
        "commencerons par la problematique : pourquoi chiffrer ne suffit pas. "
        "Ensuite, deux rappels indispensables : le mode CBC et le bourrage PKCS#7. "
        "Puis nous definirons ce qu'est un oracle de padding, et enfin nous "
        "expliquerons le principe mathematique de l'attaque.\n\n"
        "Dans la seconde partie, nous allons la demontrer et la defendre. Nous "
        "deroulerons un exemple concret octet par octet, puis une demonstration en "
        "direct. Nous presenterons ensuite les resultats que nous avons mesures, "
        "les outils que nous avons utilises pour construire le projet, et nous "
        "terminerons par les contre-mesures et la conclusion.\n\n"
        "L'objectif, au bout de ces douze minutes : que vous repartiez en "
        "comprenant pourquoi la faille existe, et comment on la corrige.",
        # 3 Problematique
        "Commencons par la problematique, car c'est elle qui donne tout son sens "
        "au projet.\n\n"
        "Il existe une intuition tres repandue, et tres dangereuse : croire que, "
        "parce qu'un message est chiffre, il est automatiquement en securite. En "
        "realite, le chiffrement ne garantit qu'une seule chose : la "
        "confidentialite. C'est-a-dire qu'on ne peut pas LIRE le message. Mais il "
        "ne garantit ni l'integrite — detecter qu'un message a ete modifie —, ni "
        "l'authenticite — etre sur de son origine. Regardez le tableau a droite : "
        "une seule des trois proprietes est couverte.\n\n"
        "Et c'est la que tout bascule. Le mode CBC est malleable : on peut modifier "
        "le chiffre de maniere controlee. Et le destinataire, quand il recoit un "
        "message, verifie le bourrage et trahit, par sa simple reaction, si ce "
        "bourrage est valide ou non. Autrement dit, il laisse fuir un bit. Et un "
        "seul bit, repete, va suffire.\n\n"
        "La question centrale de notre projet est donc : peut-on dechiffrer un "
        "message sans connaitre la cle ? La reponse, que nous allons prouver, est "
        "oui.",
        # 4 Rappels
        "Avant d'attaquer, deux rappels indispensables. Prenez-les comme les deux "
        "ingredients de la faille.\n\n"
        "A gauche, le mode CBC, pour Cipher Block Chaining, c'est-a-dire "
        "chainage de blocs. Le principe : avant d'etre chiffre par AES, chaque bloc "
        "est combine, par un XOR, avec le bloc chiffre precedent. La formule au "
        "milieu le resume : le clair du bloc i egale le dechiffrement AES du bloc "
        "chiffre i, XOR le bloc chiffre precedent. Retenez surtout la consequence : "
        "si je modifie un octet du bloc chiffre precedent, je modifie exactement le "
        "meme octet du clair, et de facon totalement previsible. C'est ce qu'on "
        "appelle la malleabilite de CBC, et c'est notre levier.\n\n"
        "A droite, le bourrage PKCS#7. Comme AES travaille sur des blocs de taille "
        "fixe, il faut completer le dernier bloc. La regle est simple : s'il manque "
        "p octets, on ajoute p octets valant tous la valeur p. Un octet manquant : "
        "01. Deux : 02 02. Trois : 03 03 03. Et a la reception, le destinataire "
        "verifie que ce bourrage est correct. Gardez bien cette idee en tete : "
        "c'est precisement cette verification qui va fuir.",
        # 5 Oracle
        "Nous arrivons au coeur du probleme : l'oracle de padding.\n\n"
        "Un oracle de padding, c'est tout simplement un systeme qui, par sa "
        "reaction, nous dit si le bourrage d'un message dechiffre est valide ou "
        "non. Dans l'exemple a gauche, il repond 200 quand le bourrage est valide, "
        "et 403 quand il ne l'est pas. Point crucial : il ne nous revele jamais le "
        "clair, ni meme la raison de l'echec. Il nous donne un seul bit "
        "d'information par requete. Valide, ou pas valide.\n\n"
        "A droite, remettons-nous dans la peau de l'attaquant. Ce qu'il possede : "
        "le message chiffre complet — le vecteur d'initialisation et les blocs — "
        "qu'il a par exemple intercepte, et un acces a l'oracle. Ce qu'il ignore, "
        "et c'est tout l'interet : la cle, le texte clair, et la fameuse valeur "
        "intermediaire.\n\n"
        "Et surtout, retenez ceci : un oracle, ce n'est pas forcement un code "
        "d'erreur affiche. C'est TOUTE difference observable. Un message d'erreur "
        "different, un code HTTP, une exception, une connexion coupee, ou meme un "
        "temps de reponse different. Le serveur n'a pas besoin de VOULOIR nous "
        "renseigner : il suffit qu'il laisse fuir ce bit sans le vouloir.",
        # 6 Principe
        "Voici maintenant le principe mathematique. C'est la partie la plus "
        "technique, alors prenons-la calmement.\n\n"
        "On introduit la valeur intermediaire, qu'on note I : c'est le "
        "dechiffrement AES du bloc chiffre C, AVANT le XOR final. Le point "
        "essentiel, c'est que cette valeur I ne depend QUE du bloc C et de la cle. "
        "Elle ne depend PAS du bloc precedent.\n\n"
        "Du coup, voici l'astuce. A la place du vrai bloc precedent, l'attaquant "
        "met un bloc qu'il fabrique lui-meme, qu'on appelle C prime. Le clair "
        "obtenu devient alors P prime egale I XOR C prime. L'attaquant controle C "
        "prime entierement, et il cherche la valeur qui rend le bourrage valide.\n\n"
        "Concretement, pour le dernier octet : il essaie les 256 valeurs possibles "
        "jusqu'a ce que l'oracle reponde valide. Quand c'est le cas, c'est "
        "quasiment toujours parce que le dernier octet du clair vaut 01, le "
        "bourrage le plus court. Il connait donc P prime egale 01, il connait C "
        "prime qu'il a choisi, donc il en deduit l'octet de I par un simple XOR. Et "
        "une fois I connu, le vrai clair se recupere avec le vrai bloc precedent. "
        "Le tout, encore une fois, sans jamais toucher a la cle.",
        # 7 Exemple
        "Rien de tel qu'un exemple concret et reproductible pour fixer les idees. "
        "Et celui-ci tourne reellement dans notre projet.\n\n"
        "Le message clair est : ATTACK AT DAWN, avec deux points d'exclamation. On "
        "voit a gauche le vecteur d'initialisation et le premier bloc chiffre. On "
        "attaque d'abord le tout dernier octet, a la position quinze.\n\n"
        "On essaie les valeurs, et une seule valeur de C prime a la position "
        "quinze est acceptee par l'oracle : la valeur d0. On en deduit "
        "immediatement : I a la position quinze egale d0 XOR 01, c'est-a-dire d1. "
        "Puis le vrai clair : d1 XOR l'octet correspondant du vrai bloc precedent, "
        "ce qui donne 21 en hexadecimal, soit le caractere point d'exclamation. On "
        "vient de retrouver un caractere sans la cle.\n\n"
        "Ensuite, on recommence exactement la meme manoeuvre pour l'octet "
        "precedent, puis le precedent, de la droite vers la gauche. A droite, la "
        "grille se remplit case par case, et au bout de seize positions, le message "
        "entier reapparait. Entierement reconstruit, sans jamais avoir eu la cle.",
        # 8 Demo
        "Place a la demonstration, car toute cette theorie, nous l'avons rendue "
        "visible.\n\n"
        "Nous avons construit une interface web. On y tape un message de notre "
        "choix, on lance l'attaque, et on la voit se derouler EN DIRECT dans le "
        "navigateur. La grille se remplit octet par octet, de la droite vers la "
        "gauche, exactement comme sur la diapo precedente, et un compteur affiche "
        "en temps reel le nombre d'appels envoyes a l'oracle. C'est tres parlant : "
        "on voit litteralement le message se reconstruire sous nos yeux.\n\n"
        "Et point important : la meme attaque fonctionne aussi contre un vrai "
        "serveur HTTP, que nous avons ecrit avec Flask. Cela prouve que l'attaque "
        "est independante du transport : qu'on interroge une fonction en memoire ou "
        "un vrai serveur sur le reseau, le principe est identique. C'est exactement "
        "la situation d'un cas reel.\n\n"
        "[Si la demo tourne en direct : lancer ici et commenter la grille qui se "
        "remplit et le compteur qui grimpe.]",
        # 9 Resultats
        "Parlons maintenant chiffres, car une attaque, ca se mesure.\n\n"
        "Le resultat principal est affiche en grand a gauche : il faut environ 128 "
        "appels a l'oracle pour recuperer un octet de clair. Ce nombre n'est pas un "
        "hasard : pour deviner un octet, il y a 256 valeurs possibles, et en "
        "moyenne on en teste la moitie, donc 128.\n\n"
        "A droite, nos mesures reelles pour differentes tailles de message : on "
        "tourne autour de 118 a 138 appels par octet, ce qui colle parfaitement a "
        "la prediction theorique de 128.\n\n"
        "Deux conclusions a retenir. Premierement, le cout croit de maniere "
        "LINEAIRE avec la taille du message : deux fois plus long, deux fois plus "
        "d'appels, rien d'explosif. Deuxiemement, et c'est le plus frappant, le "
        "cout est TOTALEMENT independant de la cle : que l'on utilise AES-128, "
        "AES-192 ou AES-256, c'est exactement le meme travail. Cela prouve que la "
        "faille n'est pas dans l'algorithme AES lui-meme, mais dans la facon de "
        "l'utiliser. Et tout cela est verifie par une suite de 81 tests "
        "automatises.",
        # 10 Outils
        "Un mot sur les outils et technologies que nous avons utilises pour "
        "realiser ce projet.\n\n"
        "Tout est ecrit en Python 3. Pour la brique de chiffrement, nous nous "
        "appuyons sur la bibliotheque cryptography, mais uniquement comme une boite "
        "noire bloc par bloc : nous avons reconstruit nous-memes le mode CBC et le "
        "bourrage, pour bien maitriser chaque etape.\n\n"
        "L'oracle expose en reseau est un serveur Flask, que nous interrogeons avec "
        "la bibliotheque requests. La qualite du code est garantie par pytest, avec "
        "nos 81 tests automatises.\n\n"
        "Pour les demonstrations, nous avons deux interfaces : une en ligne de "
        "commande, basee sur la bibliotheque rich, et une interface web animee en "
        "temps reel, toujours avec Flask. Enfin, pour toute la documentation du "
        "projet — le rapport, la fiche de revision, cette presentation — nous avons "
        "utilise LaTeX, Markdown et python-pptx, et l'ensemble est versionne sous "
        "Git et heberge sur GitHub.",
        # 11 Contre-mesures
        "Une attaque, c'est bien, mais le plus important, c'est de savoir s'en "
        "proteger. Et la bonne nouvelle, c'est qu'on sait tres bien le faire. "
        "Voici trois niveaux de defense, du plus efficace au plus prudent.\n\n"
        "Premier niveau, Encrypt-then-MAC : on calcule un code d'authentification "
        "sur le chiffre, et on le verifie AVANT de toucher au bourrage. Resultat : "
        "un message falsifie est rejete tout de suite, avant meme d'etre "
        "dechiffre. L'oracle disparait purement et simplement.\n\n"
        "Deuxieme niveau, le chiffrement authentifie, ou AEAD, par exemple AES-GCM. "
        "Ici l'integrite est garantie par construction, et il n'y a carrement plus "
        "de bourrage du tout. C'est la norme moderne, celle adoptee par TLS 1.3.\n\n"
        "Troisieme niveau, en dernier recours si on doit garder du CBC : rendre les "
        "erreurs indiscernables et verifier a temps constant. Car sinon, meme en "
        "cachant les messages d'erreur, le simple temps de reponse recree un "
        "oracle — c'est exactement ce qui s'est passe avec l'attaque Lucky Thirteen "
        "en 2013.\n\n"
        "La frise en bas rappelle que ce n'est pas qu'une histoire ancienne : "
        "BEAST, Lucky Thirteen, POODLE... ces attaques ont frappe le vrai monde, "
        "jusqu'a ce que TLS 1.3 retire definitivement CBC en 2018.",
        # 12 Conclusion
        "Pour conclure, resumons le message essentiel de ce projet.\n\n"
        "Nous avons montre, preuve a l'appui, qu'un seul bit de fuite suffit a "
        "dechiffrer un message entier, sans jamais connaitre la cle. Et nous avons "
        "insiste sur un point : cette faille est STRUCTURELLE. Elle ne vient pas "
        "d'AES, qui reste solide, mais de la facon dont on combine le mode "
        "operatoire et le protocole autour.\n\n"
        "La lecon est simple et tient en une phrase : chiffrer ne suffit pas. Le "
        "chiffrement n'assure que la confidentialite ; sans integrite ni "
        "authenticite, le destinataire lui-meme se transforme, malgre lui, en outil "
        "de dechiffrement pour l'attaquant. Il faut donc toujours authentifier les "
        "donnees, et dans le bon ordre. Et la bonne reponse, aujourd'hui, tient en "
        "un mot : AEAD.\n\n"
        "Nous vous remercions de votre attention, et nous sommes a present prets a "
        "repondre a vos questions.",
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
