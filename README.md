# GTA VI Spotify Radio Overlay

Un overlay transparent style **GTA VI** en haut de l'écran pour changer de playlist Spotify à la volée (sans abonnement Spotify Premium requis).

## Prérequis
- **Windows 10 / 11**
- **Python 3.10+** ([python.org](https://www.python.org/downloads/) — cocher *"Add Python to PATH"*)
- **Spotify Desktop** (installé depuis le site officiel, pas le Microsoft Store)

## Installation (recommandée avec Spicetify pour zéro flash)

1. *(Recommandé)* Installe **Spicetify** dans PowerShell pour que les changements de radio soient 100 % silencieux (sans ouverture de fenêtre Spotify) :
   ```powershell
   iwr -useb https://raw.githubusercontent.com/spicetify/cli/main/install.ps1 | iex
   spicetify backup apply
   ```
   *(Tu peux répondre `n` à l'installation du Marketplace).*

2. Ouvre un terminal dans ce dossier et lance :
   ```powershell
   python install.py
   ```
   Cela installe automatiquement les librairies Python, applique l'extension Spicetify (`gta6_radio_bridge.js`), ajoute l'application au **Menu Démarrer** et au **démarrage automatique**, puis la lance.

3. Redémarre **Spotify** une fois pour charger l'extension.

## Configuration
- Fais un **clic droit** sur l'icône **VI** dans la barre des tâches (en bas à droite) → **Paramètres...**
- Choisis ta touche d'activation (ex. `F8` ou `F13` mappée sur une touche G de ton clavier).
- Colle tes liens de playlists Spotify (`https://open.spotify.com/playlist/...`) en face des radios (ou modifie directement `stations.json`).

## Utilisation
- **Maintiens** ta touche d'activation → le carrousel apparaît en haut de l'écran.
- **Molette de la souris** → fais défiler les radios (le scroll sur ta page en arrière-plan est bloqué).
- **Relâche** la touche → lance un titre aléatoire de la playlist choisie (ou sélectionne le logo **GTA VI** à la fin pour annuler).
