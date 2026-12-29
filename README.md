# Dépôt RPM Fedora alimenté par GitHub Releases

Ce dépôt modèle synchronise les RPM publiés dans des GitHub Releases, génère les métadonnées RPM-MD avec `createrepo_c` et publie le résultat sur GitHub Pages.

## 1. Créer le dépôt GitHub

Crée un dépôt **public** (par exemple `fedora-rpm-repo`) et pousse le contenu de cette archive sur sa branche `main`.

```bash
git init
git add .
git commit -m "Initialise le dépôt RPM Fedora"
git branch -M main
git remote add origin https://github.com/TON_COMPTE/fedora-rpm-repo.git
git push -u origin main
```

## 2. Activer GitHub Pages

Dans le dépôt GitHub :

1. `Settings` → `Pages`
2. `Build and deployment` → `Source` : **GitHub Actions**
3. `Settings` → `Actions` → `General` : autoriser les permissions nécessaires aux workflows.
4. Dans `Settings` → `Actions` → `General` → `Workflow permissions`, choisir **Read and write permissions** si GitHub le demande. Le workflow utilise surtout `pages: write` et `id-token: write`.

## 3. Synchronisation

Le workflow `.github/workflows/publish.yml` :
- tourne toutes les 6 heures ;
- peut être lancé manuellement depuis l'onglet Actions ;
- récupère la dernière Release stable de chaque projet défini dans `sources.json` ;
- télécharge les RPM x86_64 et aarch64 ;
- vérifie le digest SHA-256 communiqué par l'API GitHub quand il est disponible ;
- retire l'ancienne version du même paquet et conserve la dernière ;
- génère les métadonnées DNF et publie le site Pages.

Pour ajouter un logiciel, ajoute une entrée dans `sources.json`. Le nom de l'architecture doit être un groupe nommé `arch` dans `asset_regex`.

## 4. Installer le dépôt sur Fedora

Après la première exécution réussie du workflow, remplace `TON_COMPTE` et `fedora-rpm-repo` par les valeurs réelles :

```bash
sudo curl -fsSL \
  https://TON_COMPTE.github.io/fedora-rpm-repo/solidcraft.repo \
  -o /etc/yum.repos.d/community-rpms.repo

sudo dnf clean all
sudo dnf makecache
sudo dnf install solidcraft
```

Mise à jour :

```bash
sudo dnf upgrade --refresh
```

## 5. SolidCraft

La configuration initiale pointe sur `tangency-labs/solidcraft`. Elle cherche les fichiers RPM Linux x86_64 et aarch64 dans la dernière Release stable.

Le projet publie également des préversions/nightlies. Elles sont volontairement ignorées pour éviter d'installer automatiquement une version de test. Pour les inclure, passe `include_prereleases` à `true` dans `sources.json`.

## Sécurité et limites

- Le RPM est téléchargé depuis la Release GitHub du projet d'origine. Le workflow vérifie le SHA-256 fourni par l'API GitHub lorsqu'il est disponible, mais cela ne remplace pas une signature vérifiée par une clé de confiance.
- SolidCraft indique que ses builds ne sont pas encore signés. Le fichier `.repo` utilise donc `gpgcheck=0`. Ne considère pas ce dépôt comme une chaîne de confiance cryptographique.
- GitHub Pages limite la taille publiée à 1 Go et applique une limite souple de bande passante de 100 Go/mois. Cette approche convient à un petit dépôt qui conserve une seule version par paquet et architecture. Pour de nombreux logiciels ou de gros RPM, garde les RPM dans GitHub Releases (ou un stockage objet) et héberge seulement les métadonnées ailleurs.
- Ce dépôt redistribue les binaires publiés par leurs auteurs. Vérifie les licences et conditions de redistribution de chaque projet avant d'ajouter un logiciel.
