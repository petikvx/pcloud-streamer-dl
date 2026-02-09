# PCloud Browser & Streamer

Application graphique Linux pour parcourir votre compte PCloud, extraire les liens de streaming HLS et télécharger vos vidéos avec sélection de qualité, pistes audio et sous-titres.

## ✨ Fonctionnalités

### Navigation et exploration
- 🌳 **Navigation arborescente** : Parcourez toute votre arborescence PCloud avec une interface intuitive
- 🔐 **Authentification par token** : Connexion sécurisée avec votre token PCloud (serveur européen supporté)
- 🎬 **Détection automatique des vidéos** : Identifie automatiquement les fichiers vidéo (MP4, AVI, MKV, MOV, etc.)
- 💾 **Informations détaillées** : Affiche la taille, le type et l'ID de chaque fichier

### Extraction de liens streaming
- 📺 **Liens HLS (m3u8)** : Extraction automatique des liens master.m3u8 pour streaming adaptatif
- 🎯 **Liens directs** : Obtenez les liens de téléchargement direct pour chaque fichier
- 📋 **Commandes prêtes** : Génère automatiquement les commandes curl/wget/yt-dlp

### Sélection de formats (style yt-dlp)
- 🎨 **Interface de sélection** : Onglet HLS intégré pour choisir la qualité vidéo, audio et sous-titres
- 📊 **Informations complètes** : Affiche la résolution, FPS, bitrate, codec pour chaque format
- 🔊 **Pistes audio multiples** : Sélection de plusieurs pistes audio (langues, qualités)
- 💬 **Sous-titres** : Sélection et téléchargement des sous-titres disponibles
- 🎛️ **Format de sortie** : Choix entre MKV (multi-audio, sous-titres intégrés) et MP4
- 🆔 **IDs compatibles yt-dlp** : Utilise les vrais IDs de formats reconnus par yt-dlp
- 🇫🇷 **Auto-sélection** : Pré-sélection automatique de la meilleure piste FR si disponible
- 🏷️ **Normalisation des langues** : Mapping auto des codes langue pour mkvmerge

### Téléchargement intégré
- ⬇️ **Téléchargement direct** : Télécharge vos vidéos directement depuis l'interface (sans fenêtre de confirmation)
- 📈 **Barre de progression** : Suivi en temps réel du téléchargement (pourcentage, vitesse, taille)
- ⚡ **Connexions multiples** : Utilise yt-dlp avec 8 connexions parallèles (-N 8)
- ❌ **Annulation** : Possibilité d'annuler le téléchargement en cours
- 🎯 **Qualité précise** : Télécharge exactement la résolution et les pistes audio sélectionnées
- 🧩 **MKV complet** : Multi-audio + sous-titres intégrés quand MKV est choisi
- 🧩 **Mode MKV Merge** : Téléchargement séparé (video/audio/sous-titres) puis assemblage via mkvmerge
- 🧹 **Nettoyage optionnel** : Suppression automatique des sources après l'assemblage MKV
- 📂 **Dossier de sortie** : Choix du dossier de sortie depuis l'interface
- 🧾 **Logs intégrés** : Journal des actions dans l'onglet HLS

## 📋 Prérequis

- **Python 3.6+**
- **tkinter** (généralement inclus avec Python)
- **yt-dlp** (pour le téléchargement de vidéos)
- **requests** (pour les appels API PCloud)

## 🚀 Installation

### 1. Installer les dépendances Python

```bash
pip install -r requirements.txt
```

Ou directement :

```bash
pip install requests yt-dlp
```

### 2. Vérifier tkinter

Sur certaines distributions Linux, tkinter peut nécessiter une installation séparée :

```bash
# Debian/Ubuntu
sudo apt install python3-tk

# Fedora
sudo dnf install python3-tkinter

# Arch Linux
sudo pacman -S tk
```

## 🔑 Obtenir votre token PCloud

1. Connectez-vous à votre compte PCloud
2. Allez sur : https://docs.pcloud.com/
3. Dans la section "Get Started", cliquez sur "Get API Token"
4. Ou utilisez l'API pour obtenir un token avec vos identifiants :

```bash
curl "https://api.pcloud.com/userinfo?getauth=1&logout=1&username=VOTRE_EMAIL&password=VOTRE_MOT_DE_PASSE"
```

Le token sera dans la réponse JSON sous la clé `auth`.

**Note** : Si votre compte PCloud est sur le serveur européen, le programme utilisera automatiquement `eapi.pcloud.com`.

## 📖 Utilisation

### Lancement de l'application

```bash
python3 pcloud_browser.py
```

Ou rendez le script exécutable :

```bash
chmod +x pcloud_browser.py
./pcloud_browser.py
```

### Guide pas à pas

#### 1. 🔐 Connexion

- Entrez votre token PCloud dans le champ en haut
- Cliquez sur **"Se connecter"**
- L'arborescence de votre compte s'affichera automatiquement
- La barre de statut indiquera votre email et quota utilisé

#### 2. 🌳 Navigation dans l'arborescence

- **Cliquez sur les dossiers** pour les développer/réduire
- Les fichiers sont identifiés par leur icône :
  - 📁 Dossier
  - 📄 Fichier standard
  - 🎬 Fichier vidéo (détection automatique)
- **Double-cliquez sur une vidéo** pour ouvrir le sélecteur de formats

#### 3. 🎬 Extraction de liens HLS

**Méthode 1 : Double-clic**
- Double-cliquez sur un fichier vidéo
- Le sélecteur de formats s'ouvre automatiquement

**Méthode 2 : Bouton**
- Sélectionnez une vidéo
- Cliquez sur le bouton **"HLS (m3u8)"**

**Méthode 3 : Clic droit**
- Clic droit sur une vidéo
- Sélectionnez **"🎬 Obtenir lien HLS (m3u8)"**

#### 4. 🎯 Sélection des formats

L'onglet HLS affiche :

**Section Vidéo :**
- Tableau avec ID, Résolution, FPS, Bitrate, Codec
- Exemple : `2628 | 960x540 | 24 | 2628k | avc1.42001F`
- Sélectionnez la qualité désirée (radio button)

**Section Audio :**
- Liste des pistes audio disponibles
- Format : `[ID] Nom (Langue) - Bitrate, qualité`
- Exemple : `[v1a-French] 01.French (French) - 96k, low`
- Sélection multiple possible (plusieurs langues/qualités)

**Section Sous-titres :**
- Liste des sous-titres disponibles (et auto si fournis)
- Sélection multiple possible

**Logs :**
- La zone Logs affiche les commandes et messages importants

**Format de sortie :**
- Choisissez `mkv` ou `mp4` dans la barre d'actions
- MKV conserve plusieurs pistes audio et peut intégrer les sous-titres
- MP4 garde une seule piste audio et les sous-titres sont téléchargés séparément

**Actions disponibles :**
- **Générer commande** : Affiche les commandes yt-dlp/ffmpeg
- **Copier commande** : Copie la commande yt-dlp dans le presse-papier
- **Télécharger** : Lance le téléchargement directement
- **Dossier de sortie** : Choisissez ou modifiez le dossier de sortie
- **Nettoyage sources (MKV Merge)** : Active la suppression des sources apres assemblage

#### 5. ⬇️ Téléchargement

Après avoir cliqué sur **"Télécharger"** :

1. Le téléchargement démarre immédiatement (pas de résumé de confirmation)
2. Une fenêtre de progression s'affiche
3. Affichage en temps réel :
   - Pourcentage de progression
   - Vitesse de téléchargement
   - Taille du fichier
4. Bouton **"Annuler"** pour stopper le téléchargement
5. Fermeture automatique à 100%

Le fichier est téléchargé dans le répertoire courant avec :
- Le nom du fichier original (espaces remplacés par _)
- Extension `.mkv` ou `.mp4` selon le choix
- La résolution exacte sélectionnée
- Les pistes audio choisies
- Les sous-titres si sélectionnés (intégrés en MKV, fichiers séparés en MP4)

#### 6. 🧩 Mode MKV Merge

Le mode **MKV Merge** est utile pour assembler proprement plusieurs pistes audio et des sous-titres :

- Télécharge la video, chaque audio et les sous-titres separément
- Assemble le tout avec `mkvmerge`
- Option de nettoyage des fichiers sources une fois l'assemblage termine

### 📋 Menu contextuel (Clic droit)

Sur un fichier vidéo :
- 🎬 **Obtenir lien HLS (m3u8)** : Ouvre le sélecteur de formats
- 📺 **Obtenir lien streaming direct** : Lien direct du fichier original
- 📥 **Obtenir lien téléchargement** : Lien de téléchargement forcé
- **Afficher infos** : Informations détaillées du fichier
- **Copier ID** : Copie l'ID PCloud du fichier

## 🎥 Formats vidéo supportés

Détection automatique des extensions :
- `.mp4`, `.avi`, `.mkv`, `.mov`
- `.wmv`, `.flv`, `.webm`, `.m4v`
- `.mpeg`, `.mpg`

## 🔧 Détails techniques

### Architecture du programme

**Classe `PCloudBrowser`** : Interface principale
- Navigation dans l'arborescence PCloud
- Authentification et gestion du token
- Affichage des informations de fichiers

**Classe `StreamFormatPanel`** : Sélecteur de formats
- Appelle `yt-dlp -J` pour récupérer les formats et sous-titres
- Parse le JSON pour extraire les IDs, résolutions, bitrates, codecs
- Génère les commandes de téléchargement avec format de sortie
- Lance le téléchargement avec suivi de progression

### API PCloud utilisées

- `userinfo` : Informations du compte (email, quota)
- `listfolder` : Liste le contenu d'un dossier
- `getfilelink` : Obtient le lien direct d'un fichier
- `getmediatranscodelink` : Obtient le lien HLS (master.m3u8)

### Téléchargement avec yt-dlp

Commande générée :
```bash
yt-dlp -N 8 --merge-output-format mkv --audio-multistreams \
   -f 'VIDEO_ID+AUDIO_ID1+AUDIO_ID2' MASTER_M3U8_URL -o OUTPUT.mkv
```

Avec sous-titres intégrés (MKV) :
```bash
yt-dlp -N 8 --merge-output-format mkv --audio-multistreams \
   -f 'VIDEO_ID+AUDIO_ID1' --write-subs --sub-langs 'fr,en' --sub-format best --embed-subs \
   MASTER_M3U8_URL -o OUTPUT.mkv
```

Paramètres :
- `-N 8` : 8 connexions parallèles pour accélérer le téléchargement
- `-f 'ID+ID'` : Format selector avec IDs vidéo + audio
- `--newline --progress` : Affichage de la progression
- `--merge-output-format` : Choix du conteneur (`mkv` ou `mp4`)
- `--audio-multistreams` : Conserve plusieurs pistes audio (MKV)

### Exemples de format selector

**Vidéo seule :**
```bash
yt-dlp -f '2628' https://.../master.m3u8 -o video.mkv
```

**Vidéo + 1 audio :**
```bash
yt-dlp -f '2628+v1a-French' https://.../master.m3u8 -o video.mkv
```

**Vidéo + plusieurs audios :**
```bash
yt-dlp -f '3660+v1a-French+v1a-English' https://.../master.m3u8 -o video.mkv
```

## 📝 Exemples d'utilisation

### Télécharger une série complète

1. Connectez-vous avec votre token
2. Naviguez jusqu'au dossier de la série
3. Pour chaque épisode :
   - Double-clic sur l'épisode
   - Sélectionnez la qualité (ex: 1280x720)
   - Sélectionnez les pistes audio désirées
   - Cliquez sur "Télécharger"

### Obtenir uniquement les commandes

Si vous préférez télécharger manuellement :
1. Sélectionnez une vidéo
2. Cliquez "HLS (m3u8)"
3. Sélectionnez les formats
4. Cliquez "Copier commande"
5. Collez dans votre terminal

### Lecture sans téléchargement

Commandes générées pour lecture directe :
```bash
vlc 'https://.../master.m3u8'
mpv 'https://.../master.m3u8'
ffplay 'https://.../master.m3u8'
```

## 🐛 Dépannage

### "yt-dlp non trouvé"
```bash
pip install yt-dlp
# ou
pip3 install yt-dlp
```

### "Erreur de connexion"
- Vérifiez que votre token est valide
- Le programme utilise `eapi.pcloud.com` pour les comptes européens
- Testez votre token avec curl :
```bash
curl "https://eapi.pcloud.com/userinfo?auth=VOTRE_TOKEN"
```

### "Aucun format disponible"
- Certains fichiers peuvent ne pas avoir de transcoding HLS
- Utilisez "Lien direct" à la place

### Pas de formats vidéo dans le sélecteur
- yt-dlp peut avoir besoin d'être mis à jour :
```bash
pip install --upgrade yt-dlp
```

## 🔒 Sécurité

- ⚠️ **Ne partagez jamais votre token PCloud**
- Le token donne un accès complet à votre compte
- Ne le commitez pas dans un dépôt Git public
- Utilisez des variables d'environnement en production

## 📄 Licence

Ce projet est fourni à des fins éducatives et personnelles.

## 🙏 Remerciements

- **PCloud** pour leur API
- **yt-dlp** pour l'excellent outil de téléchargement
- **tkinter** pour l'interface graphique

## 📧 Support

Pour toute question ou problème, ouvrez une issue sur le dépôt GitHub.

---

**Note** : Ce programme est conçu pour un usage personnel avec votre propre compte PCloud. Respectez les conditions d'utilisation de PCloud.
