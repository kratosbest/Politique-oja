"""Épisode 2 — « Il a fait quoi ? » (affaire Sagar Coly, Oulampane).

Réutilise le moteur de compose_v3.py (rendu image par image, effets, sous-titres)
avec une nouvelle timeline. Usage : python3 montage/compose_ep2.py [stills t ...]
"""
import json, os, subprocess, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose_v3 as E
from PIL import Image, ImageDraw, ImageFilter

M = E.M
E.SRC = {"N": os.path.join(M, "ep2/narration_ep2.mp3")}
d = json.load(open(os.path.join(M, "ep2/narration_ep2_mots.json")))
E.WORDS = {"N": [(w["w"].strip(), w["s"], w["e"]) for s in d for w in s["words"]]}
E.CREDIT = {}
T, S = E.T, E.S
FG, RED, GOLD, GREY = E.FG, E.RED, E.GOLD, E.GREY

# comment cards (ep2)
def _card(name, width=1040):
    im = Image.open(os.path.join(M, "ep2/commentaires", name + ".png")).convert("RGB")
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 26, fill=255)
    return im, mask
CARDS2 = {n[:-4]: _card(n[:-4]) for n in sorted(os.listdir(os.path.join(M, "ep2/commentaires")))}

_orig = E.render_spec
def render_spec(spec, s, t, st, a0, p):
    if spec[0] == "cardlist":     # ("cardlist", [(time, name), ...], background image)
        im = E.kb(spec[2], p, "in").filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * .35))
        shown = [(t0, n) for t0, n in spec[1] if st >= t0]
        y = 1400
        for idx, (t0, n) in enumerate(reversed(shown)):
            c, mask = CARDS2[n]; q = E.ease((st - t0) / 0.3); y -= c.height + 20
            if y < 300: break
            cc = c if idx == 0 else Image.blend(Image.new("RGB", c.size, E.BG), c, max(0.35, 0.85 - 0.12 * idx))
            im.paste(cc, (int(20 + (1 - q) * 900), int(y)), mask)
        return im, ()
    im, mods = _orig(spec, s, t, st, a0, p)
    if "flip" in mods: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im, mods
E.render_spec = render_spec

R1 = [(27.3, "01_va_bien"), (28.6, "02_pas_blessee"), (31.1, "03_il_a_fait_quoi"), (32.2, "11_truc_horrible"),
      (33.3, "07_les_hommes_coeur"), (33.9, "13_dabord_fait_quoi"), (34.4, "05_hommes_cruels")]
R2 = [(59.4, "04_quoi_justifie_meurtre"), (60.3, "06_on_vient_de_tuer"), (61.0, "15_ca_fait_peur"),
      (62.2, "12_si_cetait_lhomme"), (63.0, "14_ton_garcon"), (63.8, "08_sensibilite")]

MAIN = S("N", "N", 0.0, 103.5,
    vis=[(0.0, 4.4, ("img", "15_maison_nuit", "in")), (4.4, 10.7, ("img", "10_telephones", "in", "dark", "g")),
         (10.7, 14.1, ("img", "ep2_photo_maire", "in", "g")), (14.1, 18.6, ("img", "15_maison_nuit", "fast", "g")),
         (18.6, 22.1, ("img", "ep2_photo_maire", "out", "dark")), (22.1, 25.4, ("img", "16_bougie", "in", "g")),
         (25.4, 35.8, ("cardlist", R1, "10_telephones")),
         (35.8, 37.6, ("black",)), (37.6, 43.0, ("img", "15_maison_nuit", "in", "flip", "dark", "g")), (43.0, 45.9, ("black",)),
         (45.9, 50.1, ("cardlist", [(46.1, "17_roles_inverses")], "17_balance")),
         (50.1, 56.8, ("img", "17_balance", "in", "g")),
         (56.8, 66.4, ("cardlist", R2, "10_telephones")),
         (66.4, 74.3, ("img", "10_telephones", "left", "g")), (74.3, 77.9, ("img", "09_homme_seul", "in", "dark")),
         (77.9, 83.4, ("kling", "foule", "02_foule", "dark", "g")), (83.4, 88.0, ("img", "09_homme_seul", "fast")),
         (88.0, 99.1, ("img", "16_bougie", "in", "g")), (99.1, 103.5, ("img", "16_bougie", "out", "dark"))],
    txt=[T(0.0, 4.3, "UN HOMME MEURT\nBRÛLÉ VIF…", 760, 120), T(2.4, 4.3, "DANS SON SOMMEIL.", 980, 84, col=GOLD),
         T(4.5, 7.8, "LA PREMIÈRE QUESTION\nDE BEAUCOUP…", 760, 84, "ExtraBold", GREY),
         T(7.9, 10.7, "« IL A\nFAIT QUOI ? »", 860, 170, col=RED, st="glitch"),
         T(10.8, 14.0, "SÉNÉGAL · OULAMPANE", 250, 56, "Black", GOLD, "label"),
         T(11.7, 14.0, "SAGAR COLY · MAIRE", 1270, 70),
         T(15.0, 18.5, "ASPERGÉ D'ESSENCE\nPENDANT SON SOMMEIL", 760, 92),
         T(18.6, 22.0, "SON ÉPOUSE\nINTERPELLÉE", 760, 110, col=GOLD),
         T(20.3, 22.0, "présumée innocente jusqu'au jugement", 980, 44, "SemiBold", FG),
         T(22.2, 25.4, "IL A SUCCOMBÉ\nÀ SES BLESSURES.", 760, 104),
         T(22.2, 25.4, "Sources : Seneweb · Pulse · Senego · Korhogo Times", 1820, 30, "Medium", GREY, "label"),
         T(25.5, 27.2, "REGARDEZ\nLES RÉACTIONS…", 300, 90, col=GOLD),
         T(35.9, 37.5, "INVERSEZ\nLES RÔLES.", 860, 150, col=GOLD),
         T(37.7, 40.1, "UN HOMME BRÛLE SA FEMME\nPENDANT QU'ELLE DORT…", 760, 76, "ExtraBold"),
         T(40.2, 43.0, "« ELLE A\nFAIT QUOI ? »", 860, 150, col=RED),
         T(43.1, 45.9, "PERSONNE.", 860, 190, col=FG),
         T(50.2, 52.8, "C'EST VRAI.\nET C'ÉTAIT TOUT AUSSI INJUSTE.", 700, 70, "ExtraBold"),
         T(52.9, 56.8, "RIEN NE JUSTIFIE\nUN MEURTRE.", 700, 110, col=GOLD),
         T(54.5, 56.8, "NI DANS UN SENS…\nNI DANS L'AUTRE.", 1000, 72, "ExtraBold"),
         T(57.0, 59.3, "D'AUTRES VOIX\nS'ÉLÈVENT", 300, 90, col=GOLD),
         T(63.5, 66.4, "+ DE 6 000 J'AIME", 300, 90, col=GOLD),
         T(66.6, 69.1, "UN DISCOURS RÉPÉTÉ\nEN BOUCLE…", 760, 92),
         T(69.2, 70.8, "« L'HOMME EST\nLE PROBLÈME »", 760, 110, col=RED, st="glitch"),
         T(70.9, 72.9, "ON NE VOIT PLUS\nLA VICTIME.", 760, 110),
         T(73.0, 74.3, "ON CHERCHE\nSA FAUTE.", 760, 120, col=GOLD),
         T(74.4, 77.9, "COMME S'IL L'AVAIT\nMÉRITÉ.", 760, 110, col=RED),
         T(78.2, 81.0, "UNIVERS 25", 760, 160, st="glitch"),
         T(81.1, 83.4, "UNE SOCIÉTÉ QUI NE VOIT\nPLUS LE RÔLE DE L'HOMME", 760, 72, "ExtraBold"),
         T(83.6, 84.8, "AUJOURD'HUI,\nC'EST PIRE :", 760, 110, col=GOLD),
         T(84.9, 88.0, "ON NE LE VOIT MÊME\nPLUS COMME UNE\nVICTIME.", 760, 100, col=RED),
         T(88.2, 89.8, "UN HOMME\nEST MORT.", 760, 140), T(89.9, 92.0, "UNE FAMILLE\nEST EN DEUIL.", 760, 120, col=GOLD),
         T(92.2, 97.2, "COMMENT EN EST-ON ARRIVÉ\nÀ TROUVER DES EXCUSES…", 760, 74, "ExtraBold"),
         T(97.3, 99.1, "…À ÇA ?", 960, 170, col=RED),
         T(99.3, 103.5, "DONNEZ VOTRE AVIS\nEN COMMENTAIRE", 760, 96, col=GOLD),
         T(100.3, 103.5, "En mémoire de Sagar Coly", 1000, 46, "SemiBold", FG)],
    sfx=[(0.0, "heartbeat", .9), (7.9, "impact", 1.0), (7.9, "glitch", .6), (10.7, "whoosh", .6), (14.1, "glitch", .5),
         (22.1, "heartbeat", .7), (25.4, "whoosh", .6), (35.8, "impact", .8), (37.6, "glitch", .5), (40.2, "impact", .7),
         (43.1, "impact", 1.0), (45.9, "whoosh", .5), (52.9, "impact", .7), (56.8, "whoosh", .6), (66.4, "glitch", .5),
         (69.2, "impact", .8), (74.3, "heartbeat", .7), (77.9, "glitch", .7), (78.2, "impact", .8), (84.9, "impact", .9),
         (88.0, "whoosh", .5), (97.3, "impact", 1.0), (99.1, "heartbeat", .6)])
E.SEGS = [MAIN]
t = 0.0
for s in E.SEGS:
    s["t0"] = t; t += s["dur"]; s["t1"] = t; t += s["gap"]
E.DUR = t + 0.3
E.SFX_EVENTS = [(s["t0"] + ta - s["a"], n, g) for s in E.SEGS for (ta, n, g) in s["sfx"]]
E.IMPACTS = [x for x, n, g in E.SFX_EVENTS if n == "impact"]
E.GLITCHES = [x for x, n, g in E.SFX_EVENTS if n == "glitch"]

def build_audio(path, music_offset=112.0):
    ins = ["-i", E.SRC["N"]]; fc = ["[0:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit=2[voice][sc]"]; sl = []; sf = {}
    for j, (tt, name, g) in enumerate(E.SFX_EVENTS):
        fname = {"glitch": "transition"}.get(name, name)
        if name not in sf: ins += ["-i", os.path.join(M, "audio/sfx", fname + ".mp3")]; sf[name] = len(ins) // 2 - 1
        dl = int(max(0, tt) * 1000)
        fc.append(f"[{sf[name]}:a]volume={g * 0.8},aformat=sample_rates=44100:channel_layouts=stereo,adelay={dl}|{dl}[s{j}]"); sl.append(f"[s{j}]")
    ins += ["-i", os.path.join(M, "audio/musique_v3.mp3")]; mus = len(ins) // 2 - 1
    fc.append(f"[{mus}:a]atrim=start={music_offset},asetpts=PTS-STARTPTS,volume=0.5,afade=t=in:d=1.5,"
              f"afade=t=out:st={E.DUR - 3:.2f}:d=3,aformat=sample_rates=44100:channel_layouts=stereo[m]")
    fc.append("[m][sc]sidechaincompress=threshold=0.025:ratio=8:attack=15:release=350[md]")
    fc.append(f"[voice][md]{''.join(sl)}amix=inputs={2 + len(sl)}:normalize=0:duration=longest,"
              f"loudnorm=I=-14:TP=-1.5:LRA=11,apad=whole_dur={E.DUR:.2f},atrim=0:{E.DUR:.2f}[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(fc), "-map", "[a]",
                    "-c:a", "aac", "-b:a", "192k", path], check=True)

if __name__ == "__main__":
    E.prep()
    tmp = os.path.join(E.OUT, "_chunks_ep2"); os.makedirs(tmp, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for x in sys.argv[2:]: E.draw_frame(float(x)).save(os.path.join(tmp, f"still_{float(x):07.2f}.png"))
        print("DUR", E.DUR); sys.exit()
    audio = os.path.join(tmp, "audio.m4a"); build_audio(audio)
    N = int(E.DUR * E.FPS); K = 4
    jobs = [(N * k // K, N * (k + 1) // K, os.path.join(tmp, f"c{k}.mp4")) for k in range(K)]
    with Pool(4) as pool: pool.map(E.render_chunk, jobs)
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{j[2]}'\n" for j in jobs))
    silent = os.path.join(tmp, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    for name, crf, mr in [("HQ", 26, "7M"), ("light", 29, "2.8M")]:
        out = os.path.join(E.OUT, f"ep2_il_a_fait_quoi_x125_{name}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", audio, "-map", "0:v", "-map", "1:a",
                        "-filter:v", "setpts=PTS/1.25", "-filter:a", "atempo=1.25", "-c:v", "libx264", "-preset", "medium",
                        "-crf", str(crf), "-maxrate", mr, "-bufsize", "12M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", out], check=True)
    print("OK", E.DUR)
