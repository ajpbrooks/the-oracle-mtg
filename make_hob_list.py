import json, collections
cards = json.load(open("oracle_cards.json", encoding="utf-8"))
hob = [c for c in cards if c.get("set") == "hob"]
def txt(c):
    if c.get("oracle_text") is not None:
        return c["oracle_text"]
    if "card_faces" in c:
        return "\n//\n".join((f.get("name","") + ": " + f.get("oracle_text","")) for f in c["card_faces"])
    return ""
hob = [c for c in hob if not c.get("type_line","").startswith("Basic Land")]
hob.sort(key=lambda c: c.get("name",""))
out = ["# The Hobbit (HOB) - card list + oracle text (source: local oracle_cards.json, 2026-08-06; %d cards; basic lands excluded)\n" % len(hob)]
for c in hob:
    out.append("## %s - %s - %s [%s]" % (c.get("name","?"), c.get("mana_cost","") or "-", c.get("type_line","?"), c.get("rarity","?")))
    t = txt(c).strip()
    out.append(t if t else "(no rules text)")
    out.append("")
open("hob_card_list_for_grok_2026-08-06.md", "w", encoding="utf-8").write("\n".join(out))
print("HOB cards written:", len(hob))
print("by rarity:", dict(collections.Counter(c.get("rarity") for c in hob)))
