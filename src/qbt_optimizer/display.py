"""Affichage terminal — couleurs, messages formatés, résumé final."""

import contextlib
import os
import platform
import sys

# Console Windows en cp1252 ou sortie redirigée : ne jamais planter sur ✓ ⚠ ╔.
for _stream in (sys.stdout, sys.stderr):
    with contextlib.suppress(AttributeError, ValueError):
        _stream.reconfigure(errors="replace")


def _supports_color():
    """Détecte si le terminal supporte les codes ANSI."""
    if os.environ.get("NO_COLOR"):
        return False
    if not (hasattr(sys.stdout, "isatty") and sys.stdout.isatty()):
        return False
    if platform.system() == "Windows":
        # Active ENABLE_VIRTUAL_TERMINAL_PROCESSING (hack connu, Windows 10+).
        os.system("")
    return True


_COLOR = _supports_color()


class Colors:
    GREEN = "\033[92m" if _COLOR else ""
    YELLOW = "\033[93m" if _COLOR else ""
    RED = "\033[91m" if _COLOR else ""
    CYAN = "\033[96m" if _COLOR else ""
    BOLD = "\033[1m" if _COLOR else ""
    RESET = "\033[0m" if _COLOR else ""


def ok(msg):
    print(f"  {Colors.GREEN}✓{Colors.RESET} {msg}")


def warn(msg):
    print(f"  {Colors.YELLOW}⚠{Colors.RESET} {msg}")


def err(msg):
    print(f"  {Colors.RED}✗{Colors.RESET} {msg}", file=sys.stderr)


def info(msg):
    print(f"  {Colors.CYAN}→{Colors.RESET} {msg}")


def title(msg):
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'=' * 60}")
    print(f"  {msg}")
    print(f"{'=' * 60}{Colors.RESET}\n")


def banner():
    print(f"{Colors.BOLD}{Colors.CYAN}")
    print("  ╔══════════════════════════════════════════════════════╗")
    print("  ║     OPTIMISEUR qBITTORRENT — Configuration auto      ║")
    print("  ║     Applique les meilleurs paramètres en 1 clic      ║")
    print("  ╚══════════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}")


def _cut(value, width):
    value = str(value)
    return value if len(value) <= width else value[: width - 1] + "…"


def show_summary(changes, port, dry_run=False):
    """Affiche le résumé des modifications et les prochaines étapes."""
    title("RÉSUMÉ DES MODIFICATIONS" + (" (simulation)" if dry_run else ""))

    print(f"  {Colors.BOLD}{'Paramètre':<40} {'Avant':<18} {'Après':<18}{Colors.RESET}")
    print(f"  {'─' * 78}")

    for _section, key, old, new in changes:
        name = _cut(key.split("\\")[-1] if "ancienne clé" not in key else key, 40)
        old_cell = f"{_cut(old, 18):<18}"
        new_cell = f"{_cut(new, 18):<18}"  # padding AVANT la couleur
        if str(old) != str(new):
            new_cell = f"{Colors.GREEN}{new_cell}{Colors.RESET}"
        print(f"  {name:<40} {old_cell} {new_cell}")

    if dry_run:
        return

    print()
    title("CE QU'IL TE RESTE À FAIRE")

    print(f"""
  1. {Colors.BOLD}Lance qBittorrent{Colors.RESET}
     Les paramètres sont déjà appliqués.

  2. {Colors.BOLD}Vérifie ton port ({port}){Colors.RESET}
     En bas de la fenêtre qBittorrent, regarde l'icône réseau.
     {Colors.GREEN}Vert{Colors.RESET} = connectable.
     {Colors.YELLOW}Jaune/Rouge{Colors.RESET} = port fermé → attends 1-2 min (UPnP)
     ou ouvre le port {port} (TCP + UDP) manuellement dans ton routeur.

  3. {Colors.BOLD}Câble Ethernet{Colors.RESET}
     Si tu es en WiFi, passe en câble. C'est le gain le plus facile.
""")
