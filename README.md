# LoL Shop Advisor

<p align="center"><img src="preview.svg" alt="Le cadre par-dessus le jeu / The panel over the game" width="748"></p>

🇫🇷 Un petit programme qui regarde ta partie League of Legends et te dit **quoi acheter, et pourquoi**, directement par-dessus le jeu. Pour tous les champions et tous les rôles.

🇬🇧 A small program that watches your League of Legends game and tells you **what to buy, and why**, right over the game. For every champion and role.

| 🇫🇷 Le cadre te montre | 🇬🇧 The panel shows |
|---|---|
| l'objet à acheter, ses stats et pourquoi | the item to buy, its stats and why |
| quoi acheter d'abord s'il te manque de l'or | what to buy first if you're short on gold |
| s'il faut l'activer, et avec quelle touche | whether you must activate it, and which key |
| quoi vendre si ton inventaire est plein | what to sell if your inventory is full |
| un objet à mana si tu en manques souvent, un objet défensif si tu meurs souvent | a mana item if you often run out, a defensive item if you die often |
| l'ennemi le plus dangereux | the most dangerous enemy |

## ⬇️ [Télécharger / Download](https://github.com/rivs-k/lol-shop-advisor/archive/refs/heads/main.zip)

## 🇫🇷 Utilisation

1. Télécharge, puis clic droit sur le fichier → **Extraire tout**.
2. Double-clique sur **Start.bat**. S'il manque Python, il propose de l'installer.
3. Dans LoL : Paramètres → Vidéo → Mode fenêtre : **Sans bordure**.

C'est tout : le cadre apparaît quand tu ouvres la boutique ou que tu rappelles.

## 🇬🇧 How to use

1. Download, then right-click the file → **Extract All**.
2. Double-click **Start.bat**. If Python is missing, it offers to install it.
3. In League: Settings → Video → Window mode: **Borderless**.

That's it: the panel shows up when you open the shop or recall.

<details>
<summary>Plus d'infos / More info</summary>

- **Avertissement Windows / Windows warning** : « Informations complémentaires » → « Exécuter quand même » / "More info" → "Run anyway".
- **Mises à jour / Updates** : automatiques / automatic.
- **Le cadre ne s'affiche pas boutique ouverte ? / Panel not showing with the shop open?** : il apprend ta boutique tout seul à ton premier achat. Sinon, boutique ouverte, appuie une fois sur **Ctrl+Alt+S** / It learns your shop by itself at your first purchase. Otherwise, with the shop open, press **Ctrl+Alt+S** once.
- **Réglages / Settings** : `config.json` (langue, rôle, transparence… / language, role, transparency…).
- **Langues / Languages** : FR, EN. Pour en ajouter une, copie `lang/en.json` et traduis / To add one, copy `lang/en.json` and translate.
- **Sûr / Safe** : lit seulement les données officielles du jeu, ne modifie rien / only reads the game's official data, changes nothing. Non affilié à Riot Games / Not affiliated with Riot Games.

</details>
