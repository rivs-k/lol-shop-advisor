# LoL Shop Advisor · Conseiller de boutique LoL

**[English](#english) · [Français](#français)** · Version 1.0.0

---

## English

A small Windows program that reads your League of Legends game live and shows **over the game** which item to buy next, with **one short sentence explaining why**. It works for **every champion and every role**.

### What it does

- Detects **your champion and your role** (top, jungle, mid, ADC, support) from the game. If the game doesn't say (practice tool, blind pick…), it uses Smite or your champion type, or the role you set in `config.json`.
- Picks a build for your champion type: marksman, mage, AP/AD assassin, fighter, tank, enchanter, tank support, mage support… New champions are recognized automatically from Riot's data.
- **Adapts to the Tab scoreboard**: the enemies' champions, KDA and **items**. Lethality → Zhonya's, fed mage → Banshee's, crit → Randuin's / Plated Steelcaps, healers → anti-heal, tanks → penetration, and more.
- As a support, it adapts to **your ADC** (attack speed → Ardent Censer, AP → Staff of Flowing Water, struggling ADC → Mikael's).
- Shows a LoL-style panel with the item icon, price, missing gold and a cheaper component to buy first:
  - **shop open** or **while recalling** → full panel;
  - otherwise → only a "⚠ Watch out for…" line when an enemy is fed.
- Details page in your browser: http://localhost:8766

### Install

1. Install [Python 3](https://www.python.org/downloads/) and tick **"Add python.exe to PATH"**. Nothing else is needed.
2. In League: Settings → Video → Window mode: **Borderless**.
3. Double-click **`Start.bat`** before or during a game.
That's it. The advisor learns what your shop looks like **by itself** at your first purchases (you can only buy with the shop open, so it knows when it is). If the panel ever doesn't appear when your shop is open, press **Ctrl+Alt+S** once with the shop open.

### Updates

- **Program**: at each start, the advisor checks this GitHub repository. If a newer version exists, it downloads it, checks it, keeps a backup of the old files in `backup/`, and restarts. Your `config.json` is never touched. To turn it off: `"auto_update": false`.
- **Builds**: the recommended items live in [`builds.json`](builds.json), downloaded at each start (the last copy is kept for offline use). When a patch changes the meta, editing this one file updates everyone, with nothing to reinstall. To turn it off: `"online_builds": false`.
- Item names, prices, icons and new champions always come from Riot's latest patch data.

### Settings (`config.json`)

| Setting | Values |
|---|---|
| `language` | `auto`, `fr`, `en`, or any file in `lang/` |
| `role` | `auto`, `top`, `jungle`, `mid`, `adc`, `support` |
| `transparency` | `0.5` (very transparent) to `1` (opaque) |
| `recall_key` | your recall key (default `B`) |
| `position_offset` | `[right, top]` distance from the top-right corner, in pixels |
| `auto_update` | `true` / `false` |
| `online_builds` | `true` / `false` |

Command-line options: `--lang=en`, `--role=support`, `--demo` or `--demo=Ahri` (fake game), `--no-update`, `--debug`, `--browser`.

### Add a language

Copy `lang/en.json` to `lang/<code>.json` (for example `es.json`), translate the texts on the right, keep the `{words}` in braces unchanged, and set `ddragon_locale` (`es_ES`, `de_DE`, `pt_BR`, `ko_KR`…). Item and champion names are then shown in that language automatically. Keys ending in `_1` are the singular form of a sentence.

### Good to know

- It only reads the official data the game provides (the same as the Tab scoreboard) and a tiny 48×32 image of the centre of the screen to recognize the shop (kept only on your PC). It changes nothing in the game.
- Builds are generic per champion type, meant to teach good habits, not perfect pro builds.
- Personal project, not affiliated with Riot Games. Item icons and names come from Riot's Data Dragon.

---

## Français

Petit programme Windows qui lit ta partie League of Legends en direct et affiche **par-dessus le jeu** quel objet acheter, avec **une phrase courte qui explique pourquoi**. Il marche pour **tous les champions et tous les rôles**.

### Ce qu'il fait

- Détecte **ton champion et ton rôle** (top, jungle, mid, ADC, support) dans la partie. Si le jeu ne l'indique pas (outil d'entraînement, partie normale à l'aveugle…), il se base sur Châtiment ou sur ton type de champion, ou sur le rôle choisi dans `config.json`.
- Choisit un build selon ton type de champion : tireur, mage, assassin, combattant, tank, enchanteur, support tank, support mage… Les nouveaux champions sont reconnus automatiquement grâce aux données de Riot.
- **S'adapte à l'écran Tab** : champions, KDA et **objets** des ennemis. Létalité → Sablier de Zhonya, mage en avance → Voile de la banshee, coups critiques → Présage de Randuin / bottes en acier, soigneurs → anti-soins, tanks → pénétration, etc.
- En support, s'adapte à **ton ADC** (vitesse d'attaque → Encensoir ardent, dégâts magiques → Bâton des flots, ADC en difficulté → Bénédiction de Mikael).
- Affiche un cadre façon LoL avec l'icône de l'objet, le prix, l'or manquant et un morceau moins cher à acheter d'abord :
  - **boutique ouverte** ou **pendant le rappel** → cadre complet ;
  - le reste du temps → seulement une ligne « ⚠ Attention à… » si un ennemi est en avance.
- Page de détails dans le navigateur : http://localhost:8766

### Installation

1. Installe [Python 3](https://www.python.org/downloads/) en cochant **« Add python.exe to PATH »**. Rien d'autre à installer.
2. Dans LoL : Paramètres → Vidéo → Mode fenêtre : **Sans bordure**.
3. Double-clique sur **`Start.bat`** avant ou pendant une partie.
C'est tout. Le conseiller apprend **tout seul** à reconnaître ta boutique dès tes premiers achats (on ne peut acheter que boutique ouverte, donc il sait quand elle l'est). Si un jour le cadre ne s'affiche pas boutique ouverte, appuie une fois sur **Ctrl+Alt+S** boutique ouverte.

### Mises à jour

- **Programme** : à chaque lancement, le conseiller vérifie ce dépôt GitHub. S'il existe une version plus récente, il la télécharge, la vérifie, garde une copie des anciens fichiers dans `backup/` et redémarre. Ton `config.json` n'est jamais modifié. Pour désactiver : `"auto_update": false`.
- **Builds** : les objets conseillés sont dans [`builds.json`](builds.json), téléchargé à chaque lancement (la dernière copie est gardée pour jouer sans Internet). Quand un patch change la méta, modifier ce seul fichier met tout le monde à jour, sans rien réinstaller. Pour désactiver : `"online_builds": false`.
- Les noms, prix et icônes des objets, et les nouveaux champions, viennent toujours des données du dernier patch de Riot.

### Réglages (`config.json`)

| Réglage | Valeurs |
|---|---|
| `language` | `auto`, `fr`, `en`, ou tout fichier du dossier `lang/` |
| `role` | `auto`, `top`, `jungle`, `mid`, `adc`, `support` |
| `transparency` | de `0.5` (très transparent) à `1` (opaque) |
| `recall_key` | ta touche de rappel (`B` par défaut) |
| `position_offset` | `[droite, haut]` : distance au coin haut-droit, en pixels |
| `auto_update` | `true` / `false` |
| `online_builds` | `true` / `false` |

Options : `--lang=fr`, `--role=support`, `--demo` ou `--demo=Ahri` (fausse partie), `--no-update`, `--debug`, `--browser`.

### Ajouter une langue

Copie `lang/fr.json` en `lang/<code>.json` (par exemple `es.json`), traduis les textes à droite, garde les `{mots}` entre accolades tels quels, et mets `ddragon_locale` à la bonne valeur (`es_ES`, `de_DE`, `pt_BR`, `ko_KR`…). Les noms des objets et des champions s'affichent alors automatiquement dans cette langue. Les clés qui finissent par `_1` sont la version au singulier d'une phrase.

### Bon à savoir

- Le programme lit seulement les données officielles fournies par le jeu (les mêmes que l'écran Tab) et une mini-image de 48×32 pixels du centre de l'écran pour reconnaître la boutique (gardée seulement sur ton PC). Il ne modifie rien dans le jeu.
- Les builds sont génériques par type de champion, pensés pour apprendre les bons réflexes, pas des builds de pro.
- Projet personnel, non affilié à Riot Games. Les icônes et noms d'objets viennent de Data Dragon (Riot).
