# Sur la nappe

Carnet de recettes partagé, qui envoie les ingrédients dans une liste de courses de « Sous le tapis ». Un seul fichier (`index.html`), en ligne sur GitHub Pages.

- Même projet Firebase et mêmes comptes que « Sous le tapis » (dépôt `listes-sous-le-tapis`). Collections : `recettes` (un plat, avec sa vignette) et `recettes_photos` (la grande photo). Les règles sont dans `listes-sous-le-tapis/firestore.rules`, à coller à la main dans la console Firebase.
- Un plat est partagé avec les membres de la liste de courses choisie.
- Envoi aux courses : `ajouterAuxCourses`. Ne touche qu'aux articles (items, order, history), dans une transaction. Le format des articles est celui de « Sous le tapis » : si l'un change, vérifier l'autre.
- Code de recette : voir `lireCodes`. Recoller un titre connu met le plat à jour et garde photo et notes.
- `sw.js` : le réseau d'abord, la copie si rien n'arrive en 2,5 s.
- Aucune recette dans ce dépôt : il est public.
- Tests : `python3 tests/run.py` (il faut le dépôt `listes-sous-le-tapis` à côté, pour l'aller-retour). À lancer avant chaque envoi. Le vrai Firebase et les règles ne sont pas testés.
