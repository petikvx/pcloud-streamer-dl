#!/usr/bin/env python3
"""
Script alternatif : Tester et générer des tokens PCloud
"""

import requests
import webbrowser

def test_token(token):
    """Tester si un token fonctionne"""
    print(f"🔍 Test du token...")
    
    try:
        response = requests.get(
            "https://api.pcloud.com/userinfo",
            params={'auth': token}
        )
        data = response.json()
        
        if data.get('result') == 0:
            email = data.get('email', 'Unknown')
            quota = data.get('quota', 0)
            used = data.get('usedquota', 0)
            
            print(f"\n✅ Token VALIDE !")
            print(f"   Email: {email}")
            print(f"   Espace utilisé: {used / (1024**3):.2f} GB / {quota / (1024**3):.2f} GB")
            return True
        else:
            error = data.get('error', 'Erreur inconnue')
            print(f"\n❌ Token INVALIDE : {error}")
            return False
    except Exception as e:
        print(f"\n❌ Erreur : {str(e)}")
        return False

def generate_via_web():
    """Ouvrir la page web pour générer un token manuellement"""
    print("\n🌐 Ouverture de la page web PCloud...")
    print("\nℹ️  Instructions :")
    print("   1. Connectez-vous à votre compte PCloud")
    print("   2. Allez dans Paramètres > Sécurité")
    print("   3. Générez un 'App Password' ou 'Access Token'")
    print("   4. Copiez le token généré")
    print()
    
    urls = [
        "https://my.pcloud.com/#page=settings&settings=tab-security",
        "https://docs.pcloud.com/"
    ]
    
    print("Ouverture des pages utiles...")
    for url in urls:
        webbrowser.open(url)
    
    print("\n💡 Une fois le token obtenu, utilisez l'option 4 pour le tester")

def manual_token_input():
    """Demander à l'utilisateur de saisir un token manuellement"""
    print("\n📝 Saisie manuelle du token")
    print("="*60)
    token = input("\nCollez votre token PCloud : ").strip()
    
    if token:
        if test_token(token):
            print(f"\n💾 Token à utiliser dans pcloud_browser.py :")
            print(f"{token}\n")
            return token
    return None

def try_getfilelink_method(username, password):
    """Essayer d'obtenir un token via getfilelink"""
    print(f"\n🔐 Méthode alternative avec {username}...")
    
    endpoints = [
        "https://api.pcloud.com",
        "https://eapi.pcloud.com"
    ]
    
    for endpoint in endpoints:
        try:
            print(f"   Essai avec {endpoint}...")
            
            # Essayer de lister les dossiers (qui renvoie un token si succès)
            response = requests.get(
                f"{endpoint}/listfolder",
                params={
                    'username': username,
                    'password': password,
                    'folderid': 0,
                    'getauth': 1
                }
            )
            data = response.json()
            
            if data.get('result') == 0:
                token = data.get('auth')
                if token:
                    print(f"\n✅ Token généré avec succès !")
                    print(f"\n🔑 Votre token PCloud :")
                    print(f"{token}\n")
                    return token
        except Exception as e:
            continue
    
    print("❌ Méthode alternative échouée")
    return None

def main():
    print("="*60)
    print("    PCloud Token Helper - Alternative")
    print("="*60)
    print()
    print("Options disponibles :")
    print()
    print("1. Essayer avec identifiants (méthode alternative)")
    print("2. Générer via l'interface web PCloud")
    print("3. Tester un token existant")
    print("4. Saisir et valider un token manuellement")
    print("5. Quitter")
    print()
    
    choice = input("Votre choix (1-5) : ").strip()
    
    if choice == "1":
        print()
        username = input("Email PCloud : ").strip()
        password = input("Mot de passe : ").strip()
        token = try_getfilelink_method(username, password)
        
        if token:
            print("💾 Copiez ce token dans votre application PCloud Browser")
        else:
            print("\n💡 Essayez l'option 2 ou 4")
            
    elif choice == "2":
        generate_via_web()
        
    elif choice == "3":
        print()
        token = input("Token à tester : ").strip()
        test_token(token)
        
    elif choice == "4":
        manual_token_input()
        
    elif choice == "5":
        print("\n👋 Au revoir !")
    else:
        print("\n❌ Choix invalide")

if __name__ == "__main__":
    main()
