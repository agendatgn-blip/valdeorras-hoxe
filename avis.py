"""Workflow 2 · Avís del matí: envia a l'editor el top 5 de notícies noves, cadascuna amb botons
per escollir-la (✅ Publicar) o descartar-la (❌ Descartar). Les tries les llegeix produccio.py."""
from datetime import datetime, timedelta, timezone

from common import chat_editor, notion_query, tg_botons, tg_text, txt

TOP = 5


def main():
    des_de = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    r = notion_query({"page_size": TOP,
                      "filter": {"and": [{"property": "Estat", "select": {"equals": "Nova"}},
                                         {"timestamp": "created_time", "created_time": {"on_or_after": des_de}}]},
                      "sorts": [{"property": "Puntuació", "direction": "descending"}]})
    editor = chat_editor()
    if not r:
        tg_text("☀️ Bo día! Hoxe non entrou ningunha noticia nova de Valdeorras.", chat=editor)
        return
    tg_text(f"☀️ Valdeorras Hoxe · as {len(r)} mellores noticias do día.\n"
            "Preme ✅ Publicar nas que queiras converter en post 👇", chat=editor)
    for i, p in enumerate(r, 1):
        pid = p["id"].replace("-", "")
        estrelles = "⭐" * int(txt(p, "Puntuació") or 0)
        text = (f"{i}. {txt(p, 'Títol')}\n"
                f"{txt(p, 'Mitjà')} · {estrelles}\n\n"
                f"{txt(p, 'Resum')}\n\n"
                f"{txt(p, 'Enllaç')}")
        tg_botons(text, [[("✅ Publicar", f"e:{pid}"), ("❌ Descartar", f"d:{pid}")]], chat=editor)
    print(f"Enviades {len(r)} notícies a l'editor")


if __name__ == "__main__":
    main()
