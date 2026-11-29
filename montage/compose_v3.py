"""Univers 25 — v3 : montage « réflexion » (9:16).

Coupe les vraies vidéos (vidéo B = l'homme qui raconte l'Univers 25,
vidéo A = les deux mères chinoises) avec leur son, et les entrecoupe
de la narration ElevenLabs, d'images IA animées (Ken Burns + clips Kling),
de typographie animée et d'effets (glitch, secousses, flash, grain, VHS).

Usage : python3 montage/compose_v3.py [stills t1 t2 ...]
"""
import json, math, os, random, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "media"); OUT = os.path.join(ROOT, "export")
CACHE = os.path.join(OUT, "_v3cache")
W, H, FPS = 1080, 1920, 30
BG = (8, 8, 10); FG = (245, 245, 245); RED = (235, 50, 62); GOLD = (246, 192, 58)
GREY = (150, 150, 158); BLUE = (120, 160, 220)
SRC = {"A": os.path.join(M, "videos/video_A.mp4"), "B": os.path.join(M, "videos/video_B.mp4"),
       "N": os.path.join(M, "audio/narration_v3_A.mp3"), "H": os.path.join(M, "audio/accroche.mp3"),
       "Q": os.path.join(M, "audio/question.mp3"), "M": os.path.join(M, "audio/message_hommes.mp3")}
CREDIT = {"A": "Extrait : @filtremedia (TikTok)", "B": "Extrait : @sabri.manoubi (TikTok)"}
FD = "/usr/share/fonts/opentype/inter/"
_fc = {}
def font(w, s):
    s = max(8, int(s) // 2 * 2)
    if (w, s) not in _fc: _fc[(w, s)] = ImageFont.truetype(FD + f"Inter-{w}.otf", s)
    return _fc[(w, s)]
def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def eob(t):  # ease-out-back (pop)
    t = max(0.0, min(1.0, t)); c = 1.7; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

# ------------------------------------------------------------------ words
def load_words():
    out = {}
    for k, p in [("B", "videos/transcript_B.json"), ("A", "videos/transcript_A.json")]:
        d = json.load(open(os.path.join(M, p)))
        out[k] = [(w["w"].strip(), w["s"], w["e"]) for s in d["segments"] for w in s["words"]]
    d = json.load(open(os.path.join(M, "audio/narration_v3_A_mots.json")))
    nw = [(w["w"].strip(), w["s"], w["e"]) for s in d for w in s["words"]]
    # phrase non transcrite par Whisper (84.6 – 87.3)
    manual = "Vous voulez la preuve ? Réécoutez l'Univers 25.".split()
    for i, w in enumerate(manual):
        nw.append((w, 84.6 + i * 0.38, 84.6 + i * 0.38 + 0.34))
    out["N"] = sorted(nw, key=lambda x: x[1])
    d = json.load(open(os.path.join(M, "audio/accroche_mots.json")))
    out["H"] = [(w["w"].strip(), w["s"], w["e"]) for s in d for w in s["words"]]
    d = json.load(open(os.path.join(M, "audio/question_mots.json")))
    out["Q"] = [(w["w"].strip(), w["s"], w["e"]) for s in d for w in s["words"]]
    d = json.load(open(os.path.join(M, "audio/message_hommes_mots.json")))
    out["M"] = [(w["w"].strip(), w["s"], w["e"]) for s in d for w in s["words"]]
    return out
WORDS = load_words()
def Wt(src, prefix, after=0.0):
    """start time of first word starting with prefix after a given time"""
    p = prefix.lower()
    for w, s, e in WORDS[src]:
        if s >= after - 0.05 and w.lower().strip(",.?!:;«»").startswith(p): return s
    raise KeyError((src, prefix, after))

# ------------------------------------------------------------------ timeline
# Each segment: dict(kind, src, a, b) ; vis/txt/sfx times are in the segment's SOURCE time
# (for 'TITLE'/'REWIND'/'END' they are relative 0..dur).
def S(kind, src=None, a=0.0, b=0.0, dur=None, vis=(), txt=(), sfx=(), vhs=False, gap=0.0):
    return dict(kind=kind, src=src, a=a, b=b, dur=(b - a) if dur is None else dur, vis=list(vis),
                txt=list(txt), sfx=list(sfx), vhs=vhs, gap=gap)
T = lambda a, b, s, y=760, size=96, w="Black", col=FG, st="pop": (a, b, s, y, size, w, col, st)

n_ay = Wt("B", "n'ayant", 91) if any(w[0].lower().startswith("n'ayant") for w in WORDS["B"]) else 93.4
terr = Wt("B", "territoire", 91)
HOOK = S("N", "H", 0.0, 23.1,
    vis=[(0.0, 2.9, ("kling", "foule", "02_foule", "dark")), (2.9, 5.0, ("img", "02_foule", "fast", "dark", "g")),
         (5.0, 7.1, ("img", "10_telephones", "in", "g")),
         (7.1, 9.68, ("split", ("kling", "foule", "02_foule"), ("black",))),
         (9.68, 11.3, ("split", ("img", "05_vide", "in"), ("black",))),
         (11.3, 14.5, ("split", ("img", "05_vide", "in", "dark"), ("vid", "A", 4.4))),
         (14.5, 17.6, ("split", ("img", "05_vide", "in", "dark"), ("cards_h",))),
         (17.6, 21.6, ("split", ("img", "05_vide", "out"), ("vid", "A", 25.2))),
         (21.6, 23.1, ("black",))],
    txt=[T(0.0, 2.8, "TU CONNAIS\nL'UNIVERS 25 ?", 820, 120, st="glitch"),
         T(2.98, 4.95, "JE NE VAIS PAS\nTE PARLER DE", 700, 72, "ExtraBold"),
         T(4.12, 4.95, "SOURIS", 900, 190, col=RED, st="strike"),
         T(5.12, 7.0, "JE VAIS TE\nPARLER DE", 680, 72, "ExtraBold"),
         T(6.36, 7.0, "NOUS.", 900, 240, col=GOLD),
         T(7.24, 11.3, "1968 · UNIVERS 25", 90, 48, "Black", GOLD, "label"),
         T(7.3, 11.3, "?", 1430, 300, col=(70, 70, 78)),
         T(8.28, 9.68, "UNE COLONIE\nQUI AVAIT TOUT…", 470, 84),
         T(9.68, 11.3, "…ET QUI\nS'EST ÉTEINTE.", 470, 96, col=RED),
         T(11.46, 17.6, "AUJOURD'HUI · NOTRE MONDE", 1010, 48, "Black", GOLD, "label"),
         T(11.46, 21.6, "1968 · UNIVERS 25", 90, 48, "Black", GOLD, "label"),
         T(12.42, 14.5, "DEUX MÈRES\nSANS HOMME", 1230, 96),
         T(17.8, 20.4, "=", 960, 260, col=GOLD),
         T(20.42, 21.6, "?", 960, 300, col=RED),
         T(17.8, 21.6, "ET SI C'ÉTAIT LA\nMÊME HISTOIRE", 1250, 76, "Black", FG),
         T(21.74, 23.1, "RESTE JUSQU'À\nLA FIN.", 860, 130, col=GOLD, st="glitch")],
    sfx=[(0.0, "impact", .9), (0.0, "glitch", .7), (4.12, "impact", .8), (5.0, "glitch", .5), (6.36, "impact", .9),
         (7.1, "whoosh", .7), (9.68, "glitch", .5), (11.3, "whoosh", .7), (17.8, "heartbeat", .9), (20.42, "impact", 1.0),
         (21.74, "glitch", .8)], gap=0.2)

def QUESTION(first):
    flashes = ([(0.0, 0.9, ("img", "12_berceau", "fast", "g")), (0.9, 1.8, ("kling", "foule", "02_foule", "g")),
                (1.8, 2.6, ("vid", "A", 4.6)), (2.6, 3.4, ("img", "09_homme_seul", "fast", "g"))] if first else
               [(0.0, 4.08, ("img", "12_berceau", "in", "dark"))])
    return S("N", "Q", 0.0, 6.8,
        vis=flashes + [(3.4 if first else 4.08, 6.8, ("img", "05_vide", "in", "dark", "g"))],
        txt=[T(0.0, 4.05, "L'HUMANITÉ\nSERAIT-ELLE EN TRAIN\nDE REPRODUIRE\nL'UNIVERS 25…", 780, 90),
             T(4.08, 6.8, "…SANS LE\nSAVOIR ?", 860, 180, col=RED, st="glitch")],
        sfx=([(0.0, "glitch", .6), (0.9, "glitch", .5), (1.8, "glitch", .5), (2.6, "glitch", .5)] if first else [(0.0, "heartbeat", .8)])
            + [(4.08, "impact", 1.0), (5.6, "heartbeat", .7)], gap=0.4)

SEGS = [QUESTION(True),
    S("B", "B", 0.0, 10.6,
      vis=[(0, 2.0, ("src",)), (2.0, 7.6, ("img", "01_utopie", "in")), (7.6, 10.6, ("img", "05_vide", "out", "g"))],
      txt=[T(0.15, 2.0, "ILS AVAIENT\nTOUT.", 820, 120), T(2.1, 7.4, "Nourriture · Eau\nAucun prédateur", 560, 62, "ExtraBold", GOLD),
           T(8.3, 10.6, "…ET ILS ONT\nDISPARU.", 820, 120, col=RED)],
      sfx=[(2.0, "whoosh", .7), (7.6, "glitch", .6), (8.4, "impact", .9)]),
    S("TITLE", dur=2.4, vis=[(0, 2.4, ("img", "06_scientifique", "in", "dark"))],
      txt=[T(0.0, 2.4, "UNIVERS 25", 860, 170, st="glitch"),
           T(0.5, 2.4, "L'expérience que tout le monde\ndevrait connaître", 1030, 46, "SemiBold", GOLD)],
      sfx=[(0.0, "impact", 1.0), (0.0, "glitch", .7)]),
    S("B", "B", 15.9, 34.8,
      vis=[(15.9, 19.0, ("src",)), (19.0, 23.9, ("img", "06_scientifique", "out", "g")), (23.9, 33.3, ("img", "01_utopie", "up")),
           (33.3, 34.8, ("src",))],
      txt=[T(16.6, 19.0, "1968", 700, 200), T(18.4, 19.0, "John B. Calhoun", 880, 56, "Bold", GOLD),
           T(20.4, 23.8, "4 COUPLES\nDE SOURIS", 700, 110), T(24.1, 26.6, "0 CAUSE DE\nMORTALITÉ", 700, 100, col=GOLD),
           T(27.4, 31.4, "Nourriture & eau\nà volonté", 700, 80, "ExtraBold"),
           T(33.4, 34.8, "AUCUNE MENACE\nEXTÉRIEURE", 760, 104, col=GOLD)],
      sfx=[(19.0, "whoosh", .6), (33.45, "impact", .8)]),
    S("N", "N", 0.0, 6.25, vis=[(0, 6.25, ("black",))],
      txt=[T(0.0, 1.5, "RETENEZ BIEN\nCES MOTS.", 820, 96, col=GREY),
           T(Wt("N", "aucune"), 6.25, "AUCUNE MENACE", 640, 100),
           T(Wt("N", "plus"), 6.25, "PLUS DE PRÉDATEUR", 800, 100),
           T(Wt("N", "plus", 4.0), 6.25, "PLUS RIEN\nÀ DÉFENDRE.", 1000, 118, col=RED)],
      sfx=[(0.1, "heartbeat", .9), (Wt("N", "plus", 4.0), "impact", .8)], gap=0.2),
    S("B", "B", 50.3, 63.4,
      vis=[(50.3, 59.8, ("chart_pop",)), (59.8, 63.4, ("kling", "foule", "02_foule"))],
      txt=[T(60.0, 63.4, "ENCLOS PRÉVU POUR\nPLUS DE 4 000", 520, 70, "ExtraBold", GOLD)],
      sfx=[(59.8, "whoosh", .6)], gap=0.1),
    S("B", "B", 63.6, 66.3, vis=[(63.6, 66.3, ("kling", "foule", "02_foule", "red"))],
      txt=[T(64.0, 66.3, "MAIS QUELQUE\nCHOSE CHANGE…", 820, 104, col=RED, st="glitch")],
      sfx=[(65.4, "glitch", .7)]),
    S("B", "B", 92.0, 101.15,
      vis=[(92.0, 95.0, ("src",)), (95.0, 101.15, ("img", "02_foule", "in", "red", "g"))],
      txt=[T(terr - 0.6, 97.9, "PLUS DE TERRITOIRE\nÀ DÉFENDRE", 760, 100, col=GOLD),
           T(98.6, 99.9, "HYPER\nAGRESSIFS", 820, 130, col=RED), T(99.9, 101.15, "OU…\nABANDON.", 820, 140, col=RED)],
      sfx=[(95.0, "glitch", .6), (100.3, "impact", 1.0)], gap=0.15),
    S("B", "B", 107.5, 117.3,
      vis=[(107.5, 117.3, ("img", "04_nid", "in"))],
      txt=[T(108.6, 113.4, "LES MÂLES NE\nPROTÉGEAIENT PLUS\nLE NID", 760, 96, col=GOLD),
           T(114.3, 117.3, "VIOLENTES ENVERS\nLEURS PETITS", 800, 92, col=RED)],
      sfx=[(109.9, "heartbeat", .7)]),
    S("B", "B", 125.5, 130.0, vis=[(125.5, 130.0, ("img", "04_nid", "dark"))],
      txt=[T(125.6, 130.0, "MORTALITÉ INFANTILE", 560, 66, "ExtraBold", GREY), T(127.6, 130.0, "COUNTER96", 860, 300, col=RED)],
      sfx=[(128.0, "impact", 1.0)]),
    S("B", "B", 130.1, 140.75,
      vis=[(130.1, 135.1, ("kling", "beau", "03_beau")), (135.1, 140.75, ("img", "03_beau", "in"))],
      txt=[T(131.8, 135.2, "« LES BEAUX »", 760, 130, col=GOLD),
           T(135.4, 136.6, "ne se battaient pas", 700, 76, "ExtraBold"),
           T(136.7, 138.5, "ne s'accouplaient pas", 800, 76, "ExtraBold"),
           T(138.6, 140.75, "ne s'intéressaient\nà rien", 920, 76, "ExtraBold")],
      sfx=[(130.1, "whoosh", .6), (131.8, "impact", .7)]),
    S("B", "B", 146.3, 149.45, vis=[(146.3, 149.45, ("img", "03_beau", "fast"))],
      txt=[T(146.7, 148.4, "PHYSIQUEMENT\nPARFAITS", 760, 100), T(148.5, 149.45, "SOCIALEMENT\nMORTS.", 1000, 120, col=RED)],
      sfx=[(146.3, "heartbeat", .8)], gap=0.15),
    S("B", "B", 154.9, 157.25, vis=[(154.9, 157.25, ("img", "05_vide", "in"))],
      txt=[T(155.7, 157.25, "PLUS DE\nNAISSANCES", 820, 120, col=RED)]),
    S("B", "B", 161.2, 165.3, vis=[(161.2, 165.3, ("img", "05_vide", "out", "dark"))],
      txt=[T(161.3, 163.5, "PIC : 2 200 SOURIS", 700, 80, "ExtraBold"), T(163.6, 165.3, "EXTINCTION.", 900, 150, col=RED, st="glitch")],
      sfx=[(164.1, "impact", 1.0), (164.1, "glitch", .6)], gap=0.3),
    S("N", "N", 7.8, 14.05,
      vis=[(7.8, 12.0, ("img", "05_vide", "in", "dark")), (12.0, 14.05, ("img", "10_telephones", "in", "g"))],
      txt=[T(7.9, 11.6, "UNE COLONIE QUI AVAIT TOUT…\nET QUI S'EST ÉTEINTE.", 820, 66, "ExtraBold"),
           T(12.1, 14.05, "MAINTENANT,\nREGARDEZ\nNOTRE MONDE.", 800, 110, col=GOLD)],
      sfx=[(12.0, "whoosh", .8), (12.0, "glitch", .5)], gap=0.1),
    S("A", "A", 0.0, 8.3, vis=[(0.0, 8.3, ("vid", "A", 4.3))],
      txt=[T(0.0, 4.2, "CHINE", 230, 64, "Black", GOLD)], sfx=[(0.0, "whoosh", .5)]),
    S("A", "A", 14.6, 24.85, vis=[(14.6, 24.85, ("src",))],
      txt=[T(14.6, 18.9, "« AUCUNE DES DEUX\nNE VEUT SE REMARIER »", 230, 60, "Black", GOLD)]),
    S("A", "A", 39.3, 50.95, vis=[(39.3, 50.95, ("vid", "A", 25.0))],
      txt=[T(40.7, 46.0, "« NOTRE VIE A COMMENCÉ\nAPRÈS LE DIVORCE »", 230, 58, "Black", GOLD),
           T(46.3, 50.95, "« FINI LES CONFLITS »", 230, 64, "Black", GOLD)], gap=0.2),
    S("N", "M", 0.0, 7.6, vis=[(0.0, 7.6, ("vid", "A", 28.0))],
      txt=[T(0.0, 3.7, "S'ENTRAIDER N'EST PAS\nLE PROBLÈME", 160, 64, "Black", GOLD),
           T(3.8, 7.6, "C'EST MÊME\nADMIRABLE.", 160, 72, "Black", FG)], sfx=[(0.0, "whoosh", .5)], gap=0.2),
    S("N", "M", 7.9, 19.6, vis=[(7.9, 12.2, ("img", "10_telephones", "in", "g")), (12.2, 19.6, ("cards",))],
      txt=[T(8.1, 12.2, "LE VRAI SUJET :\nLES COMMENTAIRES", 760, 100, col=GOLD)],
      sfx=[(8.1, "impact", .6), (12.2, "whoosh", .6)], gap=0.3),
    S("N", "M", 20.2, 27.9, vis=[(20.2, 27.9, ("black",))],
      txt=[T(20.3, 23.2, "LE MESSAGE ENVOYÉ\nAUX HOMMES :", 560, 74, "ExtraBold", GREY),
           T(23.3, 27.9, "PROBLÈME", 800, 140, col=RED), T(24.8, 27.9, "TOXIQUE", 990, 140, col=RED),
           T(26.3, 27.9, "EN OPTION", 1180, 140, col=RED)],
      sfx=[(23.3, "impact", .8), (24.8, "impact", .8), (26.3, "impact", 1.0)], gap=0.2),
    S("N", "M", 28.1, 37.6, vhs=True, vis=[(28.1, 37.6, ("img", "13_foyer_90s", "in"))],
      txt=[T(28.2, 30.2, "D'OÙ VIENT\nCE MESSAGE ?", 760, 110, col=GOLD),
           T(32.9, 37.6, "LA GÉNÉRATION\nDE NOS PARENTS", 700, 92),
           T(35.4, 37.6, "violence · domination", 930, 60, "Bold", RED)],
      sfx=[(28.1, "whoosh", .6), (35.6, "heartbeat", .7)]),
    S("N", "M", 37.6, 43.4, vis=[(37.6, 43.4, ("img", "14_jeune_femme_blessure", "in", "g"))],
      txt=[T(37.8, 40.6, "DES JEUNES FILLES\nONT GRANDI AVEC ÇA", 700, 84),
           T(40.7, 43.4, "UNE BLESSURE.\nUNE PEUR.", 760, 116, col=GOLD)], sfx=[(40.7, "heartbeat", .8)], gap=0.2),
    S("N", "M", 43.6, 51.1, vis=[(43.6, 47.4, ("img", "10_telephones", "left", "dark", "g")), (47.4, 51.1, ("black",))],
      txt=[T(43.8, 47.3, "LES RÉSEAUX EN FONT\nUNE VÉRITÉ GÉNÉRALE", 760, 86),
           T(47.5, 51.1, "QUELQUES HOMMES…", 760, 100), T(49.4, 51.1, "= TOUS LES HOMMES", 960, 110, col=RED, st="glitch")],
      sfx=[(47.4, "whoosh", .6), (49.4, "glitch", .8), (49.6, "impact", 1.0)], gap=0.4),
    S("N", "N", 25.57, 46.8,
      vis=[(25.57, 30.6, ("img", "10_telephones", "in")), (30.6, 36.6, ("img", "01_utopie", "out", "g")),
           (36.6, 46.8, ("img", "10_telephones", "left", "g"))],
      txt=[T(25.6, 26.8, "VOILÀ CE QUE JE VOIS.", 760, 70, "ExtraBold", GREY),
           T(27.0, 30.4, "LA FEMME N'A PLUS\nBESOIN D'ÊTRE\nPROTÉGÉE", 760, 100, col=GOLD),
           T(30.9, 33.0, "PLUS DE\nPRÉDATEUR", 760, 120),
           T(33.0, 36.5, "TRAVAIL · ARGENT · ÉTAT\nONT PRIS LE RELAIS", 760, 66, "ExtraBold"),
           T(38.4, 41.3, "« LE MARIAGE\nARRANGE L'HOMME »", 760, 96),
           T(41.5, 43.2, "« C'EST ELLE\nQUI PERD »", 760, 100),
           T(43.2, 45.3, "« CHARGE\nMENTALE »", 760, 116),
           T(45.3, 46.8, "« L'HOMME NE\nSERT À RIEN »", 760, 110, col=RED, st="glitch")],
      sfx=[(30.6, "whoosh", .5), (36.6, "glitch", .5), (45.3, "glitch", .8), (45.3, "impact", .7)], gap=0.3),
    S("N", "N", 48.05, 65.6,
      vis=[(48.05, 50.3, ("black",)), (50.3, 55.3, ("kling", "lion", "07_lion")), (55.3, 57.6, ("img", "08_loups", "in", "g")),
           (57.6, 59.4, ("img", "07_lion", "fast")), (59.4, 63.1, ("img", "08_loups", "right")),
           (63.1, 65.6, ("kling", "pere", "11_pere_tempete"))],
      txt=[T(48.1, 50.3, "NOTRE\nNATURE.", 820, 150, col=GOLD),
           T(51.6, 54.4, "LE MÂLE\nFORCE · PROTECTION", 560, 84, col=GOLD),
           T(54.6, 57.4, "LA FEMELLE\nDOUCEUR · ÉDUCATION", 560, 80),
           T(63.2, 64.5, "PAS UNE\nHIÉRARCHIE.", 760, 110), T(64.5, 65.6, "UN\nÉQUILIBRE.", 980, 130, col=GOLD)],
      sfx=[(48.1, "impact", .8), (50.3, "whoosh", .5), (63.1, "whoosh", .6), (64.5, "impact", .9)], gap=0.3),
    S("N", "N", 66.67, 83.55,
      vis=[(66.67, 71.67, ("kling", "homme", "09_homme_seul")), (71.67, 83.55, ("img", "09_homme_seul", "in"))],
      txt=[T(66.7, 68.3, "ET L'HOMME ?", 760, 120),
           T(68.4, 70.1, "« SOIS FORT. »", 700, 110), T(70.1, 71.5, "« NE TE PLAINS PAS. »", 820, 86),
           T(71.5, 72.6, "« NE PLEURE PAS. »", 940, 96),
           T(72.6, 76.0, "ALORS\nIL SE TAIT.", 760, 140, col=RED),
           T(76.1, 80.8, "LA PRESSION,\nIL LA VIT AUSSI.", 760, 104, col=GOLD),
           T(80.9, 83.55, "CE QUE LE MONDE\nEST EN TRAIN\nD'OUBLIER.", 760, 96)],
      sfx=[(72.6, "heartbeat", 1.0), (72.7, "impact", .6)], gap=0.3),
    S("N", "N", 84.6, 87.35, vis=[(84.6, 87.35, ("black",))],
      txt=[T(84.6, 87.35, "VOUS VOULEZ\nLA PREUVE ?", 760, 130, col=GOLD),
           T(86.0, 87.35, "RÉÉCOUTEZ L'UNIVERS 25.", 1000, 70, "ExtraBold")],
      sfx=[(84.6, "impact", .7)]),
    S("REWIND", dur=1.6, vhs=True, txt=[T(0, 1.6, "◀◀ REWIND", 300, 80, "Black", FG, "vhs")], sfx=[(0.0, "rewind", 1.0)]),
    S("B", "B", n_ay - 0.15, 101.15, vhs=True, vis=[(n_ay - 0.15, 101.15, ("src",))],
      txt=[T(n_ay, 97.9, "N'AYANT PLUS DE\nTERRITOIRE À DÉFENDRE", 760, 92, col=GOLD),
           T(99.9, 101.15, "OU ONT TOTALEMENT\nABANDONNÉ.", 760, 96, col=RED)], gap=0.15),
    S("B", "B", 107.5, 111.0, vhs=True, vis=[(107.5, 111.0, ("src",))],
      txt=[T(108.6, 111.0, "ABANDONNÉES PAR LES MÂLES\nQUI NE PROTÉGEAIENT\nPLUS LE NID", 760, 80, col=GOLD)],
      sfx=[(110.9, "impact", .8)], gap=0.4),
    S("N", "N", 88.35, 107.55,
      vis=[(88.35, 95.5, ("img", "05_vide", "in")), (95.5, 103.3, ("chart_fert",)), (103.3, 107.55, ("img", "12_berceau", "in"))],
      txt=[T(88.4, 92.6, "QUAND LE MÂLE N'A PLUS EU\nDE RAISON DE PROTÉGER…", 760, 72, "ExtraBold"),
           T(92.8, 93.9, "PAS FAUTE DE\nNOURRITURE.", 760, 100), T(93.9, 95.5, "FAUTE DE\nRÔLE.", 760, 150, col=GOLD),
           T(103.4, 107.5, "HOMME OU FEMME :\nQUI A GAGNÉ ?", 760, 96)],
      sfx=[(93.9, "impact", .9), (95.5, "whoosh", .6), (103.3, "whoosh", .5)], gap=0.4),
    QUESTION(False),
    S("N", "N", 114.27, 119.5, vis=[(114.27, 119.5, ("img", "12_berceau", "out", "dark"))],
      txt=[T(114.3, 119.5, "ET TOI,\nT'EN PENSES QUOI ?", 760, 110, col=GOLD),
           T(115.2, 119.5, "Dis-le en commentaire", 1000, 60, "SemiBold")]),
]

# lay out the timeline
t = 0.0
for s in SEGS:
    s["t0"] = t; t += s["dur"]; s["t1"] = t; t += s["gap"]
DUR = t + 0.5
N_SPEECH_END = 116.3  # narration audio ends; last segment pads silence

def seg_at(t):
    for s in SEGS:
        if s["t0"] <= t < s["t1"] + s["gap"]: return s
    return SEGS[-1]
def src_time(s, t):
    return (s["a"] + (t - s["t0"])) if s["kind"] in ("A", "B", "N") else (t - s["t0"])

# ------------------------------------------------------------------ assets
IMG = {}
def img(name):
    if name not in IMG: IMG[name] = Image.open(os.path.join(M, "images_ia/vertical", name + ".png")).convert("RGB")
    return IMG[name]

def kb(name, p, mode):
    p = max(0.0, min(1.0, p))
    im = img(name); iw, ih = im.size
    if mode == "fast": z = 1.0 + 0.30 * ease(p)
    elif mode == "out": z = 1.16 - 0.14 * p
    else: z = 1.0 + 0.14 * p
    cw, ch = iw / z, ih / z
    cx, cy = iw / 2, ih / 2
    if mode == "left": cx = iw / 2 + (iw - cw) / 2 * (1 - 2 * p)
    if mode == "right": cx = iw / 2 - (iw - cw) / 2 * (1 - 2 * p)
    if mode == "up": cy = ih / 2 + (ih - ch) / 2 * (1 - 2 * p)
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    return im.resize((W, H), Image.BILINEAR, box=box)

# frame caches extracted with ffmpeg
RANGES = {"B": [(0.0, 2.3), (15.8, 19.2), (33.2, 35.0), (91.9, 101.3), (107.4, 111.2)],
          "A": [(0.0, 12.8), (14.5, 25.0), (24.9, 36.8)]}
KLING = ["foule", "beau", "lion", "homme", "pere"]
def prep():
    os.makedirs(CACHE, exist_ok=True)
    for src, rs in RANGES.items():
        for a, b in rs:
            d = os.path.join(CACHE, f"{src}_{a:.1f}")
            if os.path.isdir(d) and os.listdir(d): continue
            os.makedirs(d)
            if src == "B":   # full frame, blur the band with the original subtitles
                fc = ("scale=1080:1924,crop=1080:1920,split[m][s];[s]crop=1080:200:0:1370,boxblur=24:3,eq=brightness=-0.35[b];"
                      f"[m][b]overlay=0:1370,fps={FPS}")
            else:            # crop out burned subtitles, place on blurred background
                fc = ("crop=576:735:0:25,setsar=1,split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,"
                      "crop=1080:1920,boxblur=40:2,eq=brightness=-0.3[bg];[b]scale=1080:-2[fg];"
                      f"[bg][fg]overlay=0:250,fps={FPS}")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a), "-t", str(b - a), "-i", SRC[src],
                            "-vf" if src == "B" else "-filter_complex", fc, "-q:v", "3", os.path.join(d, "%05d.jpg")], check=True)
    for k in KLING:
        f = os.path.join(M, "kling", k + ".mp4"); d = os.path.join(CACHE, "k_" + k)
        if os.path.exists(f) and not (os.path.isdir(d) and os.listdir(d)):
            os.makedirs(d, exist_ok=True)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f, "-vf",
                            f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS}",
                            "-q:v", "3", os.path.join(d, "%05d.jpg")], check=True)

def vframe(src, st):
    for a, b in RANGES[src]:
        if a <= st < b:
            d = os.path.join(CACHE, f"{src}_{a:.1f}")
            n = len(os.listdir(d)); k = min(n, max(1, int((st - a) * FPS) + 1))
            return Image.open(os.path.join(d, f"{k:05d}.jpg")).convert("RGB")
    return None
def kframe(name, rel):
    d = os.path.join(CACHE, "k_" + name)
    if not os.path.isdir(d): return None
    n = len(os.listdir(d))
    if not n or rel * FPS >= n: return None
    return Image.open(os.path.join(d, f"{int(rel * FPS) + 1:05d}.jpg")).convert("RGB")

def load_card(name, width=1040):
    im = Image.open(os.path.join(M, "commentaires", name + ".png")).convert("RGB")
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 26, fill=255)
    return im, mask
CARD_SCHED = [("on devrait", "01_on_devrait_toutes"), ("seule", "06_seule_50_50"), ("france", "05_france_toxicite")]
CARDS_EXTRA = ["02_tellement_soude_19k", "03_mieux_que_galerer_seule", "09_nouvelle_ref", "10_hommes_jaloux"]

# precomputed overlays
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.55 * np.clip((((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2), 0, 1) ** 1.4)[..., None]
rng = np.random.default_rng(25)
GRAIN = [rng.normal(0, 7, (H // 2, W // 2)).astype(np.float32).repeat(2, 0).repeat(2, 1)[..., None] for _ in range(6)]
SCAN = ((np.arange(H) % 4) < 2).astype(np.float32)[:, None, None] * 0.25

# ------------------------------------------------------------------ charts
pop_pts = [(0, 8), (104, 20), (315, 620), (450, 1500), (560, 2200)]
def pop(x):
    for (a, pa), (b, pb) in zip(pop_pts, pop_pts[1:]):
        if a <= x <= b: return pa + (pb - pa) * (x - a) / (b - a)
    return 2200
def chart_pop(im, st):
    d = ImageDraw.Draw(im)
    # day axis driven by the speaker: 315 days at "620", 560 days at "2200"
    k = [(50.3, 0), (53.5, 315), (57.9, 560), (99, 560)]
    for (a, x0), (b, x1) in zip(k, k[1:]):
        if a <= st <= b: xm = x0 + (x1 - x0) * ease((st - a) / (b - a)); break
    else: xm = 0
    X0, X1, Y0, Y1 = 120, 980, 1250, 520
    px = lambda x, y: (X0 + (X1 - X0) * x / 600, Y0 - (Y0 - Y1) * y / 2400)
    d.text((W // 2, 330), "POPULATION DE LA COLONIE", font=font("Black", 62), fill=FG, anchor="mm")
    d.line([(X0, Y0), (X1, Y0)], fill=GREY, width=3)
    xs = list(np.arange(0, xm + 0.1, 4))
    if len(xs) > 1:
        poly = [px(x, pop(x)) for x in xs]
        d.polygon(poly + [px(xs[-1], 0), px(0, 0)], fill=(70, 22, 28)); d.line(poly, fill=RED, width=9)
        cx, cy = poly[-1]; d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=RED)
    d.text((W // 2, 1360), f"{int(pop(xm)):,}".replace(",", " ") + " souris", font=font("Black", 96), fill=FG, anchor="mm")
    d.text((W // 2, 1460) if False else (W // 2, 1290), f"jour {int(xm)}", font=font("SemiBold", 40), fill=GREY, anchor="mm")

def chart_fert(im, st):
    d = ImageDraw.Draw(im)
    bars = [("Chine", 1.0, RED, 95.9), ("France", 1.6, RED, 98.9), ("Seuil de\nrenouvellement", 2.1, GOLD, 100.9)]
    d.text((W // 2, 330), "ENFANTS PAR FEMME", font=font("Black", 80), fill=FG, anchor="mm")
    base, maxh, bw, gap = 1250, 720, 220, 90; x0 = (W - (3 * bw + 2 * gap)) // 2
    for i, (lab, v, c, ta) in enumerate(bars):
        p = ease((st - ta) / 0.8); h = maxh * v / 2.2 * p; x = x0 + i * (bw + gap)
        if p > 0:
            d.rectangle([x, base - h, x + bw, base], fill=c)
            d.text((x + bw / 2, base - h - 60), f"{v * p:.1f}".replace(".", ","), font=font("Black", 76), fill=FG, anchor="mm")
        d.multiline_text((x + bw / 2, base + 70), lab, font=font("Bold", 38), fill=FG, anchor="mm", align="center")
    d.text((W // 2, 1660), "Sources : BNS Chine 2023 · INSEE 2024", font=font("Regular", 30), fill=GREY, anchor="mm")

def cards(im, st):
    times = [(t0, n) for t0, (k, n) in zip([12.4, 14.3, 16.4], CARD_SCHED)]
    times += [(18.9 + 0.3 * i, n) for i, n in enumerate(CARDS_EXTRA)]
    shown = [(t0, n) for t0, n in times if st >= t0]
    y = 1400
    for idx, (t0, n) in enumerate(reversed(shown)):
        c, mask = CARDS[n]; p = ease((st - t0) / 0.3)
        y -= c.height + 22
        if y + c.height < 420: break
        x = int(20 + (1 - p) * 900)
        cc = c if idx == 0 else Image.blend(Image.new("RGB", c.size, BG), c, max(0.35, 0.85 - 0.12 * idx))
        im.paste(cc, (x, int(y)), mask)

# ------------------------------------------------------------------ text
def draw_text(im, t, tx, s):
    a0, b0, txt, y, size, w, col, st = tx
    if s["kind"] in ("A", "B", "N"):
        a = s["t0"] + (a0 - s["a"]); b = s["t0"] + (b0 - s["a"])
    else:
        a = s["t0"] + a0; b = s["t0"] + b0
    if not (a <= t <= b): return
    p = (t - a); fade = min(1, ease(p / 0.12), ease((b - t) / 0.15))
    if fade <= 0: return
    d = ImageDraw.Draw(im)
    if txt == "COUNTER96":
        txt = f"{int(96 * ease(p / 0.9))} %"
    sc = eob(p / 0.35) if st in ("pop", "glitch") else 1
    f = font(w, size * (0.6 + 0.4 * sc))
    lw = max(d.textlength(l, font=f) for l in txt.split("\n"))
    if lw > 990: f = font(w, size * (0.6 + 0.4 * sc) * 990 / lw)
    colf = tuple(int(c * fade + 0 * (1 - fade)) for c in col)
    stroke = max(4, size // 14)
    if st == "glitch" and (p < 0.25 or int(t * 12) % 7 == 0):
        for off, c in [(-8, (255, 0, 60)), (8, (0, 230, 255))]:
            d.multiline_text((W // 2 + off, y), txt, font=f, fill=c, anchor="mm", align="center", spacing=10)
    if st == "label":
        d.text((W // 2, y), txt, font=font(w, size), fill=colf, anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0)); return
    if st == "strike":
        d.text((W // 2, y), txt, font=f, fill=colf, anchor="mm", stroke_width=stroke, stroke_fill=(0, 0, 0))
        lw2 = d.textlength(txt, font=f) * ease((p - 0.15) / 0.3)
        if lw2 > 0: d.line([(W // 2 - d.textlength(txt, font=f) / 2 - 20, y), (W // 2 - d.textlength(txt, font=f) / 2 - 20 + lw2 + 40, y)], fill=FG, width=18)
        return
    if st == "vhs":
        d.text((60, y), txt, font=f, fill=colf, anchor="lm", stroke_width=3, stroke_fill=(0, 0, 0)); return
    d.multiline_text((W // 2, y), txt, font=f, fill=colf, anchor="mm", align="center", spacing=10,
                     stroke_width=stroke, stroke_fill=(0, 0, 0))

def captions(im, t):
    s = seg_at(t)
    if s["kind"] not in ("A", "B", "N") or t > s["t1"]: return
    st = src_time(s, t)
    ws = [w for w in WORDS[s["src"]] if s["a"] - 0.05 <= w[1] < s["b"]]
    ws = [w for w in ws if w[0] not in ("?", "!", "%")]
    # group into chunks of <= 4 words
    chunks, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) >= 4 or w[0][-1:] in ".,?!": chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    for ch in chunks:
        if ch[0][1] - 0.05 <= st <= ch[-1][2] + 0.2:
            d = ImageDraw.Draw(im); f = font("Black", 58)
            words = [w[0].upper() for w in ch]; sp = f.getlength(" ")
            wid = [f.getlength(x) for x in words]; tot = sum(wid) + sp * (len(words) - 1)
            x = (W - tot) / 2; y = 1470
            if tot > W - 60:
                f = font("Black", 46); wid = [f.getlength(x_) for x_ in words]; sp = f.getlength(" ")
                tot = sum(wid) + sp * (len(words) - 1); x = (W - tot) / 2
            for w, ww in zip(ch, wid):
                on = w[1] - 0.03 <= st <= w[2] + 0.12
                d.text((x, y), w[0].upper(), font=f, fill=GOLD if on else FG, anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
                x += ww + sp
            return

# ------------------------------------------------------------------ frame
SFX_EVENTS = []
for s in SEGS:
    for (ta, name, g) in s["sfx"]:
        tt = s["t0"] + (ta - s["a"] if s["kind"] in ("A", "B", "N") else ta)
        SFX_EVENTS.append((tt, name, g))
IMPACTS = [tt for tt, n, g in SFX_EVENTS if n == "impact"]
GLITCHES = [tt for tt, n, g in SFX_EVENTS if n == "glitch"]

def visual(s, t):
    st = src_time(s, t)
    spec, a0, b0 = None, 0, 0
    for a, b, sp in s["vis"]:
        if a <= st < b + 1e-6: spec, a0, b0 = sp, a, b; break
    if spec is None: spec = ("src",) if s["kind"] in ("A", "B") else ("black",)
    p = (st - a0) / max(0.01, b0 - a0)
    if spec[0] == "split":
        top, tm = render_spec(spec[1], s, t, st, a0, p); bot, _ = render_spec(spec[2], s, t, st, a0, p)
        if "dark" in tm: top = top.point(lambda v: int(v * 0.5))
        im = Image.new("RGB", (W, H), BG); hh = 950
        im.paste(top.crop((0, (H - hh) // 2, W, (H - hh) // 2 + hh)), (0, 0))
        im.paste(bot.crop((0, (H - hh) // 2, W, (H - hh) // 2 + hh)), (0, H - hh))
        ImageDraw.Draw(im).rectangle([0, hh, W, H - hh], fill=GOLD)
        return im, (), a0, st
    im, mods = render_spec(spec, s, t, st, a0, p)
    return im, mods, a0, st

def render_spec(spec, s, t, st, a0, p):
    kind = spec[0]; im = None
    if kind == "src": im = vframe(s["src"], st) if s["src"] in RANGES else None
    elif kind == "vid": im = vframe(spec[1], spec[2] + (st - a0))
    elif kind == "img": im = kb(spec[1], p, spec[2])
    elif kind == "kling":
        im = kframe(spec[1], st - a0)
        if im is None: im = kb(spec[2], p, "in")
    elif kind == "cards_h":
        im = Image.new("RGB", (W, H), BG); y = 1350
        for i, n in enumerate(["01_on_devrait_toutes", "06_seule_50_50", "05_france_toxicite", "02_tellement_soude_19k"]):
            if st >= 14.6 + 0.55 * i:
                c, mask = CARDS[n]; y -= c.height + 14
                if y >= 0: im.paste(c, (20, y), mask)
    elif kind in ("chart_pop", "chart_fert", "cards"):
        im = Image.new("RGB", (W, H), BG)
        if kind == "cards": im.paste(kb("10_telephones", p, "in").filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .35)))
        {"chart_pop": chart_pop, "chart_fert": chart_fert, "cards": cards}[kind](im, st)
    if im is None:
        if s["kind"] == "REWIND":
            # fast reverse through the B frames 111 -> 92
            im = vframe("B", 101.2 - (t - s["t0"]) / s["dur"] * 9.2) or Image.new("RGB", (W, H), BG)
        else: im = Image.new("RGB", (W, H), BG)
    mods = spec[3:] if kind in ("img", "kling") else ()
    if "dark" in mods and s is not None and False: pass
    return im, mods

def draw_frame(t):
    s = seg_at(t)
    im, mods, a0, st = visual(s, t)
    arr = np.asarray(im, dtype=np.float32)
    if "dark" in mods: arr *= 0.45
    if "red" in mods:
        g = arr.mean(axis=2, keepdims=True); arr = g * np.array([1.25, 0.55, 0.55], np.float32)
    if s["vhs"]:
        arr = arr * (1 - SCAN) ; arr[..., 0] = np.roll(arr[..., 0], 6, axis=1); arr[..., 2] = np.roll(arr[..., 2], -6, axis=1)
        arr = arr * np.array([1.05, 0.95, 1.1], np.float32)
    arr = arr * VIG + GRAIN[int(t * FPS) % 6]
    # glitch: rgb split on cuts / glitch sfx
    if any(0 <= t - g < 0.18 for g in GLITCHES) or ("g" in mods and 0 <= st - a0 < 0.12):
        sh = random.Random(int(t * 100)).randint(14, 34)
        arr[..., 0] = np.roll(arr[..., 0], sh, axis=1); arr[..., 2] = np.roll(arr[..., 2], -sh, axis=1)
        y0 = random.Random(int(t * 77)).randint(0, H - 200); arr[y0:y0 + 120] = np.roll(arr[y0:y0 + 120], 60, axis=1)
    # flash on impacts
    for g in IMPACTS:
        if 0 <= t - g < 0.12: arr = arr + (1 - (t - g) / 0.12) * 120
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    if s["kind"] in ("A", "B") and not s["vhs"]:
        ImageDraw.Draw(im).text((W - 36, 1840), CREDIT[s["src"]], font=font("Medium", 28), fill=(200, 200, 200), anchor="rm",
                                stroke_width=2, stroke_fill=(0, 0, 0))
    if s["vhs"] and s["kind"] == "B":
        d = ImageDraw.Draw(im)
        d.text((60, 140), "▶ PLAY", font=font("Black", 64), fill=FG, stroke_width=3, stroke_fill=(0, 0, 0))
        d.text((60, 220), "UNIVERS 25 · 1968", font=font("Bold", 40), fill=FG, stroke_width=3, stroke_fill=(0, 0, 0))
    for tx in s["txt"]: draw_text(im, t, tx, s)
    captions(im, t)
    d = ImageDraw.Draw(im); d.rectangle([0, 0, int(W * t / DUR), 7], fill=RED)
    # camera shake after impacts
    for g in IMPACTS:
        if 0 <= t - g < 0.35:
            amp = 18 * (1 - (t - g) / 0.35); r = random.Random(int(t * 1000))
            dx, dy = int(r.uniform(-amp, amp)), int(r.uniform(-amp, amp))
            im = Image.fromarray(np.roll(np.roll(np.asarray(im), dy, 0), dx, 1))
            break
    if t < 0.25: im = Image.blend(Image.new("RGB", (W, H)), im, t / 0.25)
    if t > DUR - 1.2: im = Image.blend(im, Image.new("RGB", (W, H)), min(1, (t - (DUR - 1.2)) / 1.2))
    return im

CARDS = {}
def init_worker():
    for _, n in CARD_SCHED: CARDS[n] = load_card(n)
    for n in CARDS_EXTRA: CARDS[n] = load_card(n)
init_worker()

def render_chunk(args):
    i0, i1, path = args
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                          "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(draw_frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); open(path + '.ok', 'w').close(); return path

def build_audio(path):
    """voices (B, A, narration slices) placed on the timeline + sfx + ducked music"""
    ins, fc, labels = [], [], []
    def add_input(f): ins.extend(["-i", f]); return len(ins) // 2 - 1
    idx = {k: add_input(v) for k, v in SRC.items()}
    vol = {"A": 1.0, "B": 1.25, "N": 1.0, "H": 1.0, "Q": 1.0, "M": 1.0}
    for i, s in enumerate(SEGS):
        if s["kind"] not in ("A", "B", "N"): continue
        dl = int(s["t0"] * 1000)
        fc.append(f"[{idx[s['src']]}:a]atrim={s['a']:.3f}:{s['b']:.3f},asetpts=PTS-STARTPTS,"
                  f"afade=t=in:d=0.03,afade=t=out:st={max(0, s['dur'] - 0.06):.3f}:d=0.06,volume={vol[s['src']]},"
                  f"aformat=sample_rates=44100:channel_layouts=stereo,adelay={dl}|{dl}[v{i}]")
        labels.append(f"[v{i}]")
    fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,asplit=2[voice][sc]")
    sf = {}
    sl = []
    for j, (tt, name, g) in enumerate(SFX_EVENTS):
        # « glitch » (grésillement type vieille télé) remplacé par une transition cinéma douce
        fname = {"glitch": "transition"}.get(name, name)
        if name not in sf: sf[name] = add_input(os.path.join(M, "audio/sfx", fname + ".mp3"))
        dl = int(max(0, tt) * 1000)
        fc.append(f"[{sf[name]}:a]volume={g * 0.8},aformat=sample_rates=44100:channel_layouts=stereo,adelay={dl}|{dl}[s{j}]")
        sl.append(f"[s{j}]")
    mus = add_input(os.path.join(M, "audio/musique_v3.mp3"))
    mdur = 225.0
    tempo = max(0.8, min(1.0, mdur / DUR))
    fc.append(f"[{mus}:a]atempo={tempo:.4f},volume=0.5,afade=t=out:st={DUR - 3:.2f}:d=3,"
              f"aformat=sample_rates=44100:channel_layouts=stereo[m]")
    fc.append("[m][sc]sidechaincompress=threshold=0.025:ratio=8:attack=15:release=350[md]")
    fc.append(f"[voice][md]{''.join(sl)}amix=inputs={2 + len(sl)}:normalize=0:duration=longest,"
              f"loudnorm=I=-14:TP=-1.5:LRA=11,apad=whole_dur={DUR:.2f},atrim=0:{DUR:.2f}[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(fc), "-map", "[a]",
                    "-c:a", "aac", "-b:a", "192k", path], check=True)

if __name__ == "__main__":
    prep()
    tmp = os.path.join(OUT, "_chunks_v3"); os.makedirs(tmp, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for x in sys.argv[2:]: draw_frame(float(x)).save(os.path.join(tmp, f"still_{float(x):07.2f}.png"))
        print("DUR", DUR); sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == "timeline":
        for s in SEGS: print(f"{s['t0']:7.2f}-{s['t1']:7.2f} {s['kind']:6s} {s['src'] or ''} {s['a']:.2f}-{s['b']:.2f}")
        print("DUR", DUR); sys.exit()
    audio = os.path.join(tmp, "audio.m4a"); build_audio(audio)
    N = int(DUR * FPS); K = 8
    jobs = [(N * k // K, N * (k + 1) // K, os.path.join(tmp, f"c{k}.mp4")) for k in range(K)]
    todo = [j for j in jobs if not (os.path.exists(j[2]) and os.path.exists(j[2] + '.ok'))]
    with Pool(4) as pool: pool.map(render_chunk, todo)
    parts = [j[2] for j in jobs]
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    silent = os.path.join(tmp, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    out = os.path.join(OUT, "univers25_reflexion_v7.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", audio, "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out], check=True)
    print("OK", out, DUR)
