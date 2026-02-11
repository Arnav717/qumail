import sys
import os
import shlex
from termcolors import Bcolors
import utils
import user_email


username = None
serverHost = None

BANNER = f"""{Bcolors.BOLDPURPLE}
╔══════════════════════════════════════════════════════════╗
║                                                          ║
║      ██████╗ ██╗   ██╗███╗   ███╗ █████╗ ██╗██╗         ║
║     ██╔═══██╗██║   ██║████╗ ████║██╔══██╗██║██║         ║
║     ██║   ██║██║   ██║██╔████╔██║███████║██║██║         ║
║     ██║▄▄ ██║██║   ██║██║╚██╔╝██║██╔══██║██║██║         ║
║     ╚██████╔╝╚██████╔╝██║ ╚═╝ ██║██║  ██║██║███████╗   ║
║      ╚══▀▀═╝  ╚═════╝ ╚═╝     ╚═╝╚═╝  ╚═╝╚═╝╚══════╝   ║
║                                                          ║
║          Quantum-Secure Email Client for Linux           ║
║           CRYSTALS-Kyber + AES-256 Encryption            ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝{Bcolors.ENDC}
"""


def get_prompt():
    """Build a context-aware prompt string."""
    parts = []
    if serverHost:
        parts.append(f"{Bcolors.OKGREEN}{serverHost}{Bcolors.ENDC}")
    if username:
        counts = user_email.get_email_counts(username)
        parts.append(f"{Bcolors.OKCYAN}{username}{Bcolors.ENDC}")
        parts.append(f"📥{counts['inbox']} 📤{counts['sent']}")

    if parts:
        context = " | ".join(parts)
        return f"[{context}] {Bcolors.BOLDPURPLE}❯{Bcolors.ENDC} "
    else:
        return f"{Bcolors.BOLDPURPLE}❯{Bcolors.ENDC} "


def main():
    print(BANNER)
    print(f"  Type {Bcolors.BOLD}help{Bcolors.ENDC} to see available commands.\n")

    # Initialize the local SQLite database
    user_email.init_db()

    while True:
        try:
            uinp = input(get_prompt()).strip()
            if not uinp:
                continue
            handle_command(uinp)
        except KeyboardInterrupt:
            print("\n" + Bcolors.WARNING + "Use 'exit' to quit" + Bcolors.ENDC)
        except EOFError:
            print("\nBye!")
            sys.exit(0)


def handle_command(uinp):
    global username, serverHost

    # Parse command and arguments
    parts = uinp.split(None, 1)
    cmd = parts[0].lower()
    args = parts[1] if len(parts) > 1 else ""

    if cmd == "help":
        utils.help()

    elif cmd == "connect":
        if args:
            serverHost = args
        else:
            serverHost = input("Server address (e.g. localhost:8000): ")
        print(Bcolors.OKGREEN + f"Connected to {serverHost}" + Bcolors.ENDC)

    elif cmd == "create-account":
        utils.create_account(serverHost)

    elif cmd == "login":
        if args:
            login_username = args
        else:
            login_username = input("Username: ")
        if utils.handle_login(login_username):
            username = login_username
            counts = user_email.get_email_counts(username)
            print(Bcolors.OKGREEN + f"Logged in as {username}" + Bcolors.ENDC)
            print(f"  📥 Inbox: {counts['inbox']}  📤 Sent: {counts['sent']}")
        else:
            print(Bcolors.ERROR + "Account not found on this device. Use 'create-account' first." + Bcolors.ENDC)

    elif cmd == "logout":
        if username:
            print(f"Logged out from {username}")
            username = None
        else:
            print(Bcolors.WARNING + "Not logged in" + Bcolors.ENDC)

    elif cmd == "whoami":
        if username:
            user_data = utils.get_user_info(username)
            if user_data:
                print(f"\n  {Bcolors.BOLD}Name:{Bcolors.ENDC}     {user_data.get('Name', 'N/A')}")
                print(f"  {Bcolors.BOLD}Username:{Bcolors.ENDC} {user_data.get('UserName', 'N/A')}")
                pk = user_data.get("Kyber Public Key", "")
                if pk:
                    print(f"  {Bcolors.BOLD}PubKey:{Bcolors.ENDC}   {pk[:32]}...{pk[-16:]}")
                print()
        else:
            print(Bcolors.WARNING + "Not logged in" + Bcolors.ENDC)

    elif cmd == "compose":
        user_email.create_and_send_email(username, serverHost)

    elif cmd == "sync":
        user_email.sync_emails(username, serverHost)

    elif cmd == "inbox":
        count = 10
        if args:
            try:
                count = int(args)
            except ValueError:
                pass
        user_email.show_emails(username, folder="inbox", count=count)

    elif cmd == "sent":
        count = 10
        if args:
            try:
                count = int(args)
            except ValueError:
                pass
        user_email.show_emails(username, folder="sent", count=count)

    elif cmd == "read":
        # Parse: read [number] [--sent]
        folder = "inbox"
        email_num = None
        if args:
            tokens = args.split()
            for t in tokens:
                if t in ("--sent", "-s"):
                    folder = "sent"
                else:
                    try:
                        email_num = int(t)
                    except ValueError:
                        pass
        user_email.read_email(username, email_id=email_num, folder=folder)

    elif cmd == "search":
        if not args:
            args = input(Bcolors.OKCYAN + "Search query: " + Bcolors.ENDC)
        user_email.search_emails(username, args)

    elif cmd == "clear-inbox":
        user_email.clear_inbox(username, serverHost)

    elif cmd == "clear-sent":
        user_email.clear_sent(username)

    elif cmd == "status":
        print(f"\n  {Bcolors.BOLD}Server:{Bcolors.ENDC}   {serverHost or 'Not connected'}")
        print(f"  {Bcolors.BOLD}User:{Bcolors.ENDC}     {username or 'Not logged in'}")
        if username:
            counts = user_email.get_email_counts(username)
            print(f"  {Bcolors.BOLD}Inbox:{Bcolors.ENDC}    {counts['inbox']} emails")
            print(f"  {Bcolors.BOLD}Sent:{Bcolors.ENDC}     {counts['sent']} emails")
        print()

    elif cmd == "kyber-info":
        utils.show_kyber_info()

    elif cmd == "exit" or cmd == "quit":
        print("Bye! 🔒")
        sys.exit(0)

    else:
        print(Bcolors.ERROR + f"Unknown command: {cmd}" + Bcolors.ENDC)
        print(f"Type {Bcolors.BOLD}help{Bcolors.ENDC} for available commands")


if __name__ == "__main__":
    main()
