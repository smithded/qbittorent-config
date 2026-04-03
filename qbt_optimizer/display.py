"""Affichage terminal — couleurs, messages formatés, résumé final."""

import os
import platform


def _supports_color():
    """Détecte si le terminal supporte les codes ANSI."""
    if os.environ.get("NO_COLOR"):
        return False
    if platform.system() == "Windows":
        # Windows 10+ supporte ANSI si ENABLE_VIRTUAL_TERMINAL_PROCESSING
        # est actif. On tente de l'activer via os.system("") (hack connu).
        os.system("")
        return True
    return hasattr(os.sys.stdout, "isatty") and os.sys.stdout.isatty()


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
    print(f"  {Colors.RED}✗{Colors.RESET} {msg}")


def info(msg):
    print(f"  {Colors.CYAN}→{Colors.RESET} {msg}")


def title(msg):
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}{Colors.RESET}\n")


def banner():
    print(f"{Colors.BOLD}{Colors.CYAN}")
    print("  ╔══════════════════════════════════════════════════════╗")
    print("  ║     OPTIMISEUR qBITTORRENT — Configuration auto     ║")
    print("  ║     Applique les meilleurs paramètres en 1 clic      ║")
    print("  ╚══════════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}")


def show_summary(changes, port):
    """Affiche le résumé des modifications et les prochaines étapes."""
    title("RÉSUMÉ DES MODIFICATIONS")

    print(f"  {Colors.BOLD}{'Paramètre':<35} {'Avant':<20} {'Après':<20}{Colors.RESET}")
    print(f"  {'─'*75}")

    for group, key, old, new in changes:
        if str(old) != str(new):
            new_display = f"{Colors.GREEN}{new}{Colors.RESET}"
        else:
            new_display = new
        print(f"  {key:<35} {str(old):<20} {new_display:<20}")

    print()
    title("CE QU'IL TE RESTE À FAIRE")

    print(f"""
  1. {Colors.BOLD}Lance qBittorrent{Colors.RESET}
     Les paramètres sont déjà appliqués.

  2. {Colors.BOLD}Vérifie ton port ({port}){Colors.RESET}
     En bas de la fenêtre qBittorrent, regarde l'icône réseau.
     {Colors.GREEN}Vert{Colors.RESET} = connectable.
     {Colors.YELLOW}Jaune/Rouge{Colors.RESET} = port fermé → attends 1-2 min (UPnP)
     ou ouvre le port {port} manuellement dans ton routeur.

  3. {Colors.BOLD}Câble Ethernet{Colors.RESET}
     Si tu es en WiFi, passe en câble. C'est le gain le plus facile.
""")
