"""Workflow 3 · Producció.
1) Llegeix els botons que l'editor ha premut a Telegram (✅ Publicar / ❌ Descartar) i ho passa a Notion.
2) Per a cada notícia "Escollida", la IA escriu titular, text i copy en gallec (amb SEO, GEO i AEO),
   es dibuixa la imatge, passa a "Per aprovar" i t'arriba per Telegram llesta per publicar."""
import json
import os
from pathlib import Path

from common import (_tg, article_image, article_text, chat_editor, chat_principal, gemini_json, notion_get,
                    notion_query, notion_update, rich, tg_album, tg_document, tg_text, txt)
from config import NOM_COMPLET, TEMA_GL
from render import render_hype, render_portada

PROMPT = """Eres redactor de Valdeorras Hoxe, medio dixital de noticias locais da comarca de Valdeorras (Ourense, Galicia).
Escribe SEMPRE en galego normativo (RAG), claro e próximo, tratando de ti. Sen castelanismos. Topónimos oficiais.
NON inventes nada: nin datas, nin cifras, nin nomes que non estean na noticia. Reescribe, non copies frases.

Responde SÓ cun JSON con estas claves:
- titular: titular para a imaxe, máximo 70 caracteres, directo, sen punto final.
- texto: 2-3 frases que contan o esencial. A primeira responde quen, que e onde (AEO).
- hype: texto da segunda imaxe do carrusel, máximo 240 caracteres: 2 frases que contan o máis interesante e por que lle importa a quen vive en Valdeorras. Con datos concretos da noticia, sen exclamacións nin frases baleiras. NON repitas nin parafrasees o titular: quen le isto xa viu o titular na primeira imaxe, así que comeza directamente polo dato novo (a causa, o contexto, a consecuencia ou o detalle máis curioso).
- lugar: lugar concreto onde pasa, se a noticia o di (ex. "Paseo do Malecón"); se non, "".
- cando: data ou hora do evento SÓ se a noticia a di (ex. "sábado 14 de xuño"); se non, "".
- emoji: un emoji que represente o tema.
- gancho: primeira liña do copy, curta, despois do nome do municipio (ex. "a Feira do Viño cambia de sitio").
- pregunta: unha pregunta curta para que a xente comente.
- hashtags: lista de 3 a 5 hashtags sen espazos; sempre #Valdeorras e o do municipio se existe (#OBarcoDeValdeorras, #ARúa...), e #Ourense.
- alt: texto alternativo da imaxe: "Titular de Valdeorras Hoxe: <titular>, <municipio completo> (Ourense)."

MUNICIPIO: {municipi}
TEMA: {tema}
MEDIO ORIXINAL: {mitja}
TITULAR ORIXINAL: {titol}
RESUMO: {resum}
TEXTO ORIXINAL: {cos}"""


def copy_de(ia, municipi_complet, mitja):
    linia_lloc = ", ".join(x for x in [ia.get("lugar"), f"{municipi_complet} (Ourense)"] if x)
    if ia.get("cando"):
        linia_lloc += f" · 📅 {ia['cando']}"
    tags = " ".join(ia.get("hashtags", [])[:5])
    return (f"{ia.get('emoji', '📰')} {municipi_complet}: {ia.get('gancho', '')}\n\n"
            f"{ia.get('texto', '')}\n\n"
            f"📍 {linia_lloc}\n\n"
            f"{ia.get('pregunta', '')} 👇\n\n"
            f"📰 Fonte: {mitja}\n"
            f"Valdeorras Hoxe · noticias da comarca de Valdeorras\n\n"
            f"{tags}")


def llegeix_tries():
    """Processa els botons premuts i els /start pendents a Telegram (Telegram els guarda 24 h)."""
    r = _tg("getUpdates", data={"timeout": 0, "allowed_updates": json.dumps(["callback_query", "message"])})
    if not r or not r.get("ok") or not r.get("result"):
        return
    updates = r["result"]
    permesos = {str(c) for c in (chat_principal(), chat_editor()) if c}
    for u in updates:
        m = u.get("message")
        if m and (m.get("text") or "").startswith("/start"):
            tg_text(f"Ola! O teu número de chat é: {m['chat']['id']}\n"
                    "Pásallo a quen xestiona Valdeorras Hoxe.", chat=m["chat"]["id"])
            print("/start de", m["chat"]["id"])
            continue
        cq = u.get("callback_query")
        if not cq:
            continue
        qui, dada = str(cq["from"]["id"]), cq.get("data") or ""
        if qui not in permesos or ":" not in dada:
            print("Botó ignorat (persona no autoritzada o dada estranya):", qui)
            continue
        accio, pid = dada.split(":", 1)
        try:
            estat = txt(notion_get(pid), "Estat")
        except Exception as e:
            print("No trobo la notícia a Notion:", pid, e)
            continue
        if estat in ("Nova", "Escollida", "Descartada"):
            nou = "Escollida" if accio == "e" else "Descartada"
            notion_update(pid, {"Estat": {"select": {"name": nou}}})
            resposta = "✅ Escollida: o post está en camiño" if nou == "Escollida" else "❌ Descartada"
        else:
            resposta = f"Esta xa está en «{estat}»"
        print("Botó:", resposta, pid)
        _tg("answerCallbackQuery", data={"callback_query_id": cq["id"], "text": resposta})
        msg = cq.get("message")
        if msg:
            _tg("editMessageText", data={"chat_id": msg["chat"]["id"], "message_id": msg["message_id"],
                                         "text": (msg.get("text", "") + "\n\n" + resposta)[:4000],
                                         "disable_web_page_preview": True})
    # Confirma a Telegram que ja estan llegits, perquè no es tornin a processar
    _tg("getUpdates", data={"offset": updates[-1]["update_id"] + 1, "timeout": 0})


def main():
    repo = os.environ.get("GITHUB_REPOSITORY", "USUARI/valdeorras-hoxe")
    llegeix_tries()
    pagines = notion_query({"page_size": 10, "filter": {"property": "Estat", "select": {"equals": "Escollida"}}})
    print(f"{len(pagines)} notícies escollides")
    for p in pagines:
        pid = p["id"]
        municipi = txt(p, "Municipi") or "Comarca"
        tema = txt(p, "Tema") or ""
        mitja = txt(p, "Mitjà") or "medio local"
        enllac = txt(p, "Enllaç")
        dades = dict(municipi=municipi, tema=tema, mitja=mitja, titol=txt(p, "Títol"),
                     resum=txt(p, "Resum"), cos=article_text(enllac) or "(non dispoñible)")
        try:
            ia = gemini_json(PROMPT.format(**dades))
        except Exception as e:
            tg_text(f"⚠️ Non puiden xerar o post de: {dades['titol']}\n{e}")
            continue

        municipi_complet = NOM_COMPLET.get(municipi, "Valdeorras")
        etiqueta = f"{municipi_complet if municipi != 'Comarca' else 'Valdeorras'} · {TEMA_GL.get(tema, 'ACTUALIDADE')}"
        if len(etiqueta) > 34:
            etiqueta = f"{municipi if municipi != 'Comarca' else 'Valdeorras'} · {TEMA_GL.get(tema, 'ACTUALIDADE')}"
        img_path = Path("images") / f"{pid}.png"
        img2_path = Path("images") / f"{pid}_2.png"
        foto = article_image(enllac)
        print("  foto da noticia:", "si" if foto else "non (fondo liso)")
        render_portada(ia.get("titular") or dades["titol"], etiqueta, mitja, foto, img_path)
        lloc = ", ".join(x for x in [ia.get("lugar"), municipi_complet] if x)
        render_hype(ia.get("hype") or ia.get("texto", ""), [("Cando", ia.get("cando", "")), ("Onde", lloc)], img2_path)
        copy = copy_de(ia, municipi_complet, mitja)

        notion_update(pid, {
            "Titular GL": rich(ia.get("titular")),
            "Text GL": rich(ia.get("texto")),
            "Copy": rich(copy + "\n\n[ALT] " + ia.get("alt", "")),
            "Imatge": {"url": f"https://raw.githubusercontent.com/{repo}/main/images/{pid}.png"},
            "Estat": {"select": {"name": "Per aprovar"}},
        })
        # Al teu xat: les 2 imatges juntes a qualitat completa, copy sol (per copiar i enganxar) i text alternatiu
        r = tg_album([img_path, img2_path], f"📲 Listo para publicar (carrusel de 2) · {ia.get('titular', '')}")
        if not r or not r.get("ok"):
            tg_document(img_path, f"📲 1/2 · {ia.get('titular', '')}")
            tg_document(img2_path, "📲 2/2")
        tg_text(copy)
        if ia.get("alt"):
            tg_text("Texto alternativo (Instagram → Configuración avanzada → Accesibilidad):\n" + ia["alt"])
        print("Fet:", ia.get("titular"))


if __name__ == "__main__":
    main()
