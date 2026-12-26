"""Tests de Sur la nappe (Chrome simulé, faux Firebase). TAPIS=chemin de l'index.html de Sous le tapis pour l'aller-retour."""
import asyncio, os, pathlib, json, re
from playwright.async_api import async_playwright
R = pathlib.Path(__file__).resolve().parent.parent
FAUX = (R / "tests/faux-firebase.js").read_text(encoding="utf8")
TAPIS = os.environ.get("TAPIS", str(R.parent / "listes-sous-le-tapis/index.html"))
FAUXT = (pathlib.Path(TAPIS).parent / "tests/faux-firebase.js").read_text(encoding="utf8")
OUT = os.environ.get("CAPTURES")
def check(ok, msg):
    if not ok: raise AssertionError(msg)
S0 = """{ docs:{
 'lists/moi1_c':{ id:'c', v:1, title:'Shopping', type:'courses', rank:0, color:'#4a7', owner:'moi1', members:['moi1','hiske'], names:{hiske:'Hiske'}, hasItems:true, updatedAt:1,
   items:[{id:'a',base:{t:'ail',q:'2 gousses',by:'moi1',at:1}},{id:'b',base:{t:'concombre'},done:true,edits:{doneBy:'hiske'}},{id:'z',base:{t:'échalote'},edits:{deleted:true}},{id:'d',base:{t:'Pain'}}], order:['d','a','b','z'], history:['Pain','Ail'] },
 'lists/moi1_n':{ id:'n', title:'To-do', rank:1, owner:'moi1', members:['moi1'], items:[], updatedAt:1 },
 'lists/moi1_p':{ id:'p', title:'Perso', type:'courses', rank:2, owner:'moi1', members:['moi1'], items:[], updatedAt:1 } }, ls:[], lag:60, tx:80, log:[] }"""
async def ctx(b, faux, **k):
    c = await b.new_context(viewport={"width":390,"height":800}, **k)
    await c.route("**/firebasejs/**", lambda r: r.fulfill(status=200, headers={"Access-Control-Allow-Origin":"*","Content-Type":"application/javascript"}, body=faux))
    return c
CODE = """RECETTE
Titre: Bar au tamarin
Pour: 2
Source: https://exemple.be/bar
Ingrédients:
- 2 | | filets de bar
- 2 | gousses | ail
- 0,5 | | concombre
- 1 | | échalote
- 4 | c. à s. | huile d'arachide | maison
Préparation:
1. Mixer.
2. Cuire.
FIN

RECETTE
Titre: Raie à l'estragon
Pour: 4
FIN
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        c = await ctx(b, FAUX); await c.add_init_script(f"window.__S = {S0}")
        g = await c.new_page(); errs = []; g.on("pageerror", lambda e: errs.append(str(e)))
        shot = lambda n: g.screenshot(path=f"{OUT}/{n}.png") if OUT else asyncio.sleep(0)
        await g.goto((R / "index.html").as_uri()); await g.wait_for_timeout(500); await shot("1")
        # connexion
        await g.fill("#mail", "a@b.c"); await g.fill("#mdp", "faux"); await g.click("form .plein"); await g.wait_for_timeout(200)
        check("incorrect" in await g.inner_text(".err"), "mauvais mot de passe pas expliqué")
        await g.fill("#mdp", "bon"); await g.click("form .plein"); await g.wait_for_timeout(500)
        check("vide" in await g.inner_text("#app") and "Shopping, partagée avec Hiske" in await g.inner_text(".bas"), "la seule liste partagée n'est pas choisie d'office")
        # code : plusieurs recettes, puis erreur
        await g.click("#bAjout"); await g.click("[data-v=code]"); await g.fill("#code", CODE[:-6]); await g.click("form .plein")
        check("FIN" in await g.inner_text(".err"), "code incomplet accepté")
        await g.fill("#code", CODE); await g.click("form .plein"); await g.wait_for_timeout(300)
        check(await g.locator(".plat").count() == 2, "les deux recettes ne sont pas là")
        d = await g.evaluate("Object.values(__S.docs).find(d => d.t === 'Bar au tamarin')")
        check(d["members"] == ["moi1","hiske"] and d["owner"] == "moi1" and len(d["i"]) == 5 and len(d["e"]) == 2, f"fiche : {d}")
        # envoi aux courses, pour 4
        await g.locator(".plat", has_text="Bar").click(); await g.click("[data-a=plus]"); await g.click("[data-a=plus]"); await shot("2")
        avant = await g.evaluate("JSON.parse(JSON.stringify(__S.docs['lists/moi1_c']))")
        await g.click("[data-a=envoie]"); await g.wait_for_timeout(400); await shot("3")
        L = await g.evaluate("__S.docs['lists/moi1_c']")
        it = {(s.get("edits",{}).get("t") or s["base"]["t"]).lower() + ("!" if s.get("edits",{}).get("deleted") else ""): s for s in L["items"]}
        q = lambda s: s.get("edits",{}).get("q", s["base"].get("q",""))
        check(q(it["ail"]) == "6 gousses", f"ail : {q(it['ail'])}")
        check(it["concombre"]["done"] is False and "doneBy" not in it["concombre"].get("edits",{}) and q(it["concombre"]) == "1", "concombre rayé pas remis")
        check("échalote" in it and "échalote!" in it and q(it["échalote"]) == "2", "échalote effacée : pas de nouvel article")
        check(q(it["filets de bar"]) == "4" and "huile d'arachide" not in it, "filets ou huile")
        check(len(L["items"]) == len(avant["items"]) + 2 and all(s in [x["id"] for x in L["items"]] for s in "abzd") and L["order"][:4] == avant["order"] and len(L["order"]) == 6, "ordre ou article perdu")
        check(all(L.get(k) == avant.get(k) for k in ("members","names","owner","title","type","rank","color","id","v")), "autre chose que les articles a changé")
        check(await g.locator("[data-a=envoie]").is_disabled(), "un deuxième envoi par mégarde est possible")
        # notes, mise à jour venue d'ailleurs pendant la saisie
        await g.fill("#fac", "Moins de piment"); await g.evaluate("(()=>{const k=Object.keys(__S.docs).find(k=>__S.docs[k].t==='Bar au tamarin');__S.put(k,{...__S.docs[k],b:'Note de Hiske'})})()"); await g.wait_for_timeout(300)
        check(await g.input_value("#fac") == "Moins de piment", "saisie effacée par un changement venu d'ailleurs")
        await g.evaluate("document.activeElement.blur()"); await g.wait_for_timeout(400)
        d = await g.evaluate("Object.values(__S.docs).find(d => d.t === 'Bar au tamarin')")
        check(await g.inner_text("#facE") == "Enregistré.", "rien ne dit que la note est enregistrée")
        check(d["fac"] == "Moins de piment" and d["b"] == "Note de Hiske" and "Note de Hiske" in await g.inner_text(".in"), "note perdue")
        # photo
        await g.set_input_files("#photo", str(R / "icone-nappe-v1-512.png")); await g.wait_for_timeout(700)
        d = await g.evaluate("Object.values(__S.docs).find(d => d.t === 'Bar au tamarin')"); ph = await g.evaluate("Object.entries(__S.docs).filter(([k])=>/photos/.test(k)).map(([k,d])=>[d.members.length,d.data.length])")
        check(d.get("mini","").startswith("data:image/jpeg") and ph and ph[0][0] == 2 and await g.locator(".haut img").count() == 1, "photo")
        # modifier : la case « maison » suit, la photo reste
        await g.click("[data-a=modif]"); await shot("4"); t = await g.input_value("#nI"); await g.fill("#nI", t + "\n1 el sojasaus\n½ limoen"); await g.click("form .plein"); await g.wait_for_timeout(300)
        d = await g.evaluate("Object.values(__S.docs).find(d => d.t === 'Bar au tamarin')")
        check([x["m"] for x in d["i"]] == [False,False,False,False,True,True,False] and d["i"][5]["u"] == "c. à s." and d["i"][6]["q"] == .5 and d["mini"] and d["fac"], f"modification : {d['i']}")
        await g.click("[data-a=retour]"); await g.wait_for_timeout(200); await shot("5")
        # à la main, puis supprimer
        await g.click("#bAjout"); await g.fill("#nT", "<b>Soupe</b>"); await g.fill("#nI", "500 gram pompoen\n2 à 3 gousses d'ail"); await g.fill("#nE", "Stap 1: koken\nStap 2: mixen"); await g.click("form .plein"); await g.wait_for_timeout(300)
        check("<b>Soupe</b>" in await g.inner_text("h2") and await g.locator(".etapes li").count() == 2 and await g.locator(".ing li").count() == 2, "ajout à la main")
        await g.click("[data-a=modif]"); await g.click("[data-a=suppr]"); await g.click("[data-a=efface]"); await g.wait_for_timeout(300)
        check(await g.locator(".plat").count() == 2, "suppression")
        await g.click("[data-a=idee]"); check(await g.locator("[data-a=idee]").count() == 1, "idée")
        # règles pas encore collées
        await g.click("[data-a=retour]"); await g.click("[data-a=sortir]"); await g.wait_for_timeout(200); check(await g.locator("#mail").count() == 1, "déconnexion")
        check(await g.evaluate("document.documentElement.scrollWidth") <= 390, "débordement")
        check(not errs, "erreur : " + "; ".join(errs[:3]))
        print("  ok  Sur la nappe")
        # aller-retour : la vraie appli Sous le tapis lit la liste complétée
        c2 = await ctx(b, FAUXT)
        await c2.add_init_script("window.__S = " + json.dumps({"docs":{"lists/moi1_c":L, "users/moi1":{"myName":"AP","updatedAt":1}},"ls":[],"lag":60,"tx":80,"log":[]}))
        t = await c2.new_page(); e2 = []; t.on("pageerror", lambda e: e2.append(str(e)))
        await t.goto(pathlib.Path(TAPIS).as_uri() + "?liste=moi1_c&nom=Shopping"); await t.wait_for_timeout(400)
        await t.evaluate("localStorage.setItem(Store.ns + 'sync', JSON.stringify({ uid:'moi1', bases:{} })); Sync.start()"); await t.wait_for_timeout(2500)
        vu = await t.evaluate("(()=>{const c=DATA.find(c=>c.id==='c');return coursesRows(c).map(r=>{const x=getEffective(r.key,r.base);return [x.t,x.q,!!state[r.key]]})})()")
        check(vu == [["Pain","",False],["Ail","6 gousses",False],["Concombre","1",False],["Filets de bar","4",False],["Échalote","2",False]], f"vu dans Sous le tapis : {vu}")
        if OUT: await t.screenshot(path=f"{OUT}/6.png")
        # et Sous le tapis n'a rien réécrit de travers : cocher un article part en ligne, tout le reste est intact
        await t.evaluate("addCoursesLines(DATA.find(c=>c.id==='c'), 'Beurre')"); await t.wait_for_timeout(1500)
        L2 = await t.evaluate("__S.docs['lists/moi1_c']")
        check([s["id"] for s in L2["items"]][:6] == [s["id"] for s in L["items"]] and len(L2["items"]) == 7 and L2["members"] == ["moi1","hiske"], "synchro après l'aller-retour")
        check(not e2, "erreur Sous le tapis : " + "; ".join(e2[:3])); print("  ok  aller-retour avec Sous le tapis")
        await b.close()
asyncio.run(main())
