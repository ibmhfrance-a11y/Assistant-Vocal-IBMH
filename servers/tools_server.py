# servers/tools_server.py — MCP Server
# Lance ce fichier séparément : python servers/tools_server.py
# L'agent s'y connecte via stdio

import os
import subprocess
from datetime import datetime
from pathlib import Path
from fastmcp import FastMCP, Context

mcp = FastMCP("AssistantVocal")


# ══════════════════════════════════════════════════════════════════
# OUTILS FICHIERS
# ══════════════════════════════════════════════════════════════════

@mcp.tool()
def lire_fichier(chemin: str) -> str:
    """
    Lit le contenu d'un fichier texte local.
    Utilise ~ pour le dossier home (ex: ~/notes.txt).
    """
    try:
        path = Path(chemin).expanduser().resolve()
        if not path.exists():
            return f"Erreur : le fichier '{chemin}' n'existe pas."
        if not path.is_file():
            return f"Erreur : '{chemin}' n'est pas un fichier."
        return path.read_text(encoding="utf-8")
    except Exception as e:
        return f"Erreur lors de la lecture : {e}"


@mcp.tool()
def ecrire_fichier(chemin: str, contenu: str, mode: str = "ecraser") -> str:
    """
    Écrit du contenu dans un fichier local.

    Args:
        chemin: Chemin du fichier (ex: ~/notes.txt)
        contenu: Texte à écrire
        mode: 'ecraser' (remplace tout) ou 'ajouter' (à la fin)
    """
    try:
        path = Path(chemin).expanduser().resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        open_mode = "a" if mode == "ajouter" else "w"
        with open(path, open_mode, encoding="utf-8") as f:
            f.write(contenu)
        action = "ajouté à" if mode == "ajouter" else "écrit dans"
        return f"Contenu {action} '{path}' avec succès."
    except Exception as e:
        return f"Erreur lors de l'écriture : {e}"


@mcp.tool()
def lister_dossier(chemin: str = "~") -> str:
    """
    Liste les fichiers et dossiers dans un répertoire.
    Par défaut liste le dossier home.
    """
    try:
        path = Path(chemin).expanduser().resolve()
        if not path.is_dir():
            return f"Erreur : '{chemin}' n'est pas un dossier."
        items = sorted(path.iterdir())
        lignes = []
        for item in items:
            if item.name.startswith("."):
                continue  # ignore les fichiers cachés
            prefix = "📁" if item.is_dir() else "📄"
            lignes.append(f"{prefix} {item.name}")
        return "\n".join(lignes) if lignes else "Dossier vide."
    except Exception as e:
        return f"Erreur : {e}"


# ══════════════════════════════════════════════════════════════════
# OUTILS SYSTÈME
# ══════════════════════════════════════════════════════════════════

@mcp.tool()
def date_heure_actuelle() -> str:
    """
    Retourne la date et l'heure actuelle.
    Utilise cet outil quand on te demande l'heure ou la date.
    """
    maintenant = datetime.now()
    return maintenant.strftime("Nous sommes le %A %d %B %Y, il est %H:%M.")


@mcp.tool()
def executer_commande(commande: str) -> str:
    """
    Exécute une commande shell simple et retourne le résultat.
    Utilise uniquement pour des commandes sûres et non-destructives.
    Exemples : 'ls', 'pwd', 'echo bonjour', 'cat fichier.txt'

    Args:
        commande: La commande shell à exécuter
    """
    # Liste blanche de commandes autorisées (sécurité basique)
    COMMANDES_INTERDITES = ["rm", "rmdir", "sudo", "chmod", "chown", "mkfs", "dd", "format"]
    premier_mot = commande.strip().split()[0] if commande.strip() else ""

    if premier_mot in COMMANDES_INTERDITES:
        return f"Commande '{premier_mot}' non autorisée par mesure de sécurité."

    try:
        result = subprocess.run(
            commande,
            shell=True,
            capture_output=True,
            text=True,
            timeout=10,
            cwd=Path.home()
        )
        output = result.stdout.strip()
        error = result.stderr.strip()

        if result.returncode != 0:
            return f"Erreur (code {result.returncode}) : {error or 'Commande échouée'}"
        return output or "Commande exécutée (aucun output)."
    except subprocess.TimeoutExpired:
        return "Erreur : la commande a dépassé le délai de 10 secondes."
    except Exception as e:
        return f"Erreur : {e}"


# ══════════════════════════════════════════════════════════════════
# OUTILS NOTES / MÉMOIRE RAPIDE
# ══════════════════════════════════════════════════════════════════

NOTES_FILE = Path.home() / ".assistant_notes.txt"


@mcp.tool()
def ajouter_note(note: str) -> str:
    """
    Ajoute une note rapide dans le carnet de notes de l'utilisateur.
    Utile pour mémoriser une info, une tâche, une idée.

    Args:
        note: Le texte de la note à sauvegarder
    """
    try:
        timestamp = datetime.now().strftime("[%d/%m/%Y %H:%M]")
        ligne = f"{timestamp} {note}\n"
        with open(NOTES_FILE, "a", encoding="utf-8") as f:
            f.write(ligne)
        return f"Note ajoutée : {note}"
    except Exception as e:
        return f"Erreur lors de l'ajout de la note : {e}"


@mcp.tool()
def lire_notes() -> str:
    """
    Lit toutes les notes sauvegardées par l'utilisateur.
    Retourne les 20 dernières notes.
    """
    try:
        if not NOTES_FILE.exists():
            return "Aucune note pour l'instant."
        lignes = NOTES_FILE.read_text(encoding="utf-8").strip().splitlines()
        if not lignes:
            return "Le carnet de notes est vide."
        # Retourne les 20 dernières
        recentes = lignes[-20:]
        return "\n".join(recentes)
    except Exception as e:
        return f"Erreur lors de la lecture des notes : {e}"


@mcp.tool()
def calculer(expression: str) -> str:
    """
    Calcule une expression mathématique simple.
    Exemples : '2 + 2', '15 * 8', '100 / 4', '2 ** 10'

    Args:
        expression: L'expression mathématique à calculer
    """
    try:
        # Sécurité : uniquement chiffres et opérateurs
        autorise = set("0123456789+-*/.() ")
        if not all(c in autorise for c in expression):
            return "Expression non autorisée. Utilise uniquement des chiffres et +, -, *, /, (, )."
        resultat = eval(expression)  # noqa: S307
        return f"{expression} = {resultat}"
    except ZeroDivisionError:
        return "Erreur : division par zéro."
    except Exception as e:
        return f"Erreur de calcul : {e}"


# ══════════════════════════════════════════════════════════════════
# LANCEMENT
# ══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("Serveur MCP démarré (transport stdio)...")
    mcp.run(transport="stdio")
