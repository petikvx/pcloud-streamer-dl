# Guide : Obtenir un token PCloud avec OAuth2

## Méthode 1 : Avec identifiants (Simple) ✅

La plus simple ! Utilisez le script fourni :

```bash
python3 generate_token.py
```

Choisissez l'option **1**, puis entrez votre email et mot de passe PCloud.

---

## Méthode 2 : OAuth2 (Sécurisé) 🔐

### Étape 1 : Créer une application PCloud

1. Allez sur **https://docs.pcloud.com/**
2. Connectez-vous avec votre compte PCloud
3. Cliquez sur **"My Apps"** dans le menu
4. Cliquez sur **"Create App"**
5. Remplissez les informations :
   - **App Name** : `PCloud Browser` (ou autre nom)
   - **Redirect URI** : `http://localhost:8080`
   - **Description** : Application pour parcourir PCloud
6. Validez et **copiez votre Client ID**

### Étape 2 : Générer le token avec OAuth2

Lancez le script :

```bash
python3 generate_token.py
```

1. Choisissez l'option **2**
2. Entrez votre **Client ID**
3. Un navigateur s'ouvrira automatiquement
4. Autorisez l'application
5. Le token sera affiché dans le terminal

---

## Méthode 3 : Via curl (Manuel) 🛠️

### Étape A : Obtenir le code d'autorisation

Ouvrez cette URL dans votre navigateur (remplacez CLIENT_ID) :

```
https://my.pcloud.com/oauth2/authorize?client_id=CLIENT_ID&response_type=code&redirect_uri=http://localhost:8080
```

Après autorisation, vous serez redirigé vers :
```
http://localhost:8080?code=VOTRE_CODE
```

Copiez le **VOTRE_CODE** de l'URL.

### Étape B : Échanger le code contre un token

```bash
curl "https://api.pcloud.com/oauth2_token?client_id=CLIENT_ID&code=VOTRE_CODE"
```

Le token sera dans la réponse JSON sous la clé `access_token`.

---

## Méthode 4 : Token temporaire avec getauth (Rapide) ⚡

Si vous voulez juste tester rapidement :

```bash
curl "https://api.pcloud.com/userinfo?getauth=1&logout=1&username=VOTRE_EMAIL&password=VOTRE_MOT_DE_PASSE"
```

Le token sera dans la clé `auth` de la réponse.

**Note** : Vérifiez que votre email/mot de passe sont corrects si vous obtenez "Log in failed".

---

## Utilisation du token

Une fois le token obtenu, deux options :

### Option A : Le mettre dans le code
Éditez [pcloud_browser.py](pcloud_browser.py#L29) et remplacez :
```python
self.token_entry.insert(0, "VOTRE_TOKEN_ICI")
```

### Option B : Le copier dans l'interface
Lancez l'app et collez le token dans le champ prévu puis cliquez sur "Se connecter".

---

## Dépannage 🔧

### "Log in failed"
- Vérifiez votre email et mot de passe
- Assurez-vous que 2FA n'est pas activé (ou utilisez OAuth2)
- Essayez de vous connecter sur pcloud.com d'abord

### "Invalid client_id"
- Vérifiez que vous avez bien créé une app sur docs.pcloud.com
- Le Client ID est généralement une longue chaîne alphanumérique

### "Invalid redirect_uri"
- Assurez-vous d'avoir mis exactement `http://localhost:8080` dans votre app

### Le navigateur ne s'ouvre pas
- Copiez l'URL affichée dans le terminal et ouvrez-la manuellement
- Autorisez l'app
- Copiez le code de l'URL de redirection
