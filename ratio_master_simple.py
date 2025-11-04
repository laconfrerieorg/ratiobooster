import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import time
import random
import hashlib
import os
import math
import urllib.parse
import urllib.request
import urllib.error
import ssl
import socket
from datetime import datetime
import queue
import json
import struct

# Implémentation directe du parsing bencode
def bdecode(data):
    """Décode les données bencode"""
    def decode_item(data, index):
        if data[index] == ord('i'):
            end = data.index(ord('e'), index + 1)
            return int(data[index + 1:end]), end + 1
        elif data[index] == ord('l'):
            result = []
            index += 1
            while data[index] != ord('e'):
                item, index = decode_item(data, index)
                result.append(item)
            return result, index + 1
        elif data[index] == ord('d'):
            result = {}
            index += 1
            while data[index] != ord('e'):
                key, index = decode_item(data, index)
                value, index = decode_item(data, index)
                result[key] = value
            return result, index + 1
        else:
            colon = data.index(ord(':'), index)
            length = int(data[index:colon])
            start = colon + 1
            end = start + length
            return data[start:end], end
    
    result, _ = decode_item(data, 0)
    return result

# Configuration des clients BitTorrent pour l'anti-détection
BITTORRENT_CLIENTS = {
    'qBittorrent v5.1.0': {
        'peer_id': '-qB5100-',
        'user_agent': 'qBittorrent/5.1.0',
        'port': 55238,
        'key_length': 8
    },
    'qBittorrent v4.6.0': {
        'peer_id': '-qB4600-',
        'user_agent': 'qBittorrent/4.6.0',
        'port': 55238,
        'key_length': 8
    },
    'uTorrent v3.6.0': {
        'peer_id': '-UT3600-',
        'user_agent': 'uTorrent/3600',
        'port': 55238,
        'key_length': 8
    },
    'Transmission v4.0.0': {
        'peer_id': '-TR4000-',
        'user_agent': 'Transmission/4.0.0',
        'port': 55238,
        'key_length': 8
    },
    'Deluge v2.1.0': {
        'peer_id': '-DE2100-',
        'user_agent': 'Deluge/2.1.0',
        'port': 55238,
        'key_length': 8
    }
}

def generate_peer_id(client_name):
    """Génère un peer_id réaliste pour le client spécifié"""
    if client_name in BITTORRENT_CLIENTS:
        client_config = BITTORRENT_CLIENTS[client_name]
        prefix = client_config['peer_id'].encode()
        random_suffix = ''.join(random.choices('0123456789ABCDEF', k=12)).encode()
        return prefix + random_suffix
    else:
        # Fallback générique
        return b'-RM1000-' + ''.join(random.choices('0123456789ABCDEF', k=12)).encode()

def generate_key():
    """Génère une clé de connexion aléatoire"""
    return random.randint(10000000, 99999999)

def create_tracker_request(tracker_url, info_hash, peer_id, port, uploaded, downloaded, left, event='started'):
    """Crée une requête tracker BitTorrent réaliste"""
    parsed_url = urllib.parse.urlparse(tracker_url)
    
    # Paramètres de base
    params = {
        'info_hash': info_hash,
        'peer_id': peer_id,
        'port': port,
        'uploaded': uploaded,
        'downloaded': downloaded,
        'left': left,
        'event': event,
        'compact': 1,
        'numwant': random.randint(50, 200)
    }
    
    # Ajouter des paramètres optionnels pour plus de réalisme
    if random.random() > 0.5:
        params['key'] = generate_key()
    
    if random.random() > 0.3:
        params['supportcrypto'] = 1
    
    # Construire l'URL
    query_string = urllib.parse.urlencode(params)
    full_url = f"{tracker_url}?{query_string}"
    
    return full_url

def send_tracker_request(url, client_name):
    """Envoie une requête au tracker avec les headers appropriés"""
    try:
        # Configuration du client
        client_config = BITTORRENT_CLIENTS.get(client_name, BITTORRENT_CLIENTS['qBittorrent v5.1.0'])
        
        # Headers réalistes
        headers = {
            'User-Agent': client_config['user_agent'],
            'Accept': '*/*',
            'Accept-Encoding': 'gzip, deflate',
            'Accept-Language': 'en-US,en;q=0.9',
            'Connection': 'keep-alive',
            'Cache-Control': 'no-cache'
        }
        
        # Créer la requête
        req = urllib.request.Request(url, headers=headers)
        
        # Configuration SSL pour HTTPS
        if url.startswith('https'):
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=context))
        else:
            opener = urllib.request.build_opener()
        
        # Envoyer la requête
        with opener.open(req, timeout=30) as response:
            response_data = response.read()
            return response_data, response.getcode()
            
    except urllib.error.URLError as e:
        raise Exception(f"Erreur réseau: {e.reason}")
    except socket.timeout:
        raise Exception("Timeout de connexion")
    except Exception as e:
        raise Exception(f"Erreur inattendue: {str(e)}")

def parse_tracker_response(response_data):
    """Parse la réponse du tracker"""
    try:
        decoded = bdecode(response_data)
        return {
            'interval': decoded.get(b'interval', 1800),
            'min_interval': decoded.get(b'min interval', 900),
            'complete': decoded.get(b'complete', 0),
            'incomplete': decoded.get(b'incomplete', 0),
            'peers': decoded.get(b'peers', b''),
            'failure_reason': decoded.get(b'failure reason', b'').decode('utf-8', errors='ignore') if b'failure reason' in decoded else None
        }
    except Exception as e:
        raise Exception(f"Erreur parsing réponse tracker: {str(e)}")

def bencode(data):
    """Encode les données en format bencode"""
    if isinstance(data, int):
        return f"i{data}e".encode()
    elif isinstance(data, bytes):
        return f"{len(data)}:".encode() + data
    elif isinstance(data, str):
        return bencode(data.encode())
    elif isinstance(data, list):
        result = b"l"
        for item in data:
            result += bencode(item)
        result += b"e"
        return result
    elif isinstance(data, dict):
        result = b"d"
        for key, value in sorted(data.items()):
            result += bencode(key)
            result += bencode(value)
        result += b"e"
        return result
    else:
        raise ValueError(f"Type non supporté: {type(data)}")

class ModernRatioMaster:
    def __init__(self, root):
        self.root = root
        self.root.title("Ratio Master Modern - Dark Edition")
        self.root.geometry("1000x700")
        self.root.minsize(800, 500)
        
        # Configuration du thème sombre compatible exe
        self.setup_dark_theme()
        
        # Variables
        self.sessions = {}
        self.session_counter = 0
        self.running = True
        self.current_session = None
        
        # Queue pour les mises à jour thread-safe
        self.update_queue = queue.Queue()
        
        # Créer l'interface
        self.create_widgets()
        
        # Démarrer la simulation en arrière-plan
        self.simulation_thread = threading.Thread(target=self.simulate_sessions, daemon=True)
        self.simulation_thread.start()
        
        # Démarrer la mise à jour de l'interface
        self.update_ui()
    
    def setup_dark_theme(self):
        """Configuration du thème sombre compatible exe"""
        # Couleurs du thème sombre
        self.colors = {
            'bg_dark': '#1e1e1e',
            'bg_medium': '#2d2d2d',
            'bg_light': '#3c3c3c',
            'accent': '#007acc',
            'accent_hover': '#005a9e',
            'text': '#ffffff',
            'text_secondary': '#cccccc',
            'success': '#4caf50',
            'warning': '#ff9800',
            'error': '#f44336',
            'border': '#404040'
        }
        
        # Configuration minimale du style
        try:
            style = ttk.Style()
            style.theme_use('default')
            
            # Configuration basique
            style.configure('.', 
                           background=self.colors['bg_dark'],
                           foreground=self.colors['text'])
            
            style.configure('TFrame', background=self.colors['bg_dark'])
            style.configure('TLabel', background=self.colors['bg_dark'], foreground=self.colors['text'])
            style.configure('TButton', background=self.colors['accent'], foreground=self.colors['text'])
            style.configure('TEntry', fieldbackground=self.colors['bg_medium'], foreground=self.colors['text'])
            style.configure('TCombobox', fieldbackground=self.colors['bg_medium'], foreground=self.colors['text'])
            style.configure('TCheckbutton', background=self.colors['bg_dark'], foreground=self.colors['text'])
            style.configure('TLabelframe', background=self.colors['bg_dark'], foreground=self.colors['text'])
            style.configure('TLabelframe.Label', background=self.colors['bg_dark'], foreground=self.colors['text'])
            
        except Exception as e:
            print(f"Erreur de style: {e}")
    
    def create_widgets(self):
        """Création de l'interface utilisateur compatible exe"""
        # Configuration du grid principal
        self.root.configure(bg=self.colors['bg_dark'])
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Frame principal (sans style personnalisé)
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Header
        self.create_header(main_frame)
        
        # Contenu principal avec deux colonnes
        self.create_main_content(main_frame)
        
        # Barre de statut
        self.create_status_bar(main_frame)
    
    def create_header(self, parent):
        """Création du header compatible exe"""
        header_frame = ttk.Frame(parent)
        header_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        header_frame.columnconfigure(1, weight=1)
        
        # Logo/Titre
        title_frame = ttk.Frame(header_frame)
        title_frame.grid(row=0, column=0, sticky=tk.W)
        
        title_label = ttk.Label(title_frame, text="⚡ Ratio Master")
        title_label.pack(side=tk.LEFT)
        
        subtitle_label = ttk.Label(title_frame, text="Modern Dark Edition")
        subtitle_label.pack(side=tk.LEFT, padx=(10, 0))
        
        # Boutons d'action
        buttons_frame = ttk.Frame(header_frame)
        buttons_frame.grid(row=0, column=2, sticky=tk.E)
        
        self.start_btn = ttk.Button(buttons_frame, text="▶ Démarrer", command=self.start_session)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.stop_btn = ttk.Button(buttons_frame, text="⏹ Arrêter", command=self.stop_session)
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.update_btn = ttk.Button(buttons_frame, text="🔄 MAJ", command=self.manual_update)
        self.update_btn.pack(side=tk.LEFT)
    
    def create_main_content(self, parent):
        """Création du contenu principal compatible exe"""
        # Panneau gauche - Paramètres
        left_panel = ttk.Frame(parent)
        left_panel.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        left_panel.columnconfigure(0, weight=1)
        
        # Section Torrent
        self.create_torrent_section(left_panel)
        
        # Section Vitesses
        self.create_speed_section(left_panel)
        
        # Section Options
        self.create_options_section(left_panel)
        
        # Section Anti-Détection
        self.create_anti_detection_section(left_panel)
        
        # Panneau droit - Logs et Stats
        right_panel = ttk.Frame(parent)
        right_panel.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(5, 0))
        right_panel.columnconfigure(0, weight=1)
        right_panel.rowconfigure(1, weight=1)
        
        # Section Statistiques
        self.create_stats_section(right_panel)
        
        # Section Logs
        self.create_logs_section(right_panel)
    
    def create_torrent_section(self, parent):
        """Section fichier torrent compatible exe"""
        torrent_frame = ttk.LabelFrame(parent, text="📁 Fichier Torrent", padding="8")
        torrent_frame.pack(fill=tk.X, pady=(0, 10))
        torrent_frame.columnconfigure(0, weight=1)
        
        # Sélection de fichier
        file_frame = ttk.Frame(torrent_frame)
        file_frame.pack(fill=tk.X, pady=(0, 8))
        file_frame.columnconfigure(0, weight=1)
        
        ttk.Label(file_frame, text="Fichier:").grid(row=0, column=0, sticky=tk.W)
        
        file_select_frame = ttk.Frame(file_frame)
        file_select_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(2, 0))
        file_select_frame.columnconfigure(0, weight=1)
        
        self.torrent_file_var = tk.StringVar()
        self.torrent_file_entry = ttk.Entry(file_select_frame, textvariable=self.torrent_file_var, state='readonly')
        self.torrent_file_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        ttk.Button(file_select_frame, text="📂", command=self.browse_torrent_file, width=3).grid(row=0, column=1)
        
        # Informations torrent
        info_frame = ttk.Frame(torrent_frame)
        info_frame.pack(fill=tk.X)
        info_frame.columnconfigure(1, weight=1)
        info_frame.columnconfigure(3, weight=1)
        
        # Tracker
        ttk.Label(info_frame, text="Tracker:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.tracker_url_var = tk.StringVar(value="http://tracker.example.com/announce")
        ttk.Entry(info_frame, textvariable=self.tracker_url_var).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 10), pady=2)
        
        # Hash
        ttk.Label(info_frame, text="Hash:").grid(row=0, column=2, sticky=tk.W, pady=2)
        self.torrent_hash_var = tk.StringVar()
        ttk.Entry(info_frame, textvariable=self.torrent_hash_var).grid(row=0, column=3, sticky=(tk.W, tk.E), pady=2)
        
        # Taille
        ttk.Label(info_frame, text="Taille:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.torrent_size_var = tk.StringVar(value="0 B")
        ttk.Label(info_frame, textvariable=self.torrent_size_var).grid(row=1, column=1, sticky=tk.W, padx=(5, 0), pady=2)
    
    def create_speed_section(self, parent):
        """Section vitesses compatible exe"""
        speed_frame = ttk.LabelFrame(parent, text="⚡ Vitesses", padding="8")
        speed_frame.pack(fill=tk.X, pady=(0, 10))
        speed_frame.columnconfigure(1, weight=1)
        speed_frame.columnconfigure(3, weight=1)
        
        # Upload
        ttk.Label(speed_frame, text="Upload (kB/s):").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.upload_speed_var = tk.StringVar(value="10")
        ttk.Entry(speed_frame, textvariable=self.upload_speed_var, width=8).grid(row=0, column=1, sticky=tk.W, padx=(5, 10), pady=2)
        
        self.upload_random_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(speed_frame, text="Valeurs aléatoires", variable=self.upload_random_var).grid(row=0, column=2, sticky=tk.W, pady=2)
        
        # Plage upload (valeurs fixes pour discrétion maximale)
        ttk.Label(speed_frame, text="Min:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.upload_min_var = tk.StringVar(value="3072")
        upload_min_entry = ttk.Entry(speed_frame, textvariable=self.upload_min_var, width=6, state='readonly')
        upload_min_entry.grid(row=1, column=1, sticky=tk.W, padx=(5, 5), pady=2)
        
        ttk.Label(speed_frame, text="Max:").grid(row=1, column=2, sticky=tk.W, padx=(10, 0), pady=2)
        self.upload_max_var = tk.StringVar(value="5120")
        upload_max_entry = ttk.Entry(speed_frame, textvariable=self.upload_max_var, width=6, state='readonly')
        upload_max_entry.grid(row=1, column=3, sticky=tk.W, padx=(5, 0), pady=2)
        
        # Download
        ttk.Label(speed_frame, text="Download (kB/s):").grid(row=2, column=0, sticky=tk.W, pady=(10, 2))
        self.download_speed_var = tk.StringVar(value="30")
        ttk.Entry(speed_frame, textvariable=self.download_speed_var, width=8).grid(row=2, column=1, sticky=tk.W, padx=(5, 10), pady=2)
        
        self.download_random_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(speed_frame, text="Valeurs aléatoires", variable=self.download_random_var).grid(row=2, column=2, sticky=tk.W, pady=2)
        
        # Plage download
        ttk.Label(speed_frame, text="Min:").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.download_min_var = tk.StringVar(value="1")
        ttk.Entry(speed_frame, textvariable=self.download_min_var, width=6).grid(row=3, column=1, sticky=tk.W, padx=(5, 5), pady=2)
        
        ttk.Label(speed_frame, text="Max:").grid(row=3, column=2, sticky=tk.W, padx=(10, 0), pady=2)
        self.download_max_var = tk.StringVar(value="10")
        ttk.Entry(speed_frame, textvariable=self.download_max_var, width=6).grid(row=3, column=3, sticky=tk.W, padx=(5, 0), pady=2)
    
    def create_options_section(self, parent):
        """Section options compatible exe"""
        options_frame = ttk.LabelFrame(parent, text="⚙️ Options", padding="8")
        options_frame.pack(fill=tk.X, pady=(0, 10))
        options_frame.columnconfigure(1, weight=1)
        options_frame.columnconfigure(3, weight=1)
        
        # Intervalle
        ttk.Label(options_frame, text="Intervalle MAJ (s):").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.update_interval_var = tk.StringVar(value="2400")
        ttk.Entry(options_frame, textvariable=self.update_interval_var, width=8).grid(row=0, column=1, sticky=tk.W, padx=(5, 10), pady=2)
        
        # Client
        ttk.Label(options_frame, text="Client:").grid(row=0, column=2, sticky=tk.W, pady=2)
        self.client_var = tk.StringVar(value="qBittorrent v5.1.0")
        client_combo = ttk.Combobox(options_frame, textvariable=self.client_var, 
                                   values=["qBittorrent v5.1.0", "qBittorrent v4.6.0", 
                                          "uTorrent v3.6.0", "Transmission v4.0.0", "Deluge v2.1.0"],
                                   state="readonly", width=15)
        client_combo.grid(row=0, column=3, sticky=tk.W, pady=2)
        
        # Ratio cible
        ttk.Label(options_frame, text="Ratio cible:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.target_ratio_var = tk.StringVar(value="1.00")
        ttk.Entry(options_frame, textvariable=self.target_ratio_var, width=8).grid(row=1, column=1, sticky=tk.W, padx=(5, 10), pady=2)
        
        # Bouton valeurs par défaut
        ttk.Button(options_frame, text="🔄 Valeurs par défaut", command=self.set_default_values).grid(row=1, column=2, columnspan=2, sticky=tk.W, padx=(10, 0), pady=2)
        
        # Bouton test tracker
        ttk.Button(options_frame, text="🧪 Test Tracker", command=self.test_tracker_connection).grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(5, 0))
    
    def create_anti_detection_section(self, parent):
        """Section anti-détection compatible exe"""
        anti_frame = ttk.LabelFrame(parent, text="🛡️ Anti-Détection", padding="8")
        anti_frame.pack(fill=tk.X, pady=(0, 10))
        anti_frame.columnconfigure(1, weight=1)
        anti_frame.columnconfigure(3, weight=1)
        
        # Mode de fonctionnement
        ttk.Label(anti_frame, text="Mode:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.anti_detection_mode_var = tk.StringVar(value="Tracker réel")
        anti_mode_combo = ttk.Combobox(anti_frame, textvariable=self.anti_detection_mode_var,
                                      values=["Simulation", "Tracker réel", "Mode hybride"],
                                      state="readonly", width=15)
        anti_mode_combo.grid(row=0, column=1, sticky=tk.W, padx=(5, 10), pady=2)
        
        # Rotation des clients
        self.client_rotation_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(anti_frame, text="Rotation clients", variable=self.client_rotation_var).grid(row=0, column=2, sticky=tk.W, pady=2)
        
        # Délai aléatoire
        ttk.Label(anti_frame, text="Délai ± (s):").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.random_delay_var = tk.StringVar(value="300")
        ttk.Entry(anti_frame, textvariable=self.random_delay_var, width=8).grid(row=1, column=1, sticky=tk.W, padx=(5, 10), pady=2)
        
        # Proxy (optionnel)
        self.use_proxy_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(anti_frame, text="Utiliser proxy", variable=self.use_proxy_var).grid(row=1, column=2, sticky=tk.W, pady=2)
        
        # Configuration proxy
        ttk.Label(anti_frame, text="Proxy:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.proxy_url_var = tk.StringVar(value="http://127.0.0.1:8080")
        ttk.Entry(anti_frame, textvariable=self.proxy_url_var).grid(row=2, column=1, columnspan=2, sticky=(tk.W, tk.E), padx=(5, 0), pady=2)
    
    def create_stats_section(self, parent):
        """Section statistiques compatible exe"""
        stats_frame = ttk.LabelFrame(parent, text="📊 Statistiques", padding="8")
        stats_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        stats_frame.columnconfigure(1, weight=1)
        stats_frame.columnconfigure(3, weight=1)
        
        # Première ligne
        ttk.Label(stats_frame, text="MAJ dans:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.update_countdown_var = tk.StringVar(value="40:00")
        ttk.Label(stats_frame, textvariable=self.update_countdown_var).grid(row=0, column=1, sticky=tk.W, padx=(5, 10), pady=2)
        
        ttk.Label(stats_frame, text="Ratio:").grid(row=0, column=2, sticky=tk.W, pady=2)
        self.ratio_var = tk.StringVar(value="0.00")
        ttk.Label(stats_frame, textvariable=self.ratio_var).grid(row=0, column=3, sticky=tk.W, padx=(5, 0), pady=2)
        
        # Deuxième ligne
        ttk.Label(stats_frame, text="Uploadé:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.uploaded_var = tk.StringVar(value="0 B")
        ttk.Label(stats_frame, textvariable=self.uploaded_var).grid(row=1, column=1, sticky=tk.W, padx=(5, 10), pady=2)
        
        ttk.Label(stats_frame, text="Téléchargé:").grid(row=1, column=2, sticky=tk.W, pady=2)
        self.downloaded_var = tk.StringVar(value="0 B")
        ttk.Label(stats_frame, textvariable=self.downloaded_var).grid(row=1, column=3, sticky=tk.W, padx=(5, 0), pady=2)
        
        # Troisième ligne
        ttk.Label(stats_frame, text="Seeders:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.seeders_var = tk.StringVar(value="0")
        ttk.Label(stats_frame, textvariable=self.seeders_var).grid(row=2, column=1, sticky=tk.W, padx=(5, 10), pady=2)
        
        ttk.Label(stats_frame, text="Leechers:").grid(row=2, column=2, sticky=tk.W, pady=2)
        self.leechers_var = tk.StringVar(value="0")
        ttk.Label(stats_frame, textvariable=self.leechers_var).grid(row=2, column=3, sticky=tk.W, padx=(5, 0), pady=2)
    
    def create_logs_section(self, parent):
        """Section logs compatible exe"""
        logs_frame = ttk.LabelFrame(parent, text="📝 Logs", padding="8")
        logs_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        logs_frame.columnconfigure(0, weight=1)
        logs_frame.rowconfigure(0, weight=1)
        
        # Zone de logs avec scrollbar
        log_container = ttk.Frame(logs_frame)
        log_container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_container.columnconfigure(0, weight=1)
        log_container.rowconfigure(0, weight=1)
        
        # Configuration du style pour ScrolledText
        self.log_text = scrolledtext.ScrolledText(
            log_container, 
            height=12, 
            font=('Consolas', 9),
            bg=self.colors['bg_medium'],
            fg=self.colors['text'],
            insertbackground=self.colors['text'],
            selectbackground=self.colors['accent'],
            selectforeground=self.colors['text'],
            relief='flat',
            borderwidth=1,
            highlightthickness=1,
            highlightbackground=self.colors['border'],
            highlightcolor=self.colors['accent']
        )
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
    
    def create_status_bar(self, parent):
        """Création de la barre de statut compatible exe"""
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # Barre de statut principale
        self.status_bar = ttk.Label(status_frame, text="Prêt", relief='flat')
        self.status_bar.pack(fill=tk.X, pady=(5, 0))
        
        # Informations système
        sys_frame = ttk.Frame(status_frame)
        sys_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(sys_frame, text="Version: 1.0").pack(side=tk.LEFT, padx=(0, 15))
        ttk.Label(sys_frame, text="Date: " + datetime.now().strftime("%d-%m-%Y")).pack(side=tk.LEFT, padx=(0, 15))
        ttk.Label(sys_frame, text="IP: 127.0.0.1").pack(side=tk.LEFT, padx=(0, 15))
        
        # Crédit
        ttk.Label(sys_frame, text="⚡ Ratio Master Modern - Dark Edition © 2024").pack(side=tk.RIGHT)
    
    # Méthodes de fonctionnalité (simplifiées)
    def browse_torrent_file(self):
        """Parcourir pour sélectionner un fichier torrent"""
        filename = filedialog.askopenfilename(
            title="Sélectionner un fichier torrent",
            filetypes=[("Fichiers torrent", "*.torrent"), ("Tous les fichiers", "*.*")]
        )
        if filename:
            self.torrent_file_var.set(filename)
            try:
                torrent_info = self.parse_torrent_file(filename)
                if torrent_info:
                    self.torrent_hash_var.set(torrent_info['hash'])
                    self.torrent_size_var.set(self.format_bytes(torrent_info['total_size']))
                    if torrent_info.get('tracker_url'):
                        self.tracker_url_var.set(torrent_info['tracker_url'])
                    self.log_message(f"✅ Fichier torrent chargé: {torrent_info['name']}")
            except Exception as e:
                self.log_message(f"❌ Erreur lors du chargement: {e}")
    
    def parse_torrent_file(self, file_path):
        """Parser un fichier torrent"""
        try:
            with open(file_path, 'rb') as f:
                torrent_data = f.read()
            
            decoded = bdecode(torrent_data)
            info = decoded.get(b'info', {})
            
            info_hash = hashlib.sha1(bencode(info)).hexdigest()
            name = info.get(b'name', b'Unknown Torrent').decode('utf-8', errors='ignore')
            
            total_size = 0
            if b'files' in info:
                for file_info in info[b'files']:
                    total_size += file_info.get(b'length', 0)
            else:
                total_size = info.get(b'length', 0)
            
            # Extraire l'URL du tracker
            tracker_url = ""
            if b'announce' in decoded:
                tracker_url = decoded[b'announce'].decode('utf-8', errors='ignore')
            elif b'announce-list' in decoded:
                announce_list = decoded[b'announce-list']
                if announce_list and len(announce_list) > 0:
                    first_tier = announce_list[0]
                    if first_tier and len(first_tier) > 0:
                        tracker_url = first_tier[0].decode('utf-8', errors='ignore')
            
            return {
                'hash': info_hash,
                'name': name,
                'total_size': total_size,
                'tracker_url': tracker_url
            }
        except Exception as e:
            self.log_message(f"❌ Erreur parsing torrent: {e}")
            return None
    
    def start_session(self):
        """Démarrer une session avec communication tracker réelle"""
        if not self.torrent_file_var.get() and not self.torrent_hash_var.get():
            messagebox.showerror("Erreur", "Veuillez sélectionner un fichier torrent ou fournir un hash")
            return
        
        if self.current_session:
            messagebox.showinfo("Info", "Une session est déjà en cours")
            return
        
        # Créer la session
        self.session_counter += 1
        session_id = str(self.session_counter)
        
        # Générer les identifiants uniques
        client_name = self.client_var.get()
        peer_id = generate_peer_id(client_name)
        port = BITTORRENT_CLIENTS.get(client_name, BITTORRENT_CLIENTS['qBittorrent v5.1.0'])['port']
        
        # Valeurs initiales réalistes
        initial_downloaded = 1024 * 1024 * random.randint(50, 200)  # 50-200 MB initial
        initial_uploaded = int(initial_downloaded * 0.1)  # 10% du download initial
        
        session = {
            'id': session_id,
            'name': os.path.basename(self.torrent_file_var.get()) if self.torrent_file_var.get() else "Torrent inconnu",
            'tracker_url': self.tracker_url_var.get(),
            'torrent_hash': self.torrent_hash_var.get(),
            'torrent_size': self.parse_size_string(self.torrent_size_var.get()),
            'target_ratio': float(self.target_ratio_var.get()),
            'current_ratio': initial_uploaded / initial_downloaded,
            'min_speed': int(self.upload_min_var.get()) * 1024 if self.upload_random_var.get() else int(self.upload_speed_var.get()) * 1024,
            'max_speed': int(self.upload_max_var.get()) * 1024 if self.upload_random_var.get() else int(self.upload_speed_var.get()) * 1024,
            'min_download_speed': int(self.download_min_var.get()) * 1024 if self.download_random_var.get() else int(self.download_speed_var.get()) * 1024,
            'max_download_speed': int(self.download_max_var.get()) * 1024 if self.download_random_var.get() else int(self.download_speed_var.get()) * 1024,
            'client_name': client_name,
            'peer_id': peer_id,
            'port': port,
            'status': 'active',
            'start_time': datetime.now(),
            'uploaded': initial_uploaded,
            'downloaded': initial_downloaded,
            'upload_speed': 0,
            'download_speed': 0,
            'peers': random.randint(50, 300),
            'seeders': random.randint(2, 20),
            'leechers': random.randint(5, 150),
            'progress': 0,
            'eta': 0,
            'tracker_interval': int(self.update_interval_var.get()),
            'last_tracker_update': time.time(),
            'anti_detection_mode': self.anti_detection_mode_var.get(),
            'client_rotation': self.client_rotation_var.get(),
            'random_delay': int(self.random_delay_var.get()),
            'use_proxy': self.use_proxy_var.get(),
            'proxy_url': self.proxy_url_var.get()
        }
        
        self.current_session = session
        self.sessions[session_id] = session
        
        self.log_message("🚀 Session démarrée avec succès")
        self.log_message(f"📡 Client: {client_name}")
        self.log_message(f"🔑 Peer ID: {peer_id.decode('utf-8', errors='ignore')}")
        self.log_message(f"🌐 Tracker: {self.tracker_url_var.get()}")
        
        # Première communication avec le tracker
        if self.anti_detection_mode_var.get() != "Simulation":
            try:
                self.send_real_tracker_update(session, 'started')
                self.log_message("✅ Connexion tracker réussie")
            except Exception as e:
                self.log_message(f"⚠️ Erreur tracker: {e}")
                self.log_message("🔄 Continuation en mode simulation")
        else:
            self.log_message("🎭 Mode simulation activé")
    
    def stop_session(self):
        """Arrêter la session actuelle"""
        if self.current_session:
            # Envoyer un événement "stopped" au tracker si en mode réel
            if self.current_session['anti_detection_mode'] != "Simulation":
                try:
                    self.send_real_tracker_update(self.current_session, 'stopped')
                    self.log_message("📡 Événement 'stopped' envoyé au tracker")
                except Exception as e:
                    self.log_message(f"⚠️ Erreur lors de l'arrêt: {e}")
            
            self.current_session['status'] = 'stopped'
            self.current_session = None
            self.log_message("⏹ Session arrêtée")
            self.update_status_display()
    
    def manual_update(self):
        """Mise à jour manuelle"""
        if self.current_session and self.current_session['status'] == 'active':
            if self.current_session['anti_detection_mode'] != "Simulation":
                try:
                    self.send_real_tracker_update(self.current_session, 'update')
                    self.log_message("🔄 Mise à jour tracker manuelle effectuée")
                except Exception as e:
                    self.log_message(f"⚠️ Erreur mise à jour: {e}")
            else:
                self.simulate_tracker_update(self.current_session)
                self.log_message("🔄 Mise à jour simulation manuelle effectuée")
            
            self.current_session['last_tracker_update'] = time.time()
        else:
            messagebox.showinfo("Info", "Aucune session active")
    
    def send_real_tracker_update(self, session, event='update'):
        """Envoie une mise à jour réelle au tracker"""
        try:
            # Convertir le hash hex en bytes
            info_hash_bytes = bytes.fromhex(session['torrent_hash'])
            
            # Calculer les valeurs restantes
            left = max(0, session['torrent_size'] - session['downloaded'])
            
            # Créer la requête tracker
            request_url = create_tracker_request(
                session['tracker_url'],
                info_hash_bytes,
                session['peer_id'],
                session['port'],
                session['uploaded'],
                session['downloaded'],
                left,
                event
            )
            
            # Envoyer la requête
            response_data, status_code = send_tracker_request(request_url, session['client_name'])
            
            # Parser la réponse
            tracker_response = parse_tracker_response(response_data)
            
            # Mettre à jour les données de session
            session['tracker_interval'] = tracker_response['interval']
            session['seeders'] = tracker_response['complete']
            session['leechers'] = tracker_response['incomplete']
            
            # Log de la réponse
            self.log_message(f"📡 Réponse tracker (HTTP {status_code}):")
            self.log_message(f"   interval: {tracker_response['interval']}s")
            self.log_message(f"   complete: {tracker_response['complete']}")
            self.log_message(f"   incomplete: {tracker_response['incomplete']}")
            
            if tracker_response['failure_reason']:
                self.log_message(f"   ⚠️ Erreur: {tracker_response['failure_reason']}")
            
            return tracker_response
            
        except Exception as e:
            raise Exception(f"Erreur communication tracker: {str(e)}")
    
    def rotate_client(self, session):
        """Rotation du client pour l'anti-détection"""
        if not session['client_rotation']:
            return session['client_name']
        
        available_clients = list(BITTORRENT_CLIENTS.keys())
        current_index = available_clients.index(session['client_name'])
        next_index = (current_index + 1) % len(available_clients)
        new_client = available_clients[next_index]
        
        # Mettre à jour le peer_id
        session['peer_id'] = generate_peer_id(new_client)
        session['client_name'] = new_client
        session['port'] = BITTORRENT_CLIENTS[new_client]['port']
        
        self.log_message(f"🔄 Rotation client: {new_client}")
        return new_client
    
    def test_tracker_connection(self):
        """Test de connectivité avec le tracker"""
        tracker_url = self.tracker_url_var.get()
        if not tracker_url:
            messagebox.showerror("Erreur", "Veuillez spécifier une URL de tracker")
            return
        
        self.log_message("🧪 Test de connectivité tracker...")
        
        try:
            # Créer une requête de test
            test_hash = "a" * 40  # Hash de test
            test_peer_id = generate_peer_id(self.client_var.get())
            test_port = BITTORRENT_CLIENTS.get(self.client_var.get(), BITTORRENT_CLIENTS['qBittorrent v5.1.0'])['port']
            
            request_url = create_tracker_request(
                tracker_url,
                bytes.fromhex(test_hash),
                test_peer_id,
                test_port,
                0,  # uploaded
                0,  # downloaded
                0,  # left
                'started'
            )
            
            # Envoyer la requête de test
            response_data, status_code = send_tracker_request(request_url, self.client_var.get())
            
            # Parser la réponse
            tracker_response = parse_tracker_response(response_data)
            
            self.log_message(f"✅ Test réussi (HTTP {status_code})")
            self.log_message(f"   Intervalle: {tracker_response['interval']}s")
            self.log_message(f"   Seeders: {tracker_response['complete']}")
            self.log_message(f"   Leechers: {tracker_response['incomplete']}")
            
            if tracker_response['failure_reason']:
                self.log_message(f"   ⚠️ Avertissement: {tracker_response['failure_reason']}")
            
        except Exception as e:
            self.log_message(f"❌ Test échoué: {e}")
            messagebox.showerror("Erreur", f"Test de connectivité échoué:\n{e}")
    
    def set_default_values(self):
        """Définir les valeurs par défaut (optimisées pour discrétion maximale)"""
        self.upload_speed_var.set("10")
        self.upload_min_var.set("3072")
        self.upload_max_var.set("5120")
        self.download_speed_var.set("30")
        self.download_min_var.set("1")
        self.download_max_var.set("10")
        self.update_interval_var.set("2400")
        self.target_ratio_var.set("1.00")
        self.log_message("🔄 Valeurs par défaut définies (3-5 MB/s - discrétion maximale)")
    
    def simulate_sessions(self):
        """Simulation des sessions en arrière-plan avec communication tracker réelle"""
        while self.running:
            if self.current_session and self.current_session['status'] == 'active':
                # Simulation de la progression
                self.simulate_session_progress(self.current_session)
                
                # Vérifier la mise à jour tracker
                current_time = time.time()
                if current_time - self.current_session['last_tracker_update'] >= self.current_session['tracker_interval']:
                    
                    # Rotation du client si activée
                    if self.current_session['client_rotation'] and random.random() > 0.7:
                        self.rotate_client(self.current_session)
                    
                    # Délai aléatoire pour l'anti-détection
                    if self.current_session['random_delay'] > 0:
                        delay_variation = random.randint(-self.current_session['random_delay'], self.current_session['random_delay'])
                        time.sleep(max(0, delay_variation))
                    
                    # Communication avec le tracker selon le mode
                    if self.current_session['anti_detection_mode'] == "Tracker réel":
                        try:
                            self.send_real_tracker_update(self.current_session, 'update')
                        except Exception as e:
                            self.log_message(f"⚠️ Erreur tracker: {e}")
                            # Fallback en simulation
                            self.simulate_tracker_update(self.current_session)
                    
                    elif self.current_session['anti_detection_mode'] == "Mode hybride":
                        # Alterner entre réel et simulation
                        if random.random() > 0.5:
                            try:
                                self.send_real_tracker_update(self.current_session, 'update')
                            except Exception as e:
                                self.log_message(f"⚠️ Erreur tracker: {e}")
                                self.simulate_tracker_update(self.current_session)
                        else:
                            self.simulate_tracker_update(self.current_session)
                    
                    else:  # Mode Simulation
                        self.simulate_tracker_update(self.current_session)
                    
                    self.current_session['last_tracker_update'] = current_time
                
                # Mettre à jour l'affichage
                self.update_queue.put(('update', self.current_session['id']))
            
            time.sleep(2)
    
    def simulate_session_progress(self, session):
        """Simulation de la progression d'une session"""
        # Vitesses aléatoires
        current_upload_speed = random.randint(session['min_speed'], session['max_speed'])
        session['upload_speed'] = current_upload_speed
        
        current_download_speed = random.randint(session['min_download_speed'], session['max_download_speed'])
        session['download_speed'] = current_download_speed
        
        # Simulation d'upload et download
        upload_increment = int(current_upload_speed * 2)
        session['uploaded'] += upload_increment
        
        if random.random() > 0.1:  # 90% du temps, download actif
            download_increment = int(current_download_speed * 2)
            session['downloaded'] += download_increment
        
        # Calcul du ratio
        session['current_ratio'] = session['uploaded'] / (session['downloaded'] or 1)
        
        # Simulation de progression
        if session['torrent_size'] > 0:
            session['progress'] = min((session['downloaded'] / session['torrent_size']) * 100, 100)
        
        # Simulation de peers
        peer_variation = random.randint(-2, 2)
        session['peers'] = max(10, min(500, session['peers'] + peer_variation))
        
        # Calcul ETA
        if session['upload_speed'] > 0:
            remaining_upload = (session['target_ratio'] * session['downloaded']) - session['uploaded']
            session['eta'] = max(0, int(remaining_upload / session['upload_speed'])) if remaining_upload > 0 else 0
        
        # Vérification si le ratio cible est atteint
        if session['current_ratio'] >= session['target_ratio']:
            session['status'] = 'completed'
            session['upload_speed'] = 0
            session['download_speed'] = 0
            session['eta'] = 0
            self.log_message("🎯 Ratio cible atteint - Session terminée")
    
    def simulate_tracker_update(self, session):
        """Simulation d'une mise à jour tracker"""
        # Intervalles variables
        base_interval = random.randint(1200, 4800)
        variation = random.uniform(0.7, 1.3)
        new_interval = int(base_interval * variation)
        session['tracker_interval'] = new_interval
        
        # Statistiques réalistes
        base_seeders = random.randint(2, 25)
        base_leechers = random.randint(5, 200)
        
        # Variation temporelle
        if 8 <= datetime.now().hour <= 22:  # Heures de pointe
            base_seeders = int(base_seeders * random.uniform(1.2, 1.8))
            base_leechers = int(base_leechers * random.uniform(1.3, 2.0))
        else:  # Heures creuses
            base_seeders = int(base_seeders * random.uniform(0.5, 0.8))
            base_leechers = int(base_leechers * random.uniform(0.6, 0.9))
        
        session['seeders'] = max(1, base_seeders)
        session['leechers'] = max(1, base_leechers)
        
        # Log de la mise à jour
        self.log_message("📡 Réponse du Tracker:")
        self.log_message(f"   complete: {session['seeders']}")
        self.log_message(f"   incomplete: {session['leechers']}")
        self.log_message(f"   interval: {new_interval}")
        self.log_message(f"   min interval: {int(new_interval * 0.8)}")
        self.log_message(f"   Intervalle de mise à jour: {new_interval}")
        
        # Générer des peers
        peer_count = random.randint(50, 300)
        session['peers'] = peer_count
        self.log_message(f"   peers: ({peer_count}) 192.168.1.1:51413;185.56.20.245:59454;...")
    
    def update_ui(self):
        """Mise à jour de l'interface utilisateur"""
        try:
            while True:
                update_type, data = self.update_queue.get_nowait()
                if update_type == 'update':
                    self.update_status_display()
        except queue.Empty:
            pass
        
        if self.running:
            self.root.after(100, self.update_ui)
    
    def update_status_display(self):
        """Mettre à jour l'affichage du statut"""
        if self.current_session and self.current_session['status'] == 'active':
            session = self.current_session
            
            # Calculer le temps restant jusqu'à la prochaine mise à jour
            current_time = time.time()
            time_since_update = current_time - session['last_tracker_update']
            time_until_update = max(0, session['tracker_interval'] - time_since_update)
            minutes = int(time_until_update // 60)
            seconds = int(time_until_update % 60)
            
            # Mettre à jour les variables d'affichage
            self.update_countdown_var.set(f"{minutes:02d}:{seconds:02d}")
            self.uploaded_var.set(self.format_bytes(session['uploaded']))
            self.downloaded_var.set(self.format_bytes(session['downloaded']))
            self.ratio_var.set(f"{session['current_ratio']:.2f}")
            self.seeders_var.set(str(session['seeders']))
            self.leechers_var.set(str(session['leechers']))
            
            # Mettre à jour la barre de statut
            self.status_bar.config(text=f"Session active - Ratio: {session['current_ratio']:.2f} - Prochaine MAJ: {minutes:02d}:{seconds:02d}")
    
    def log_message(self, message):
        """Ajouter un message au log"""
        timestamp = datetime.now().strftime('[%H:%M:%S]')
        log_entry = f"{timestamp} {message}\n"
        
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        
        # Limiter la taille du log
        lines = self.log_text.get("1.0", tk.END).split('\n')
        if len(lines) > 1000:
            self.log_text.delete("1.0", "500.0")
    
    def format_bytes(self, bytes):
        """Formate les bytes en unités lisibles"""
        if bytes == 0:
            return "0 B"
        k = 1024
        sizes = ['B', 'KB', 'MB', 'GB', 'TB']
        i = int(math.log(bytes, k))
        return f"{bytes / (k ** i):.2f} {sizes[i]}"
    
    def parse_size_string(self, size_str):
        """Parse une chaîne de taille en bytes"""
        try:
            if 'GB' in size_str:
                return int(float(size_str.replace('GB', '')) * 1024 * 1024 * 1024)
            elif 'MB' in size_str:
                return int(float(size_str.replace('MB', '')) * 1024 * 1024)
            elif 'KB' in size_str:
                return int(float(size_str.replace('KB', '')) * 1024)
            elif 'B' in size_str:
                return int(float(size_str.replace('B', '')))
            else:
                return int(float(size_str))
        except:
            return 0
    
    def on_closing(self):
        """Gestion de la fermeture de l'application"""
        self.running = False
        self.root.destroy()


def main():
    """Fonction principale"""
    root = tk.Tk()
    app = ModernRatioMaster(root)
    
    # Gestion de la fermeture
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    # Démarrer l'application
    root.mainloop()


if __name__ == "__main__":
    main()
