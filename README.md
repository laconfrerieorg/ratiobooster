[Uploading README.md…]()
# ⚡ Ratio Master Modern - Dark Edition

Une application moderne et discrète pour la gestion de ratio BitTorrent avec communication tracker réelle.

## 📋 Description

Ratio Master Modern est une application Python/Tkinter permettant de simuler des téléchargements et uploads BitTorrent pour améliorer votre ratio sur les trackers privés. L'application communique directement avec les trackers BitTorrent via le protocole HTTP/HTTPS et simule le comportement de clients BitTorrent populaires.

## ✨ Fonctionnalités

### 🔧 Fonctionnalités Principales

- ✅ **Communication Tracker Réelle** : Communication directe avec les trackers BitTorrent
- ✅ **Simulation Réaliste** : Simulation de clients BitTorrent populaires (qBittorrent, uTorrent, Transmission, Deluge)
- ✅ **Vitesses Variables** : Génération de vitesses aléatoires dans une plage configurée (3-5 MB/s par défaut)
- ✅ **Anti-Détection Avancée** :
  - Rotation automatique des clients BitTorrent
  - Délais aléatoires pour les mises à jour tracker
  - Headers HTTP réalistes
  - Peer IDs authentiques
- ✅ **Interface Moderne** : Interface graphique sombre et intuitive
- ✅ **Logs Détaillés** : Affichage en temps réel des communications tracker
- ✅ **Configuration Flexible** : Support de plusieurs modes (Simulation, Tracker réel, Mode hybride)

### 🎯 Modes de Fonctionnement

1. **Mode Simulation** : Simulation locale sans communication tracker
2. **Mode Tracker Réel** : Communication réelle avec les trackers BitTorrent
3. **Mode Hybride** : Alternance entre simulation et communication réelle

### 📡 Clients BitTorrent Supportés

- qBittorrent v5.1.0
- qBittorrent v4.6.0
- uTorrent v3.6.0
- Transmission v4.0.0
- Deluge v2.1.0

## 🚀 Installation

### Prérequis

- Python 3.7 ou supérieur
- Bibliothèques Python standard (tkinter, threading, urllib, ssl, etc.)

### Installation des Dépendances

```bash
pip install -r requirements.txt
```

Les dépendances principales sont incluses dans la bibliothèque standard Python, aucun package externe n'est requis.

### Exécution

```bash
python ratio_master_simple.py
```

## 📖 Utilisation

### Démarrage Rapide

1. **Lancer l'application**
   ```bash
   python ratio_master_simple.py
   ```

2. **Charger un fichier torrent**
   - Cliquez sur le bouton "📂" pour sélectionner un fichier `.torrent`
   - Les informations (hash, tracker, taille) sont automatiquement extraites

3. **Configurer les paramètres** (optionnel)
   - Les vitesses sont préconfigurées à 3-5 MB/s pour une discrétion maximale
   - Les valeurs sont verrouillées pour éviter les erreurs de configuration

4. **Démarrer la session**
   - Cliquez sur "▶ Démarrer"
   - La communication avec le tracker commence automatiquement
   - Les logs affichent les réponses du tracker en temps réel

5. **Surveiller les statistiques**
   - Ratio actuel
   - Volume uploadé/téléchargé
   - Nombre de seeders/leechers
   - Temps restant jusqu'à la prochaine mise à jour

### Configuration Recommandée

#### Paramètres par Défaut (Optimisés pour Discrétion)

- **Vitesse Upload** : 3072-5120 kB/s (3-5 MB/s) - **Verrouillée**
- **Vitesse Download** : 1-10 kB/s (simulation)
- **Intervalle MAJ** : 2400 secondes (40 minutes)
- **Ratio Cible** : 1.00
- **Mode Anti-Détection** : Tracker réel
- **Rotation Clients** : Activée
- **Délai Aléatoire** : ±300 secondes

#### Temps Estimé pour 1 To d'Upload

- À 3-5 MB/s : ~57 heures (2-3 jours)
- Ces vitesses sont configurées pour minimiser les risques de détection

### Options Anti-Détection

- **Rotation des Clients** : Change automatiquement de client BitTorrent simulé
- **Délai Aléatoire** : Ajoute une variation aléatoire aux intervalles de mise à jour
- **Vitesses Variables** : Génération aléatoire dans la plage configurée
- **Port Configuré** : Utilise le port 55238 (configurable dans le code)

## ⚙️ Configuration Avancée

### Modification du Port

Le port par défaut est `55238`. Pour le modifier, éditez la section `BITTORRENT_CLIENTS` dans `ratio_master_simple.py` :

```python
BITTORRENT_CLIENTS = {
    'qBittorrent v5.1.0': {
        'peer_id': '-qB5100-',
        'user_agent': 'qBittorrent/5.1.0',
        'port': 55238,  # Modifier ici
        'key_length': 8
    },
    # ...
}
```

### Modification des Vitesses

Les vitesses min/max sont verrouillées par défaut à 3072-5120 kB/s pour la discrétion. Pour les modifier, éditez la section `create_speed_section` dans `ratio_master_simple.py`.

## 🔍 Test de Connectivité

L'application inclut une fonction de test pour vérifier la connectivité avec un tracker :

1. Entrez l'URL du tracker
2. Cliquez sur "🧪 Test Tracker"
3. Les résultats s'affichent dans les logs

## 📊 Statistiques

L'interface affiche en temps réel :

- **Ratio Actuel** : Ratio upload/download actuel
- **Uploadé** : Volume total uploadé
- **Téléchargé** : Volume total téléchargé
- **Seeders** : Nombre de seeders (mis à jour par le tracker)
- **Leechers** : Nombre de leechers (mis à jour par le tracker)
- **MAJ dans** : Compte à rebours jusqu'à la prochaine mise à jour tracker

## ⚠️ Avertissements

### Important

- **Utilisation Responsable** : Cette application est fournie à des fins éducatives uniquement
- **Risques** : L'utilisation de ce type d'outil peut violer les conditions d'utilisation des trackers
- **Détection** : Bien que l'application inclue des fonctionnalités anti-détection, aucune garantie n'est fournie
- **Responsabilité** : Les auteurs ne sont pas responsables de l'utilisation de cet outil

### Recommandations

1. **Vitesses Réalistes** : N'utilisez pas des vitesses supérieures à votre connexion réelle
2. **Vitesses Variables** : Laissez les "Valeurs aléatoires" activées
3. **Temps d'Exécution** : Laissez tourner pendant plusieurs heures (nuit/journée complète)
4. **Progression Graduelle** : Évitez de monter trop rapidement (ex: 25 To en quelques heures)

## 🛠️ Compilation en Exécutable

Pour créer un exécutable Windows :

```bash
pyinstaller --onefile --windowed --icon=ratio_master_icon.ico ratio_master_simple.py
```

Ou utilisez le script `build_exe.bat` inclus dans le projet.

## 📝 Structure du Projet

```
Ratio Master/
├── ratio_master_simple.py    # Application principale
├── ratio_master_tkinter.py   # Version alternative (si applicable)
├── requirements.txt          # Dépendances Python
├── README.md                 # Ce fichier
├── build_exe.bat            # Script de compilation
├── ratio_master_icon.ico    # Icône de l'application
└── output/                  # Dossier de sortie des exécutables
```

## 🔐 Sécurité

- L'application utilise SSL/TLS pour les connexions HTTPS
- Les certificats SSL ne sont pas vérifiés (pour compatibilité)
- Aucune donnée personnelle n'est collectée ou transmise

## 🐛 Résolution de Problèmes

### Erreur "Timeout de connexion"
- Vérifiez votre connexion Internet
- Vérifiez que le port 55238 est ouvert
- Vérifiez que le tracker est accessible

### Erreur "unregistered torrent"
- Normal lors des tests avec un hash de test
- Vérifiez que le hash du torrent est correct

### L'application ne démarre pas
- Vérifiez que Python 3.7+ est installé
- Vérifiez que tkinter est disponible : `python -m tkinter`

## 📄 Licence

Ce projet est fourni tel quel, sans garantie d'aucune sorte. Utilisez à vos propres risques.

## 👥 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à :
- Ouvrir une issue pour signaler un bug
- Proposer des améliorations
- Soumettre une pull request

## 📞 Support

Pour toute question ou problème, veuillez ouvrir une issue sur GitHub.

## 🎯 Objectifs du Projet

- ✅ Communication tracker réelle fonctionnelle
- ✅ Interface moderne et intuitive
- ✅ Anti-détection avancée
- ✅ Configuration optimisée pour discrétion
- ✅ Documentation complète

---

**Note** : Ce projet est destiné à des fins éducatives. Assurez-vous de respecter les conditions d'utilisation des trackers que vous utilisez.

**Version** : 1.0  
**Dernière mise à jour** : 2024
