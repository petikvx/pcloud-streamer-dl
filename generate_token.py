#!/usr/bin/env python3
"""
Script pour générer un token PCloud via OAuth2
"""

import requests
import webbrowser
from urllib.parse import urlencode, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

class PCloudTokenGenerator:
    def __init__(self):
        self.client_id = None
        self.redirect_uri = "http://localhost:8080"
        self.auth_code = None
        self.access_token = None
        
    def generate_with_credentials(self, username, password):
        """Méthode simple : Générer un token avec username/password"""
        print(f"🔐 Tentative de connexion pour {username}...")
        
        # Méthode 1 : Essayer avec getauth (ancienne méthode)
        try:
            print("   Méthode 1/3 : getauth...")
            response = requests.get(
                "https://api.pcloud.com/userinfo",
                params={
                    'getauth': 1,
                    'logout': 1,
                    'username': username,
                    'password': password
                }
            )
            data = response.json()
            
            if data.get('result') == 0:
                token = data.get('auth')
                print(f"\n✅ Token généré avec succès !")
                print(f"\n🔑 Votre token PCloud :")
                print(f"{token}\n")
                return token
        except Exception as e:
            pass
        
        # Méthode 2 : Essayer avec digest authentication
        try:
            print("   Méthode 2/3 : digest authentication...")
            
            # Obtenir le digest
            digest_response = requests.get(
                "https://api.pcloud.com/getdigest"
            )
            digest_data = digest_response.json()
            
            if digest_data.get('result') == 0:
                import hashlib
                digest = digest_data.get('digest')
                
                # Créer le hash avec digest
                password_digest = hashlib.sha1((password + digest).encode()).hexdigest()
                
                # Se connecter avec le digest
                response = requests.get(
                    "https://api.pcloud.com/userinfo",
                    params={
                        'getauth': 1,
                        'logout': 1,
                        'username': username,
                        'passworddigest': password_digest,
                        'digest': digest
                    }
                )
                data = response.json()
                
                if data.get('result') == 0:
                    token = data.get('auth')
                    print(f"\n✅ Token généré avec succès !")
                    print(f"\n🔑 Votre token PCloud :")
                    print(f"{token}\n")
                    return token
        except Exception as e:
            pass
        
        # Méthode 3 : Essayer eapi.pcloud.com
        try:
            print("   Méthode 3/3 : eapi endpoint...")
            response = requests.get(
                "https://eapi.pcloud.com/userinfo",
                params={
                    'getauth': 1,
                    'logout': 1,
                    'username': username,
                    'password': password
                }
            )
            data = response.json()
            
            if data.get('result') == 0:
                token = data.get('auth')
                print(f"\n✅ Token généré avec succès !")
                print(f"\n🔑 Votre token PCloud :")
                print(f"{token}\n")
                return token
        except Exception as e:
            pass
        
        # Si toutes les méthodes échouent
        print(f"\n❌ Échec de toutes les méthodes d'authentification")
        print(f"\nℹ️  Possibles raisons :")
        print(f"   • Identifiants incorrects")
        print(f"   • 2FA activé (utilisez OAuth2 ou un App Password)")
        print(f"   • Région européenne (compte sur eapi.pcloud.com)")
        print(f"\n💡 Solutions :")
        print(f"   • Vérifiez vos identifiants sur pcloud.com")
        print(f"   • Si 2FA est activé, générez un App Password :")
        print(f"     https://my.pcloud.com/#page=settings&settings=tab-security")
        print(f"   • Ou utilisez l'option OAuth2 (option 2)")
        return None
    
    def oauth_flow(self, client_id):
        """Méthode OAuth2 : Flux complet avec navigateur"""
        self.client_id = client_id
        
        # Étape 1 : Construire l'URL d'autorisation
        auth_params = {
            'client_id': self.client_id,
            'response_type': 'code',
            'redirect_uri': self.redirect_uri
        }
        
        auth_url = f"https://my.pcloud.com/oauth2/authorize?{urlencode(auth_params)}"
        
        print(f"\n🌐 Ouverture du navigateur pour autoriser l'application...")
        print(f"URL: {auth_url}\n")
        
        # Démarrer le serveur local pour recevoir le callback
        server = self.start_callback_server()
        
        # Ouvrir le navigateur
        webbrowser.open(auth_url)
        
        print("⏳ En attente de l'autorisation...")
        
        # Attendre le code d'autorisation
        server.handle_request()
        
        if self.auth_code:
            print(f"\n✅ Code d'autorisation reçu")
            
            # Étape 2 : Échanger le code contre un token
            return self.exchange_code_for_token()
        else:
            print("\n❌ Aucun code d'autorisation reçu")
            return None
    
    def start_callback_server(self):
        """Démarrer un serveur HTTP local pour recevoir le callback OAuth"""
        parent = self
        
        class CallbackHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                # Extraire le code de l'URL
                query = self.path.split('?', 1)
                if len(query) > 1:
                    params = parse_qs(query[1])
                    parent.auth_code = params.get('code', [None])[0]
                
                # Répondre à la requête
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                
                if parent.auth_code:
                    html = "<h1>✅ Autorisation réussie !</h1><p>Vous pouvez fermer cette fenêtre.</p>"
                else:
                    html = "<h1>❌ Erreur</h1><p>Aucun code d'autorisation reçu.</p>"
                
                self.wfile.write(html.encode())
            
            def log_message(self, format, *args):
                pass  # Supprimer les logs
        
        server = HTTPServer(('localhost', 8080), CallbackHandler)
        return server
    
    def exchange_code_for_token(self):
        """Échanger le code d'autorisation contre un access token"""
        try:
            response = requests.get(
                "https://api.pcloud.com/oauth2_token",
                params={
                    'client_id': self.client_id,
                    'code': self.auth_code
                }
            )
            
            data = response.json()
            
            if data.get('result') == 0:
                token = data.get('access_token')
                print(f"\n✅ Token d'accès obtenu !")
                print(f"\n🔑 Votre token PCloud :")
                print(f"{token}\n")
                return token
            else:
                error = data.get('error', 'Erreur inconnue')
                print(f"\n❌ Erreur : {error}")
                return None
                
        except Exception as e:
            print(f"\n❌ Erreur : {str(e)}")
            return None

def main():
    print("="*60)
    print("    PCloud Token Generator")
    print("="*60)
    print()
    print("Choisissez votre méthode de génération de token :")
    print()
    print("1. Avec identifiants (email + mot de passe)")
    print("2. Avec OAuth2 (nécessite un client_id)")
    print()
    
    choice = input("Votre choix (1 ou 2) : ").strip()
    
    generator = PCloudTokenGenerator()
    
    if choice == "1":
        print()
        username = input("Email PCloud : ").strip()
        password = input("Mot de passe : ").strip()
        
        token = generator.generate_with_credentials(username, password)
        
        if token:
            print("💾 Copiez ce token dans votre application PCloud Browser")
            
    elif choice == "2":
        print()
        print("ℹ️  Pour utiliser OAuth2, vous devez d'abord créer une application sur :")
        print("   https://docs.pcloud.com/")
        print()
        
        client_id = input("Client ID de votre app : ").strip()
        
        if client_id:
            token = generator.oauth_flow(client_id)
            
            if token:
                print("💾 Copiez ce token dans votre application PCloud Browser")
        else:
            print("\n❌ Client ID requis pour OAuth2")
    else:
        print("\n❌ Choix invalide")

if __name__ == "__main__":
    main()
