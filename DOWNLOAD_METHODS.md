# Méthodes de téléchargement disponibles

## 🚀 Méthode 1 : yt-dlp -N 8 (RECOMMANDÉE)

**Avantages:**
- ✅ 8 connexions parallèles = téléchargement ultra-rapide
- ✅ Gestion automatique des formats HLS
- ✅ Reprise du téléchargement en cas d'interruption
- ✅ Fusion automatique vidéo + audio

**Installation:**
```bash
pip install yt-dlp
```

**Utilisation:**
```bash
yt-dlp -N 8 'URL_HLS' -o 'nom_fichier.mp4'
```

**Option -N 8:** Télécharge avec 8 fragments en parallèle (au lieu de 1 par défaut)

---

## ⚡ Méthode 2 : FFmpeg

**Avantages:**
- ✅ Copie directe sans réencodage (très rapide)
- ✅ Préinstallé sur beaucoup de systèmes
- ✅ Supporte tous les formats

**Installation:**
```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# Fedora
sudo dnf install ffmpeg

# Arch
sudo pacman -S ffmpeg
```

**Utilisation - Copie directe:**
```bash
ffmpeg -i 'URL_HLS' -c copy 'nom_fichier.mp4'
```

**Utilisation - Avec réencodage:**
```bash
ffmpeg -i 'URL_HLS' -c:v libx264 -c:a aac 'nom_fichier.mp4'
```

**Limitations:**
- ⚠️ Pas de connexions multiples (plus lent que yt-dlp -N 8)
- ⚠️ Pas de reprise automatique

---

## 🌐 Méthode 3 : aria2c + ffmpeg

**Avantages:**
- ✅ Téléchargement multi-connexions (8 connexions)
- ✅ Très rapide pour les gros fichiers

**Installation:**
```bash
# Ubuntu/Debian
sudo apt install aria2 ffmpeg

# Fedora
sudo dnf install aria2 ffmpeg

# Arch
sudo pacman -S aria2 ffmpeg
```

**Utilisation:**
```bash
aria2c -x 8 -s 8 'URL_HLS' -o segments.m3u8
ffmpeg -i segments.m3u8 -c copy 'nom_fichier.mp4'
```

**Note:** Pour les flux HLS, aria2c est moins adapté. FFmpeg est utilisé à la place dans l'application.

---

## 📊 Comparaison des performances

| Méthode | Vitesse | Facilité | Reprise | Multi-connexions |
|---------|---------|----------|---------|------------------|
| **yt-dlp -N 8** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ✅ Oui | ✅ 8 |
| **ffmpeg** | ⭐⭐⭐ | ⭐⭐⭐⭐ | ❌ Non | ❌ 1 |
| **aria2c + ffmpeg** | ⭐⭐⭐⭐ | ⭐⭐ | ✅ Oui | ✅ 8 |

---

## 💡 Recommandation

**Pour la plupart des cas :** Utilisez **yt-dlp -N 8**

Avantages :
- Plus rapide grâce aux 8 connexions parallèles
- Gère automatiquement les formats complexes
- Fiable et stable
- Une seule commande

**Pour des cas spécifiques :**
- **ffmpeg** : Si yt-dlp n'est pas disponible ou pour des conversions personnalisées
- **aria2c** : Pour télécharger des fichiers directs (non-HLS) très volumineux

---

## 🎯 Utilisation dans l'application

1. Double-cliquez sur une vidéo
2. Sélectionnez la qualité et les pistes audio
3. Cliquez sur **"Télécharger"**
4. Choisissez votre méthode préférée
5. Le téléchargement démarre automatiquement !

**Nom de sortie :** Le fichier sera automatiquement nommé avec `.mp4` comme extension, quelle que soit l'extension originale.

Exemple :
- Fichier original : `The.Movie.2022.1080p.WEB.H265-TyHD.mkv`
- Fichier de sortie : `The.Movie.2022.1080p.WEB.H265-TyHD.mp4`
