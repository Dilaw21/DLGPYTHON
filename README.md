Walid Nachef

📧 nachef.walid@gmail.com

Projet développé pour l'automatisation de l'importation des relevés bancaires vers DLG PCPAI Comptabilité et la génération automatique des écritures comptables.
# Convertisseur de Relevés Bancaires vers DLG

## Présentation

Cette application Python permet de convertir automatiquement des relevés bancaires au format PDF, Excel ou CSV en un fichier d'écritures comptables compatible avec le logiciel DLG P Comptabilité.

L'objectif est d'automatiser la saisie comptable des opérations bancaires en générant un journal comptable équilibré à partir des mouvements du relevé.

⚠️ Ce logiciel a été principalement validé sur des relevés bancaires issus de BEA Bank et CPA Bank. Il est recommandé de vérifier les écritures générées avant utilisation en production.

---

# Fonctionnalités

## Formats pris en charge

* PDF (.pdf)
* Excel (.xlsx, .xls)
* CSV (.csv)

---

## Détection automatique des colonnes

L'application identifie automatiquement :

* Date
* Libellé / Description
* Débit
* Crédit
* Référence (optionnelle)

Même lorsque les intitulés diffèrent selon la banque.

---

## Extraction des relevés PDF

Le module PDF :

* Nettoie les en-têtes et pieds de page inutiles
* Extrait les transactions
* Récupère :

  * Date opération
  * Référence
  * Libellé
  * Date valeur
  * Débit
  * Crédit

---

## Génération automatique des écritures comptables

Pour chaque opération bancaire, le programme génère automatiquement une écriture comptable en partie double.

### Exemple : Paiement fournisseur

| Compte              | Débit  | Crédit |
| ------------------- | ------ | ------ |
| 401000 Fournisseurs | 10 000 | 0      |
| 512000 Banque       | 0      | 10 000 |

### Exemple : Encaissement client

| Compte         | Débit | Crédit |
| -------------- | ----- | ------ |
| 512000 Banque  | 5 000 | 0      |
| 411000 Clients | 0     | 5 000  |

---

# Correspondance automatique des comptes

Les libellés sont analysés afin d'affecter automatiquement un compte comptable.

| Mot-clé détecté | Compte |
| --------------- | ------ |
| FRAIS           | 627000 |
| CHQ             | 401000 |
| CHEQUE          | 401000 |
| VRT             | 411000 |
| VERSEMENT       | 455100 |

Si aucun mot-clé n'est trouvé :

```text
999999
```

sera utilisé comme compte par défaut.

---

# Prérequis

## Version Python

Python 3.9 ou supérieure.

---

## Dépendances

Installation des bibliothèques nécessaires :

```bash
pip install pandas openpyxl pdfplumber
```

Pour l'interface graphique (optionnelle) :

```bash
pip install tkinterdnd2
```

---

# Installation

Cloner le projet :

```bash
git clone https://github.com/votre-utilisateur/bank-to-dlg.git
cd bank-to-dlg
```

Installer les dépendances :

```bash
pip install -r requirements.txt
```

---

# Utilisation

## Traitement d'un relevé PDF

```bash
python script.py releve.pdf
```

## Traitement d'un fichier Excel

```bash
python script.py releve.xlsx
```

## Traitement d'un fichier CSV

```bash
python script.py releve.csv
```

---

# Fichier généré

Le programme crée automatiquement :

```text
dlg_export.xlsx
```

Ce fichier contient les colonnes suivantes :

| Colonne   | Description                |
| --------- | -------------------------- |
| PIECE     | Numéro de pièce comptable  |
| DATE      | Date comptable             |
| REFERENCE | Référence bancaire         |
| LIBELLE   | Description de l'opération |
| COMPTE    | Compte comptable           |
| DEBIT     | Montant débit              |
| CREDIT    | Montant crédit             |

---

## Exemple de sortie

| PIECE | DATE     | REFERENCE | LIBELLE              | COMPTE | DEBIT | CREDIT |
| ----- | -------- | --------- | -------------------- | ------ | ----- | ------ |
| 00001 | 20250501 | CHQ123    | Paiement fournisseur | 401000 | 1500  | 0      |
| 00001 | 20250501 | CHQ123    | Paiement fournisseur | 512000 | 0     | 1500   |

---

# Configuration des comptes

Les correspondances comptables peuvent être modifiées dans :

```python
ACCOUNT_MAPPING = {
    "FRAIS": "627000",
    "CHQ": "401000",
    "CHEQUE": "401000",
    "VRT": "411000",
    "VERSEMENT": "455100"
}
```

Comptes par défaut :

```python
BANK_ACCOUNT = "512000"
FALLBACK_ACCOUNT = "999999"
```

---

# Structure du projet

```text
Projet/
│
├── script.py
├── README.md
├── requirements.txt
└── dlg_export.xlsx
```

---

# Gestion des erreurs

Le programme détecte notamment :

* Format de fichier non supporté
* Colonnes obligatoires manquantes
* Dates invalides
* Relevés vides
* Erreurs d'extraction PDF

Exemple :

```text
ERROR Colonnes manquantes : date, debit
```

---

# Évolutions prévues

* Interface graphique complète
* Glisser-déposer des fichiers
* Configuration des comptes via fichier externe
* Import direct vers DLG
* Traitement de plusieurs relevés simultanément
* OCR pour les PDF scannés
* Version Web (Flask / Django)
* Intelligence artificielle pour la reconnaissance des opérations

---

# Cas d'utilisation

Cette application est destinée :

* Aux comptables
* Aux cabinets d'expertise comptable
* Aux PME
* Aux services financiers
* Aux utilisateurs du logiciel DLG Comptabilité

Elle permet de réduire considérablement le temps de saisie manuelle des relevés bancaires.

---

# Licence

Licence MIT

Vous êtes libre d'utiliser, modifier et distribuer ce logiciel sous réserve de conserver les mentions de licence.
