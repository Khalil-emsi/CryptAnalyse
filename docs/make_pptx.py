# -*- coding: utf-8 -*-
"""
Genere docs/presentation.pptx : support de soutenance PowerPoint anime.

Design : bleu encre (#0E1726) base, emeraude (#1FB47A) = "padding valide" /
octet recupere, corail (#EC6350) = "invalide" / l'attaque. Formes arrondies,
typo Corbel (ronde, moderne, livree avec Office). 10 slides pour deux
presentateurs.

Animations :
  - transition "fondu" sur chaque diapo ;
  - cascade d'entree (fade) sur les elements de contenu, declenchee au clic
    puis enchainee automatiquement (motion design, controle par le presentateur).

Dependances : python-pptx, Pillow (aplatissement logo). Aucun reseau requis.
Usage :  .venv/Scripts/python.exe docs/make_pptx.py
"""
from __future__ import annotations
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
OUT = os.path.join(HERE, "presentation.pptx")

# ----------------------------------------------------------------- palette
INK      = RGBColor(0x0E, 0x17, 0x26)   # fond sombre
INK_PANEL= RGBColor(0x16, 0x22, 0x38)   # carte sur fond sombre
PAPER    = RGBColor(0xF3, 0xF6, 0xFB)   # fond clair
CARD     = RGBColor(0xFF, 0xFF, 0xFF)
EMERALD  = RGBColor(0x1F, 0xB4, 0x7A)
EMER_SOFT= RGBColor(0x18, 0x3A, 0x30)   # pastille emeraude sur sombre
CORAL    = RGBColor(0xEC, 0x63, 0x50)
CORAL_SOFT=RGBColor(0x3A, 0x22, 0x20)
ONDARK   = RGBColor(0xE8, 0xEE, 0xF7)   # texte sur sombre
ONDARKMUT= RGBColor(0x8A, 0x97, 0xAB)
ONLIGHT  = RGBColor(0x11, 0x1B, 0x2E)
ONLIGHTMUT=RGBColor(0x5A, 0x67, 0x7B)
HAIR     = RGBColor(0xD7, 0xDE, 0xEA)
CODE_BG_D= RGBColor(0x0A, 0x13, 0x24)
CODE_BG_L= RGBColor(0x10, 0x1A, 0x2E)

FONT_H = "Corbel"
FONT_B = "Corbel"
FONT_M = "Consolas"

EMUIN = 914400
SW, SH = 13.333, 7.5

P_NS = "http://schemas.openxmlformats.org/drawingml/2006/presentation"


# --------------------------------------------------------------- helpers
def _set_fill(shape, rgb):
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb
    shape.line.fill.background()


def _no_shadow(shape):
    sp = shape._element.spPr
    # supprime l'ombre par defaut
    el = sp.find(qn('a:effectLst'))
    if el is None:
        el = etree.SubElement(sp, qn('a:effectLst'))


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
    """runs: list of paragraphs; each paragraph is list of (text, dict) runs."""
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
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(6), Inches(0.35))
    tf = tb.text_frame; tf.word_wrap = False
    tf.margin_left = 0; tf.margin_top = 0; tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = text
    r.font.name = FONT_B; r.font.size = Pt(12.5); r.font.bold = True
    r.font.color.rgb = color
    # petit tiret devant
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


# --------------------------------------------------------------- animations
def add_transition(slide, kind="fade", spd="med"):
    sld = slide._element
    tr = etree.SubElement(sld, qn('p:transition'))
    tr.set('spd', spd)
    etree.SubElement(tr, qn('p:' + kind))


def _effect_xml(cid, spid, node_type, delay, dur=420):
    """Un effet 'fade entree' pour une forme (spid)."""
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
    """Cascade d'entree : 1er effet au clic, suivants enchaines (afterEffect)."""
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
    node = etree.fromstring(timing.encode("utf-8"))
    slide._element.append(node)


# --------------------------------------------------------------- logos (flatten)
def flat_logo(src, dst):
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    bgw = Image.new("RGBA", im.size, (255, 255, 255, 255))
    bgw.alpha_composite(im)
    bgw.convert("RGB").save(dst, "PNG")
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

    MX = 0.9  # marge gauche

    # ---------------------------------------------------------- 01 HERO
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    eb = eyebrow(s, MX, 1.5, "— soutenance · cryptanalyse appliquee")
    anim.append(eb.shape_id)
    t = textbox(s, MX, 2.0, 11.2, 2.3, [
        [("Attaque par oracle de padding", {"font": FONT_H, "size": 46, "bold": True, "color": ONDARK})],
        [("sur CBC", {"font": FONT_H, "size": 46, "bold": True, "color": ONDARK}),
         ("  —  l'attaque de Vaudenay", {"font": FONT_H, "size": 46, "bold": True, "color": EMERALD})],
    ], line_spacing=1.02, space_after=2)
    anim.append(t.shape_id)
    sub = textbox(s, MX, 4.25, 10.5, 0.9, [
        [("Dechiffrer un message AES-CBC complet ", {"size": 17, "color": ONDARKMUT}),
         ("sans jamais connaitre la cle", {"size": 17, "bold": True, "color": ONDARK}),
         (", un octet a la fois.", {"size": 17, "color": ONDARKMUT})],
    ])
    anim.append(sub.shape_id)
    # auteurs + logos en bas
    au = textbox(s, MX, 6.05, 7, 0.4, [
        [("Walid BENHACHIMI", {"size": 15, "bold": True, "color": ONDARK}),
         ("   ·   ", {"size": 15, "color": ONDARKMUT}),
         ("Khalil AARABA", {"size": 15, "bold": True, "color": ONDARK})],
    ])
    anim.append(au.shape_id)
    w1 = logo_chip(s, 10.1, 5.95, emsi, h=0.66)
    logo_chip(s, 10.1 + w1 + 0.15, 5.95, honoris, h=0.66)
    footer(s, 1, True)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 02 RAPPELS
    s = prs.slides.add_slide(blank); bg(s, PAPER)
    anim = []
    eyebrow(s, MX, 0.8, "— les bases")
    h = textbox(s, MX, 1.15, 11, 0.9,
                [[("CBC + PKCS#7, en deux idees", {"font": FONT_H, "size": 32, "bold": True, "color": ONLIGHT})]])
    anim.append(h.shape_id)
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
    footer(s, 2, False)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 03 ORACLE (dark)
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    eyebrow(s, MX, 0.8, "— la faille")
    h = textbox(s, MX, 1.15, 11, 0.9,
                [[("L'oracle de padding", {"font": FONT_H, "size": 32, "bold": True, "color": ONDARK})]])
    anim.append(h.shape_id)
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
    footer(s, 3, True)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 04 PRINCIPE (light)
    s = prs.slides.add_slide(blank); bg(s, PAPER)
    anim = []
    eyebrow(s, MX, 0.8, "— le principe")
    h = textbox(s, MX, 1.15, 11, 0.9,
                [[("Recuperer la valeur intermediaire", {"font": FONT_H, "size": 30, "bold": True, "color": ONLIGHT})]])
    anim.append(h.shape_id)
    t = textbox(s, MX, 2.3, 6.1, 2.2, [
        [("I = D\u2096(C)", {"font": FONT_M, "size": 16, "bold": True, "color": ONLIGHT}),
         (" ne depend QUE de C, pas du bloc precedent.", {"size": 15.5, "color": ONLIGHTMUT})],
        [("On falsifie le bloc precedent C' : le clair devient",
          {"size": 15.5, "color": ONLIGHTMUT})],
        [("P' = I XOR C'", {"font": FONT_M, "size": 16, "bold": True, "color": ONLIGHT})],
        [("On cherche C' qui rend le bourrage valide, et on en deduit I.",
          {"size": 15.5, "color": ONLIGHTMUT})],
    ], line_spacing=1.2, space_after=10)
    anim.append(t.shape_id)
    cb = codeblock(s, MX, 4.75, 6.1, 1.4, [
        [("cherche C'[15] | padding valide", ONDARK)],
        [("=> P'[15] = ", ONDARK), ("0x01", RGBColor(0xF2,0xB8,0x6B)),
         ("  =>  I[15] = C'[15] XOR ", ONDARK), ("0x01", RGBColor(0xF2,0xB8,0x6B))],
    ], dark=False, size=12.5)
    anim.append(cb.shape_id)
    # schema droite
    card = rrect(s, 7.6, 2.5, 4.85, 3.4, fill=CARD, radius=0.07, line=HAIR, line_w=1.0)
    anim.append(card.shape_id)
    textbox(s, 7.9, 2.85, 4.3, 0.5,
            [[("C' (falsifie)   XOR   I = D\u2096(C)",
               {"font": FONT_M, "size": 13.5, "color": ONLIGHTMUT})]], align=PP_ALIGN.CENTER)
    textbox(s, 7.9, 3.7, 4.3, 0.6,
            [[("P' = I XOR C'", {"font": FONT_M, "size": 16, "bold": True, "color": ONLIGHT})]],
            align=PP_ALIGN.CENTER)
    chip(s, 9.35, 4.55, 1.35, 0.5, RGBColor(0xDF,0xF4,0xEA), "● padding valide ?", EMERALD, size=12)
    footer(s, 4, False)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 05 EXEMPLE (dark) grille animee
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    eyebrow(s, MX, 0.8, "— exemple reel · reproductible")
    h = textbox(s, MX, 1.15, 11, 0.9,
                [[("Un octet, pas a pas", {"font": FONT_H, "size": 32, "bold": True, "color": ONDARK})]])
    anim.append(h.shape_id)
    cb = codeblock(s, MX, 2.5, 5.5, 3.1, [
        [('Message = ', ONDARK), ('"ATTACK AT DAWN!!"', EMERALD)],
        [('IV  = 0f1e2d3c … c3d2e1f0', ONDARK)],
        [('C\u2081  = 1ab7c9bf … bbfe93f9', ONDARKMUT)],
        [('', ONDARK)],
        [("C'[15] accepte par l'oracle -> ", ONDARK), ('d0', RGBColor(0xF2,0xB8,0x6B))],
        [('I\u2081[15] = d0 XOR 01 = ', ONDARK), ('d1', EMERALD)],
        [("P\u2081[15] = d1 XOR f0 = 21 = '!'", ONDARK)],
    ], dark=True, size=12.5)
    anim.append(cb.shape_id)
    # grille 16 octets : spelling "ATTACK AT DAWN!!"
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
        r.font.name = FONT_M; r.font.size = Pt(15); r.font.bold = True
        r.font.color.rgb = EMERALD
        p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run(); r2.text = msg[i] if msg[i] != " " else "·"
        r2.font.name = FONT_M; r2.font.size = Pt(11); r2.font.color.rgb = ONDARKMUT
        cells.append(cell.shape_id)
    cap = textbox(s, MX, 5.95, 11, 0.6, [
        [("16 positions plus tard : ", {"size": 15, "color": ONDARKMUT}),
         ("« ATTACK AT DAWN!! »", {"size": 15, "bold": True, "color": EMERALD}),
         ("  — sans la cle.", {"size": 15, "color": ONDARKMUT})],
    ])
    # animation : titre, code, puis cascade des 16 cellules, puis legende
    add_transition(s)
    add_cascade(s, anim + cells + [cap.shape_id], gap=90)

    # ---------------------------------------------------------- 06 DEMO (light)
    s = prs.slides.add_slide(blank); bg(s, PAPER)
    anim = []
    eyebrow(s, MX, 0.8, "— la demo")
    h = textbox(s, MX, 1.15, 11, 0.9,
                [[("Reproductible en une commande", {"font": FONT_H, "size": 30, "bold": True, "color": ONLIGHT})]])
    anim.append(h.shape_id)
    cb = codeblock(s, MX, 2.35, 11.3, 1.0, [
        [('python demo/demo_cli.py --mode local --message "Message secret EMSI"', ONDARK)],
    ], dark=False, size=14)
    anim.append(cb.shape_id)
    cb2 = codeblock(s, MX, 3.6, 11.3, 2.25, [
        [("Clair reconstruit : ", ONDARKMUT), ("Message secret EMSI", EMERALD)],
        [("Identique au secret original : ", ONDARKMUT), ("OUI", EMERALD)],
        [("Appels a l'oracle : 4118  (~217 / octet)", ONDARK)],
        [("Temps total : 0.25 s", ONDARK)],
        [("Fonctionne a l'identique via l'oracle HTTP (Flask) : independant du transport.", ONDARKMUT)],
    ], dark=False, size=13)
    anim.append(cb2.shape_id)
    footer(s, 6, False)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 07 RESULTATS (dark)
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    eyebrow(s, MX, 0.8, "— resultats")
    h = textbox(s, MX, 1.15, 11.4, 0.9,
                [[("Un cout lineaire, independant de la cle", {"font": FONT_H, "size": 30, "bold": True, "color": ONDARK})]])
    anim.append(h.shape_id)
    stat = textbox(s, MX, 2.4, 4.2, 1.8, [
        [("~128", {"font": FONT_H, "size": 72, "bold": True, "color": EMERALD})],
    ])
    anim.append(stat.shape_id)
    lab = textbox(s, MX, 3.85, 4.2, 1.2, [
        [("appels a l'oracle par octet de clair", {"size": 15, "color": ONDARKMUT})],
        [("81 tests verts · attaque sans la cle", {"font": FONT_M, "size": 12.5, "color": ONDARKMUT})],
    ], space_after=6)
    anim.append(lab.shape_id)
    # barres mesurees
    data = [("16 octets", 123.9, "124"), ("48 octets", 118.1, "118"), ("100 octets", 138.2, "138")]
    bx, by, bw = 5.7, 2.65, 6.6
    bars = []
    for i, (lbl, val, txt) in enumerate(data):
        y = by + i * 1.0
        textbox(s, bx, y, 3, 0.35, [[(lbl, {"size": 12.5, "color": ONDARKMUT})]])
        textbox(s, bx, y, bw, 0.35, [[(txt + " / octet", {"font": FONT_M, "size": 12.5, "color": ONDARK})]],
                align=PP_ALIGN.RIGHT)
        rrect(s, bx, y + 0.4, bw, 0.22, fill=INK_PANEL, radius=0.5)
        frac = (val - 100) / (140 - 100)  # mise a l'echelle visuelle 100..140
        frac = max(0.12, min(1.0, frac))
        bar = rrect(s, bx, y + 0.4, bw * frac, 0.22, fill=EMERALD, radius=0.5)
        bars.append(bar.shape_id)
    cap = textbox(s, bx, by + 3.15, bw, 0.6,
                  [[("Mesure 118–138 pour une theorie de ~128. Le cout croit avec la taille du chiffre, jamais avec la cle.",
                     {"size": 13, "color": ONDARKMUT})]], line_spacing=1.1)
    anim.append(cap.shape_id)
    footer(s, 7, True)
    add_transition(s); add_cascade(s, anim + bars, gap=120)

    # ---------------------------------------------------------- 08 CONTRE-MESURES (light)
    s = prs.slides.add_slide(blank); bg(s, PAPER)
    anim = []
    eyebrow(s, MX, 0.8, "— defense")
    h = textbox(s, MX, 1.15, 11.4, 0.9,
                [[("Supprimer la cause, pas le symptome", {"font": FONT_H, "size": 30, "bold": True, "color": ONLIGHT})]])
    anim.append(h.shape_id)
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
    tl = textbox(s, MX, 5.85, 11.4, 0.6, [
        [("2011 BEAST", {"font": FONT_M, "size": 12.5, "bold": True, "color": EMERALD}),
         ("  ·  2013 Lucky Thirteen  ·  2014 POODLE  ·  ", {"font": FONT_M, "size": 12.5, "color": ONLIGHTMUT}),
         ("2018 TLS 1.3 supprime CBC", {"font": FONT_M, "size": 12.5, "bold": True, "color": ONLIGHT})],
    ])
    anim.append(tl.shape_id)
    footer(s, 8, False)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- 09 CONCLUSION (dark)
    s = prs.slides.add_slide(blank); bg(s, INK)
    anim = []
    t = textbox(s, 1.4, 2.1, 10.5, 2.2, [
        [("Chiffrer ne suffit pas :", {"font": FONT_H, "size": 40, "bold": True, "color": ONDARK})],
        [("il faut ", {"font": FONT_H, "size": 40, "bold": True, "color": ONDARK}),
         ("authentifier.", {"font": FONT_H, "size": 40, "bold": True, "color": EMERALD})],
    ], align=PP_ALIGN.CENTER, line_spacing=1.05)
    anim.append(t.shape_id)
    sub = textbox(s, 2.4, 4.3, 8.5, 1.1, [
        [("Un seul bit de fuite dechiffre tout, sans la cle. La faille est ", {"size": 16, "color": ONDARKMUT}),
         ("structurelle", {"size": 16, "bold": True, "color": ONDARK}),
         (" — dans la composition mode + protocole, jamais dans AES. La reponse tient en un mot : AEAD.",
          {"size": 16, "color": ONDARKMUT})],
    ], align=PP_ALIGN.CENTER, line_spacing=1.2)
    anim.append(sub.shape_id)
    # logos + merci
    w1 = logo_chip(s, 5.25, 5.55, emsi, h=0.66)
    logo_chip(s, 5.25 + w1 + 0.15, 5.55, honoris, h=0.66)
    m = textbox(s, 2.4, 6.45, 8.5, 0.4, [
        [("Merci de votre attention — Questions ?", {"font": FONT_M, "size": 12.5, "color": ONDARKMUT}),
         ("     Walid BENHACHIMI & Khalil AARABA", {"font": FONT_M, "size": 12.5, "color": ONDARK})],
    ], align=PP_ALIGN.CENTER)
    anim.append(m.shape_id)
    add_transition(s); add_cascade(s, anim)

    # ---------------------------------------------------------- notes orateur
    NOTES = [
        # 1 — Hero
        "Bonjour. Nous sommes Walid Benhachimi et Khalil Aaraba, et nous "
        "presentons l'attaque par oracle de padding sur CBC, publiee par Serge "
        "Vaudenay en 2002. L'idee choc : on va dechiffrer un message AES-CBC "
        "complet SANS connaitre la cle, simplement en posant au serveur une "
        "question qui ne rapporte qu'un seul bit a la fois. On commence par les "
        "rappels, puis la faille, la demonstration, les resultats et enfin les "
        "contre-mesures.",
        # 2 — Rappels
        "Deux rappels suffisent. A gauche, CBC : chaque bloc est combine par XOR "
        "avec le bloc chiffre precedent. Consequence : si je modifie un octet du "
        "bloc precedent, je modifie le MEME octet du clair de facon previsible. "
        "C'est la malleabilite. A droite, PKCS#7 : on complete le dernier bloc "
        "par p octets valant tous p. A la reception, le serveur verifie ce "
        "bourrage, et c'est exactement cette verification qui va fuir.",
        # 3 — Oracle
        "Qu'est-ce qu'un oracle de padding ? Un systeme qui, par sa reaction, "
        "nous dit si le bourrage est valide ou non : ici un code 200 contre 403. "
        "Il ne revele jamais le clair ni la cause de l'echec : un seul bit. "
        "L'attaquant possede le chiffre et l'acces a l'oracle ; il ignore la cle, "
        "le clair et la valeur intermediaire. A retenir : un oracle, c'est TOUTE "
        "difference observable, y compris le temps de reponse.",
        # 4 — Principe
        "Le cœur de l'attaque. On note I egal D_k de C, la valeur intermediaire. "
        "Point essentiel : I ne depend QUE du bloc C, pas du bloc precedent. "
        "Donc si on falsifie le bloc precedent C', le clair devient P' egal I XOR "
        "C'. On cherche le C' qui rend le bourrage valide : quand P' se termine "
        "par 0x01, on en deduit immediatement l'octet de I. On a extrait de "
        "l'information sur le dechiffrement sans toucher a la cle.",
        # 5 — Exemple
        "Un exemple reel et reproductible de notre code. Le message est ATTACK "
        "AT DAWN. On vise le dernier octet : une seule valeur de C' prime quinze "
        "est acceptee, d0. On en deduit I de quinze egal d0 XOR 01 egal d1, puis "
        "le clair d1 XOR f0 egal le point d'exclamation. On repete 16 fois, de "
        "droite a gauche : la grille se remplit et le message entier reapparait, "
        "sans la cle. C'est la meme mecanique bloc apres bloc.",
        # 6 — Demo
        "La demonstration tient en une commande. Le clair se reconstruit octet "
        "par octet a l'ecran, et on verifie qu'il est identique au secret "
        "original. On affiche aussi le nombre d'appels a l'oracle. Point "
        "important : la meme attaque fonctionne a l'identique contre un vrai "
        "serveur HTTP Flask : l'attaque est independante du transport, exactement "
        "comme dans un cas reel.",
        # 7 — Resultats
        "Les mesures confirment la theorie. Le cout est d'environ 128 appels a "
        "l'oracle par octet de clair — c'est la moyenne d'un brute-force sur 256 "
        "valeurs. En pratique on mesure entre 118 et 138. Le cout croit "
        "lineairement avec la taille du message, et surtout il est TOTALEMENT "
        "independant de la cle : AES-128, 192 ou 256, meme cout. La faille est "
        "structurelle, pas dans AES. Le tout valide par 81 tests.",
        # 8 — Contre-mesures
        "Comment se defendre ? Du plus fort au plus defensif. Un : Encrypt-then-"
        "MAC — on verifie le MAC AVANT le padding, donc un chiffre falsifie est "
        "rejete avant tout dechiffrement : l'oracle disparait. Deux : AEAD, comme "
        "AES-GCM — integrite par construction, plus de bourrage du tout ; c'est "
        "la norme depuis TLS 1.3. Trois, en dernier recours : erreurs indistinctes "
        "et temps constant, sinon renait l'oracle temporel de Lucky Thirteen.",
        # 9 — Conclusion
        "Pour conclure : un seul bit de fuite suffit a tout dechiffrer, sans la "
        "cle. La faille est structurelle — elle est dans la composition mode plus "
        "protocole, jamais dans AES. Chiffrer n'assure que la confidentialite ; "
        "sans integrite et authenticite, le destinataire devient lui-meme un "
        "outil de dechiffrement. La bonne reponse tient en un mot : AEAD. Merci "
        "de votre attention, nous sommes prets pour vos questions.",
    ]
    for sl, note in zip(prs.slides, NOTES):
        sl.notes_slide.notes_text_frame.text = note

    prs.save(OUT)
    # nettoyage logo aplati temporaire
    try:
        os.remove(os.path.join(ASSETS, "_emsi_flat.png"))
    except OSError:
        pass
    return OUT


if __name__ == "__main__":
    path = build()
    print("ecrit:", path)
    # verification : re-ouverture (XML bien forme + schema de base)
    prs = Presentation(path)
    print("slides:", len(prs.slides.__iter__.__self__._sldIdLst))
