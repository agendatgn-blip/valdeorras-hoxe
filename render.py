"""Dibuixa la imatge del post (1080x1350) amb la marca de Valdeorras Hoxe."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

F = Path(__file__).parent / "fonts"
PISSARRA, GODELLO, CREMA, VERMELL = "#1E262B", "#E2C044", "#F3EEE3", "#E0483B"
W, H, PAD = 1080, 1350, 72


def archivo(size, weight):
    f = ImageFont.truetype(str(F / "Archivo.ttf"), size)
    try:
        f.set_variation_by_axes([weight, 100])  # pes, amplada
    except Exception:
        pass
    return f


def anton(size):
    return ImageFont.truetype(str(F / "Anton-Regular.ttf"), size)


def tracked(d, xy, text, font, fill, tracking):
    """Text amb espaiat entre lletres. Retorna l'amplada."""
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + tracking
    return x - xy[0] - tracking


def wrap(d, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=font) <= width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_post(titular, etiqueta, font_text, out_path):
    img = Image.new("RGB", (W, H), PISSARRA)
    d = ImageDraw.Draw(img)

    # Capçalera: VALDEORRAS HOXE + punt vermell
    hoxe = anton(52)
    base_y = PAD + 46
    vw = tracked(d, (PAD, base_y - 30), "VALDEORRAS", archivo(30, 800), CREMA, 6)
    d.text((PAD + vw + 14, base_y), "HOXE", font=hoxe, fill=GODELLO, anchor="ls")
    d.ellipse((W - PAD - 22, PAD + 18, W - PAD, PAD + 40), fill=VERMELL)

    # Peu: barra, font i usuari
    peu_y = H - PAD
    d.text((PAD, peu_y), f"Fonte: {font_text}"[:48], font=archivo(32, 500), fill=CREMA, anchor="ls")
    d.text((W - PAD, peu_y), "@valdeorrashoxe", font=archivo(30, 800), fill=GODELLO, anchor="rs")
    barra_y = peu_y - 40 - 36 - 12
    d.rounded_rectangle((PAD, barra_y, PAD + 140, barra_y + 12), radius=6, fill=GODELLO)

    # Titular: la mida baixa fins que hi cap
    zona_top, zona_bot, ample = PAD + 110, barra_y - 50, W - 2 * PAD
    tag_font = archivo(34, 800)
    for size in range(116, 60, -4):
        f = anton(size)
        lines = wrap(d, titular, f, ample)
        lh = int(size * 1.04)
        alt = 34 + 36 + lh * len(lines)
        if alt <= zona_bot - zona_top and len(lines) <= 5:
            break
    y = zona_top + (zona_bot - zona_top - alt) // 2
    tracked(d, (PAD, y), etiqueta.upper(), tag_font, GODELLO, 6)
    y += 34 + 36
    for line in lines:
        d.text((PAD, y), line, font=f, fill=CREMA)
        y += lh

    img.save(out_path, "PNG", optimize=True)
    return out_path


def _capcalera(d, img=None):
    """VALDEORRAS HOXE + punt vermell a dalt."""
    base_y = PAD + 46
    vw = tracked(d, (PAD, base_y - 30), "VALDEORRAS", archivo(30, 800), CREMA, 6)
    d.text((PAD + vw + 14, base_y), "HOXE", font=anton(52), fill=GODELLO, anchor="ls")
    d.ellipse((W - PAD - 22, PAD + 18, W - PAD, PAD + 40), fill=VERMELL)


def _foto_fons(foto_bytes):
    """Retalla la foto a 1080x1350 (com 'cover') i la fosqueja per sota perquè es llegeixi el titular."""
    from io import BytesIO
    try:
        f = Image.open(BytesIO(foto_bytes)).convert("RGB")
    except Exception:
        return None
    if f.width < 400 or f.height < 300:
        return None
    esc = max(W / f.width, H / f.height)
    f = f.resize((round(f.width * esc), round(f.height * esc)), Image.LANCZOS)
    x, y = (f.width - W) // 2, (f.height - H) // 3  # una mica cap amunt: hi solen haver les cares
    f = f.crop((x, y, x + W, y + H))
    # Degradat: lleuger a dalt (capçalera) i fort a baix (titular)
    col = Image.new("L", (1, H))
    for yy in range(H):
        t = yy / H
        if t < 0.2:
            a = int(160 - 120 * t / 0.2)
        elif t < 0.35:
            a = 40
        else:
            a = int(40 + (235 - 40) * min(1, (t - 0.35) / 0.4))
        col.putpixel((0, yy), a)
    capa = col.resize((W, H))
    fosc = Image.new("RGB", (W, H), PISSARRA)
    return Image.composite(fosc, f, capa)


def render_portada(titular, etiqueta, font_text, foto_bytes, out_path):
    """Imatge 1: titular sobre la foto de la notícia (si no n'hi ha, fons pissarra)."""
    img = _foto_fons(foto_bytes) if foto_bytes else None
    amb_foto = img is not None
    if not amb_foto:
        img = Image.new("RGB", (W, H), PISSARRA)
    d = ImageDraw.Draw(img)
    _capcalera(d)

    peu_y = H - PAD
    d.text((PAD, peu_y), (f"Foto e fonte: {font_text}" if amb_foto else f"Fonte: {font_text}")[:48],
           font=archivo(30, 500), fill=CREMA, anchor="ls")
    d.text((W - PAD, peu_y), "DESLIZA  →", font=archivo(30, 800), fill=GODELLO, anchor="rs")

    # Titular a la part de baix, alineat per sota
    zona_bot, ample = peu_y - 70, W - 2 * PAD
    tag_font = archivo(34, 800)
    for size in range(120, 60, -4):
        f = anton(size)
        lines = wrap(d, titular.upper(), f, ample)
        lh = int(size * 1.06)
        if len(lines) <= 5 and lh * len(lines) <= 640:
            break
    y = zona_bot - lh * len(lines)
    d.rounded_rectangle((PAD, y - 34 - 40, PAD + 140, y - 34 - 28), radius=6, fill=GODELLO)
    tracked(d, (PAD, y - 34 - 10), etiqueta.upper(), tag_font, GODELLO, 6)
    for line in lines:
        d.text((PAD, y), line, font=f, fill=CREMA)
        y += lh
    img.save(out_path, "PNG", optimize=True)
    return out_path


def render_hype(hype, dades, out_path):
    """Imatge 2: o gancho (por que che importa) + cando/onde se a noticia o di."""
    img = Image.new("RGB", (W, H), PISSARRA)
    d = ImageDraw.Draw(img)
    _capcalera(d)
    tag = archivo(32, 800)
    tw = d.textlength("O QUE TES QUE SABER", font=tag) + 6 * 18
    d.rounded_rectangle((PAD, 210, PAD + tw + 44, 210 + 64), radius=8, fill=GODELLO)
    tracked(d, (PAD + 22, 210 + 14), "O QUE TES QUE SABER", tag, PISSARRA, 6)

    zona_top, zona_bot, ample = 330, 940, W - 2 * PAD
    for size in range(66, 36, -2):
        f = archivo(size, 700)
        lines = wrap(d, hype, f, ample)
        lh = int(size * 1.28)
        if lh * len(lines) <= zona_bot - zona_top:
            break
    y = zona_top
    for line in lines:
        d.text((PAD, y), line, font=f, fill=CREMA)
        y += lh

    y = max(y + 50, 980)
    for etiqueta, valor in dades or []:
        if not valor:
            continue
        d.text((PAD, y), etiqueta.upper(), font=archivo(28, 800), fill=GODELLO)
        vl = wrap(d, valor, archivo(34, 500), ample - 190)[:2]
        yy = y - 4
        for x in vl:
            d.text((PAD + 190, yy), x, font=archivo(34, 500), fill=CREMA)
            yy += 44
        y = max(y + 60, yy + 14)

    peu_y = H - PAD
    d.rounded_rectangle((PAD, peu_y - 88, PAD + 140, peu_y - 76), radius=6, fill=GODELLO)
    d.text((PAD, peu_y), "Noticias da comarca, cada día", font=archivo(32, 500), fill=CREMA, anchor="ls")
    d.text((W - PAD, peu_y), "@valdeorrashoxe", font=archivo(30, 800), fill=GODELLO, anchor="rs")
    img.save(out_path, "PNG", optimize=True)
    return out_path


if __name__ == "__main__":
    import sys
    foto = open(sys.argv[1], "rb").read() if len(sys.argv) > 1 else None
    render_portada("O turismo estranxeiro dispara un 127 % en Valdeorras", "O BARCO · TURISMO",
                   "La Región", foto, "proba1.png")
    render_hype("Os visitantes de fóra de España case se duplicaron este ano na comarca. "
                "Máis movemento para adegas, aloxamentos e restaurantes de Valdeorras.",
                [("Cando", "Este verán"), ("Onde", "Comarca de Valdeorras")], "proba2.png")
    print("proba1.png e proba2.png feitas")
