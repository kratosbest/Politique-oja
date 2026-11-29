"""Univers 25 — compositeur motion design (aperçu 9:16).

Rend la vidéo image par image avec Pillow puis encode avec ffmpeg.
Usage : python3 montage/compose.py   (depuis la racine du dépôt)
"""
import json, math, os, random, subprocess, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "media")
OUT = os.path.join(ROOT, "export")
W, H, FPS = 1080, 1920, 30
DUR = 123.0
BG = (11, 11, 13); FG = (242, 242, 242); RED = (230, 57, 70)
GOLD = (244, 190, 60); GREY = (130, 130, 138); BLUE = (110, 140, 190)
FD = "/usr/share/fonts/opentype/inter/"
_fc = {}
def font(w, s):
    k = (w, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(FD + f"Inter-{w}.otf", s)
    return _fc[k]
def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def mix(c, a, bg=BG): return tuple(int(bg[i] + (c[i] - bg[i]) * a) for i in range(3))
def env(t, t0, t1, fi=0.3, fo=0.25):
    if t < t0 or t > t1: return 0.0
    return min(ease((t - t0) / fi), ease((t1 - t) / fo) if fo else 1)

# ---------------------------------------------------------------- assets
WORDS = [w for w in json.load(open(os.path.join(M, "audio/voix_off_B_mots.json")))["words"]
         if not w["text"].startswith("[") and not w["text"].endswith("]")
         and w["text"] not in ("«", "»", ":", "?")]
CAPS = []  # chunks of words for captions
cur = []
for w in WORDS:
    cur.append(w)
    if len(cur) >= 4 or w["text"][-1] in ".…,?!":
        CAPS.append(cur); cur = []
if cur: CAPS.append(cur)

def load_card(name, width=980):
    im = Image.open(os.path.join(M, "commentaires", name + ".png")).convert("RGB")
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 28, fill=255)
    out = Image.new("RGBA", im.size); out.paste(im, (0, 0), mask)
    return out
CARD_NAMES = ["01_on_devrait_toutes", "06_seule_50_50", "05_france_toxicite",
              "02_tellement_soude_19k", "03_mieux_que_galerer_seule", "08_seul_50_50_tolerer",
              "09_nouvelle_ref", "10_hommes_jaloux"]
CARDS = {n: load_card(n) for n in CARD_NAMES}

S = 1206 / 920
def frame_crop(name):
    im = Image.open(os.path.join(M, "captures", name + ".png")).convert("RGB")
    return im.crop((int(260 * S), int(144 * S), int(660 * S), int(612 * S)))
FRAMES = [frame_crop(n) for n in ["IMG_1286", "IMG_1284", "IMG_1283", "IMG_1287", "IMG_1285"]]
FRAME_BG = [f.resize((W, int(f.height * W / f.width))).filter(ImageFilter.GaussianBlur(30))
            .point(lambda v: int(v * 0.35)) for f in FRAMES]

vig = Image.new("L", (W, H), 0)
vd = ImageDraw.Draw(vig)
for i in range(60):
    vd.rectangle([i * 6, i * 9, W - i * 6, H - i * 9], outline=int(150 * (1 - i / 60) ** 2), width=9)
VIG = vig.filter(ImageFilter.GaussianBlur(40))
BLACK = Image.new("RGB", (W, H), (0, 0, 0))

# video clips: (name, source, src_start, t0, t1, fade_t0, fade_t1)
CLIPDIR = os.path.join(OUT, "_clips")
CLIPS = [
    ("b_foule", "B", 80.0, 21.8, 24.4, 21.8, 24.4),
    ("b_beaux", "B", 133.0, 32.5, 35.1, 32.5, 99),
    ("b_chaos", "B", 103.0, 35.1, 36.8, 0, 99),
    ("b_nid", "B", 115.0, 36.8, 38.2, 0, 38.2),
    ("a_evier", "A", 4.4, 46.4, 49.4, 46.4, 99),
    ("a_courses", "A", 12.1, 49.4, 51.4),
    ("a_scooter", "A", 20.3, 51.4, 53.2),
    ("a_boucherie", "A", 23.4, 53.2, 54.7),
    ("a_cuisine", "A", 28.1, 54.7, 56.8),
    ("a_plats", "A", 33.8, 56.8, 58.0, 0, 58.0),
    ("b_beaux2", "B", 132.9, 85.16, 88.3, 85.16, 88.3),
]
def prep_clips():
    srcs = {"A": os.path.join(M, "videos/video_A.mp4"), "B": os.path.join(M, "videos/video_B.mp4")}
    crops = {"A": ("576:735:0:25", 1080, 300), "B": ("504:690:36:42", 900, 500)}
    for name, src, ss, t0, t1 in [c[:5] for c in CLIPS]:
        d = os.path.join(CLIPDIR, name)
        if os.path.isdir(d) and os.listdir(d): continue
        os.makedirs(d, exist_ok=True)
        cr, fw, y = crops[src]
        fc = (f"[0:v]crop={cr},setsar=1,split[a][b];"
              f"[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:2,eq=brightness=-0.28[bg];"
              f"[b]scale={fw}:-2[fg];[bg][fg]overlay=(W-w)/2:{y},fps={FPS}")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", str(t1 - t0 + 0.2),
                        "-i", srcs[src], "-filter_complex", fc, "-q:v", "3", os.path.join(d, "%04d.jpg")], check=True)

# mice dots
random.seed(25)
BOX = (110, 520, 970, 1380)
DOTS = [(random.uniform(BOX[0] + 15, BOX[2] - 15), random.uniform(BOX[1] + 15, BOX[3] - 15),
         random.random(), random.random()) for _ in range(2200)]

# ---------------------------------------------------------------- primitives
def text(d, t, t0, t1, s, y, size=84, w="Black", col=FG, x=W // 2, slide=40, fo=0.25):
    a = env(t, t0, t1, 0.35, fo)
    if a <= 0: return
    dy = (1 - ease((t - t0) / 0.45)) * slide
    d.multiline_text((x, y + dy), s, font=font(w, size), fill=mix(col, a), anchor="mm",
                     align="center", spacing=14)

def captions(d, t):
    for ch in CAPS:
        if ch[0]["start"] - 0.05 <= t <= ch[-1]["end"] + 0.25:
            words = [w["text"] for w in ch]
            f = font("ExtraBold", 54)
            sp = f.getlength(" ")
            widths = [f.getlength(x) for x in words]
            total = sum(widths) + sp * (len(words) - 1)
            x = (W - total) / 2; y = 1700
            pad = 22
            d.rounded_rectangle([x - pad, y - 50, x + total + pad, y + 50], 18, fill=(0, 0, 0))
            for wd, ww in zip(ch, widths):
                active = wd["start"] - 0.03 <= t
                d.text((x, y), wd["text"], font=f, fill=GOLD if active and t <= wd["end"] + 0.15 else (FG if active else (150, 150, 150)), anchor="lm")
                x += ww + sp
            return

def progress(d, t):
    d.rectangle([0, 0, int(W * t / DUR), 8], fill=RED)

# ---------------------------------------------------------------- scenes
pop_pts = [(0, 8), (104, 20), (315, 620), (450, 1500), (560, 2200), (600, 2150), (800, 1700),
           (1100, 1000), (1400, 400), (1600, 100), (1780, 0)]
def pop(x):
    for (a, pa), (b, pb) in zip(pop_pts, pop_pts[1:]):
        if a <= x <= b: return pa + (pb - pa) * (x - a) / (b - a)
    return 0

def chart_pop(d, t, a):
    X0, X1, Y0, Y1 = 120, 980, 1320, 640
    px = lambda x, y: (X0 + (X1 - X0) * x / 1780, Y0 - (Y0 - Y1) * y / 2400)
    d.text((W // 2, 420), "Population de la colonie", font=font("SemiBold", 48), fill=mix(GREY, a), anchor="mm")
    d.line([(X0, Y0), (X1, Y0)], fill=mix(GREY, a), width=3)
    p = ease(t / 5.0); xm = 1780 * p
    xs = list(range(0, int(xm) + 1, 6))
    if len(xs) > 1:
        poly = [px(x, pop(x)) for x in xs]
        d.polygon(poly + [px(xs[-1], 0), px(0, 0)], fill=mix((70, 22, 28), a))
        d.line(poly, fill=mix(RED, a), width=8, joint="curve")
        cx, cy = poly[-1]; d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=mix(RED, a))
        d.text((W // 2, 1440), f"{int(pop(xm)):,}".replace(",", " ") + " souris",
               font=font("Bold", 84), fill=mix(FG, a), anchor="mm")
    for x, lab, c, off in [(0, "8 souris\nau départ", FG, (80, -90)), (560, "pic : 2 200", GOLD, (0, -70)),
                           (600, "dernière\nnaissance", RED, (150, 40)), (1500, "extinction", RED, (40, -150))]:
        if xm >= x:
            aa = ease((xm - x) / 120) * a; X, Y = px(x, pop(x))
            d.multiline_text((X + off[0], Y + off[1]), lab, font=font("SemiBold", 40),
                             fill=mix(c, aa), anchor="mm", align="center")
    d.text((W // 2, 1560), "1968  →  1973", font=font("Medium", 40), fill=mix(GREY, a), anchor="mm")

def colony(d, t, a):
    """t in scene-time seconds since 22.6 (voice-aligned)."""
    T = 22.6 + t
    d.rectangle(BOX, outline=mix(GREY, a), width=4)
    n = len(DOTS)
    if T > 38.2: n = int(n * (1 - ease((T - 38.2) / 4.4)))
    withdraw = ease((T - 24.4) / 3.0) if T > 24.4 else 0
    agit = 1 + (3 if T > 35.1 else 0)
    corner = (BOX[2] - 150, BOX[1] + 150)
    for i, (x, y, r1, r2) in enumerate(DOTS[:n]):
        male = r1 < 0.22
        jx = math.sin(T * 3 * agit + i) * 2.5 * agit; jy = math.cos(T * 2.7 * agit + i * 1.3) * 2.5 * agit
        if male and withdraw:
            tx = corner[0] + (r2 - 0.5) * 220; ty = corner[1] + (r1 / 0.22 - 0.5) * 220
            x = x + (tx - x) * withdraw; y = y + (ty - y) * withdraw
            jx *= 0.2; jy *= 0.2
            col = BLUE
        else:
            col = RED if T > 35.1 and not male else (210, 210, 215)
        rr = 4
        d.ellipse([x + jx - rr, y + jy - rr, x + jx + rr, y + jy + rr], fill=mix(col, a))
    if 32.5 < T < 38.5:
        aa = env(T, 32.5, 38.5) * a
        d.ellipse([corner[0] - 165, corner[1] - 165, corner[0] + 165, corner[1] + 165], outline=mix(GOLD, aa), width=5)
    d.text((BOX[0], BOX[3] + 40), f"{n} souris", font=font("Bold", 44), fill=mix(FG, a), anchor="lm")

def chart_fert(d, t, a):
    bars = [("Chine", 1.0, RED), ("France", 1.6, RED), ("Seuil de\nrenouvellement", 2.1, GOLD)]
    d.text((W // 2, 400), "ENFANTS PAR FEMME", font=font("Black", 84), fill=mix(FG, a), anchor="mm")
    base, maxh, bw, gap = 1360, 780, 220, 90; x0 = (W - (3 * bw + 2 * gap)) // 2
    for i, (lab, v, c) in enumerate(bars):
        p = ease((t - 0.9 * i) / 1.0); h = maxh * v / 2.2 * p; x = x0 + i * (bw + gap)
        if p > 0:
            d.rectangle([x, base - h, x + bw, base], fill=mix(c, a))
            d.text((x + bw / 2, base - h - 60), f"{v * p:.1f}".replace(".", ","), font=font("Bold", 72), fill=mix(FG, a), anchor="mm")
        d.multiline_text((x + bw / 2, base + 70), lab, font=font("SemiBold", 36), fill=mix(FG, a), anchor="mm", align="center")
    if t > 2.6:
        aa = ease((t - 2.6) / 0.6); y = base - maxh * 2.1 / 2.2; xe = x0 + (3 * bw + 2 * gap) * aa
        for xx in range(x0, int(xe), 40): d.line([(xx, y), (min(xx + 22, xe), y)], fill=mix(GOLD, a), width=5)
    d.text((W // 2, 1560), "Sources : BNS Chine 2023 · INSEE 2024 (arrondis)", font=font("Regular", 30), fill=mix(GREY, a), anchor="mm")

def draw_frame(t):
    im = Image.new("RGB", (W, H), BG)
    # --- extraits vidéo
    for c in CLIPS:
        name, src, ss, t0, t1 = c[:5]
        if t0 <= t < t1:
            k = min(int((t - t0) * FPS), len(os.listdir(os.path.join(CLIPDIR, name))) - 1)
            fr = Image.open(os.path.join(CLIPDIR, name, f"{k + 1:04d}.jpg")).convert("RGB")
            a = env(t, c[5], c[6], 0.25, 0.25) if len(c) > 6 else 1
            im = fr if a >= 1 else Image.blend(im, fr, a)
            credit = "Source : @filtremedia (TikTok)" if src == "A" else "Illustration : @sabri.manoubi (TikTok)"
            ImageDraw.Draw(im).text((W - 40, 1805), credit, font=font("Medium", 28), fill=(190, 190, 190), anchor="rm")
    d = ImageDraw.Draw(im)
    # --- S1 hook (0 – 13.3)
    text(d, t, 0.2, 4.7, "1968", 700, 220)
    text(d, t, 2.0, 4.7, "UN PARADIS\nPOUR SOURIS", 1000, 92, col=GOLD)
    text(d, t, 4.96, 9.6, "Nourriture illimitée", 760, 70, "Bold")
    text(d, t, 6.72, 9.6, "Aucun prédateur", 880, 70, "Bold")
    text(d, t, 8.12, 9.6, "Aucune maladie", 1000, 70, "Bold")
    text(d, t, 10.06, 13.2, "4 ANS PLUS TARD…", 820, 92)
    text(d, t, 11.3, 13.2, "PLUS PERSONNE.", 980, 110, col=RED)
    # --- S2 Univers 25 (13.3 – 46.4)
    text(d, t, 13.36, 22.4, "UNIVERS 25", 300, 120, fo=0.4)
    a = env(t, 15.6, 21.8, 0.4, 0.3)
    if a: chart_pop(d, t - 15.6, a)
    a = max(env(t, 24.4, 32.45, 0.4, 0.2), env(t, 38.2, 42.85, 0.3, 0.4))
    if a: colony(d, t - 22.6, a)
    text(d, t, 24.4, 26.1, "LES MÂLES PERDENT LEUR PLACE", 400, 56)
    text(d, t, 26.2, 27.2, "ne se battent plus", 400, 60, "Bold", BLUE)
    text(d, t, 27.24, 28.3, "ne séduisent plus", 400, 60, "Bold", BLUE)
    text(d, t, 28.32, 32.4, "ne protègent plus", 400, 60, "Bold", BLUE)
    text(d, t, 32.5, 35.0, "« LES BEAUX »", 400, 90, col=GOLD)
    text(d, t, 35.1, 38.1, "FEMELLES AGRESSIVES", 400, 64, col=RED)
    text(d, t, 38.2, 41.0, "NAISSANCES  ↓", 400, 80, col=RED)
    text(d, t, 41.0, 42.8, "EXTINCTION", 400, 90, col=RED)
    text(d, t, 42.9, 45.5, "Pas faute de nourriture.", 860, 70, "Bold")
    text(d, t, 44.48, 45.6, "FAUTE DE RÔLE.", 1020, 110, col=GOLD)
    # --- S3 Chine (46.4 – 58)
    text(d, t, 46.48, 48.4, "MAINTENANT,\nREGARDEZ ÇA.", 180, 72)
    text(d, t, 48.5, 53.1, "Chine · 2 mères divorcées", 190, 60, "ExtraBold", GOLD)
    text(d, t, 53.16, 56.8, "L'une travaille.\nL'autre tient la maison.", 190, 58, "ExtraBold")
    text(d, t, 56.88, 58.0, "Rien à redire.", 190, 70)
    # --- S4 commentaires (58 – 72.9)
    text(d, t, 58.0, 60.4, "MAIS DANS LES\nCOMMENTAIRES…", 900, 90)
    sched = [(60.56, "01_on_devrait_toutes"), (62.1, "06_seule_50_50"), (64.2, "05_france_toxicite"),
             (67.5, "02_tellement_soude_19k"), (68.1, "03_mieux_que_galerer_seule"),
             (68.7, "08_seul_50_50_tolerer"), (69.2, "09_nouvelle_ref"), (69.7, "10_hommes_jaloux")]
    if 60.4 <= t <= 72.9:
        shown = [(t0, n) for t0, n in sched if t >= t0]
        y = 1380
        for idx, (t0, n) in enumerate(reversed(shown)):
            c = CARDS[n]; p = ease((t - t0) / 0.35)
            y -= c.height + 26
            x = int(50 + (1 - p) * 900)
            dim = 1.0 if idx == 0 else max(0.35, 0.8 - 0.12 * idx)
            if t > 70.0: dim *= max(0.25, 1 - (t - 70.0) / 1.0)
            cc = c if dim >= 0.999 else Image.blend(Image.new("RGBA", c.size, BG + (255,)), c, dim)
            if y + c.height > 120: im.paste(cc, (x, int(y)), c)
        if t >= 70.08:
            text(d, t, 70.08, 72.9, "« LES HOMMES…\nON N'EN A PLUS\nBESOIN. »", 960, 96, col=RED)
    # --- S5 ma lecture (72.9 – 92.2)
    text(d, t, 73.02, 77.3, "C'EST LÀ QUE\nJ'AI FAIT LE LIEN.", 700, 84)
    text(d, t, 74.96, 77.3, "S'entraider n'est pas le problème.", 1000, 48, "SemiBold", GREY)
    text(d, t, 77.36, 85.1, "LE MESSAGE ENVOYÉ\nAUX HOMMES :", 520, 64, "ExtraBold", GREY)
    text(d, t, 80.6, 85.1, "PROBLÈME", 800, 120, col=RED)
    text(d, t, 82.04, 85.1, "TOXIQUE", 960, 120, col=RED)
    text(d, t, 83.36, 85.1, "EN OPTION", 1120, 120, col=RED)
    text(d, t, 85.16, 89.2, "UNIVERS 25 :\nles mâles sans place\nse retirent.", 290, 62, col=BLUE)
    text(d, t, 89.32, 92.1, "Plus de couples.", 720, 76, "ExtraBold")
    text(d, t, 90.12, 92.1, "Plus de familles.", 860, 76, "ExtraBold")
    text(d, t, 90.93, 92.1, "Plus de naissances.", 1000, 76, "ExtraBold", RED)
    # --- S6 fécondité (92.2 – 101.7)
    a = env(t, 92.2, 101.7, 0.4, 0.4)
    if a: chart_fert(d, t - 92.4, a)
    # --- S7 conclusion
    text(d, t, 101.82, 109.2, "PAS FAUTE DE\nRESSOURCES.", 700, 96)
    text(d, t, 105.2, 109.2, "Chacun a cessé de trouver\nsa place auprès de l'autre.", 960, 54, "SemiBold", GOLD)
    text(d, t, 109.36, 113.8, "HOMMES  ·  FEMMES", 760, 84)
    text(d, t, 110.93, 113.8, "Qui a gagné ?", 900, 72, "Bold", GREY)
    text(d, t, 115.68, 123, "ET SI ON REJOUAIT\nL'EXPÉRIENCE…", 760, 92, fo=1.5)
    text(d, t, 118.56, 123, "…SANS LE SAVOIR ?", 980, 100, col=RED, fo=1.5)
    if t < 119.7: captions(d, t)
    progress(d, t)
    im = Image.composite(BLACK, im, VIG)
    if t > 121.5: im = Image.blend(im, BLACK, min(1, (t - 121.5) / 1.5))
    if t < 0.3: im = Image.blend(BLACK, im, t / 0.3)
    return im

def render_chunk(args):
    i0, i1, path = args
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "19", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(draw_frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    return path

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    tmp = os.path.join(OUT, "_chunks"); os.makedirs(tmp, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        prep_clips()
        for s in sys.argv[2:]:
            draw_frame(float(s)).save(os.path.join(tmp, f"still_{s}.png"))
        sys.exit()
    prep_clips()
    N = int(DUR * FPS); K = 8
    jobs = [(N * k // K, N * (k + 1) // K, os.path.join(tmp, f"c{k}.mp4")) for k in range(K)]
    with Pool(4) as pool: parts = pool.map(render_chunk, jobs)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    silent = os.path.join(tmp, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    voice = os.path.join(M, "audio/voix_off_B.mp3"); music = os.path.join(M, "audio/musique_tension.mp3")
    fc = ("[2:a]atempo=0.9,volume=0.55,afade=t=out:st=119:d=4[m];"
          "[1:a]asplit=2[v][sc];[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[md];"
          "[md][v]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", voice, "-i", music,
                    "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-t", str(DUR), os.path.join(OUT, "univers25_apercu_v2.mp4")], check=True)
    print("OK", os.path.join(OUT, "univers25_apercu_v2.mp4"))
