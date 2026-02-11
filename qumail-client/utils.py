import os
from crypto.crystal.kyber import Kyber512
import json
import base64
import user_email
import requests
from termcolors import Bcolors


def help():
    print(f"""
{Bcolors.BOLD}QuMail — Quantum-Secure Email Commands{Bcolors.ENDC}

{Bcolors.BOLDPURPLE}Connection & Auth{Bcolors.ENDC}
  connect [host]       Connect to an email server (e.g. localhost:8000)
  create-account       Create a new account with Kyber keypair
  login [username]     Login to an existing account
  logout               Logout from current account
  whoami               Show current user info & public key

{Bcolors.BOLDPURPLE}Email{Bcolors.ENDC}
  compose              Compose and send an encrypted email
  sync                 Fetch & decrypt new emails from server
  inbox [count]        List inbox emails (default: 10)
  sent [count]         List sent emails (default: 10)
  read [num]           Read inbox email by number
  read [num] --sent    Read sent email by number
  search <query>       Search emails by subject, body, or sender

{Bcolors.BOLDPURPLE}Management{Bcolors.ENDC}
  clear-inbox          Clear inbox (server + local)
  clear-sent           Clear sent folder (local only)
  status               Show connection & account status

{Bcolors.BOLDPURPLE}Info{Bcolors.ENDC}
  kyber-info           Show CRYSTALS-Kyber encryption details
  help                 Show this help message
  exit                 Exit the application
""")


def create_account(serverHost):
    if serverHost is None:
        print(Bcolors.ERROR + "You need to connect to a server first" + Bcolors.ENDC)
        return

    # Generate a CRYSTALS-Kyber key pair for encryption purposes
    print(Bcolors.OKCYAN + "Generating CRYSTALS-Kyber keypair..." + Bcolors.ENDC)
    (public_key, private_key) = Kyber512.keygen()
    print(Bcolors.OKGREEN + "✓ Kyber512 keypair generated" + Bcolors.ENDC)

    name = input("Full name: ")

    # Get a unique username from the user
    while True:
        unique_username = input("Username: ")
        if not unique_username.strip():
            print(Bcolors.ERROR + "Username cannot be empty" + Bcolors.ENDC)
            continue
        try:
            response = requests.get(
                "http://" + serverHost + "/qumail/check-uniqueness/",
                params={"username": unique_username},
            ).json()
        except requests.ConnectionError:
            print(Bcolors.ERROR + "Cannot connect to server" + Bcolors.ENDC)
            return

        if response["Status"] == "Positive":
            break
        else:
            print(Bcolors.ERROR + "Username already taken" + Bcolors.ENDC)

    # Get a password from the user
    user_password = ""
    while True:
        pswd = input("Password: ")
        cnf_pswd = input("Confirm password: ")
        if pswd == cnf_pswd:
            user_password = pswd
            break
        else:
            print(Bcolors.ERROR + "Passwords do not match" + Bcolors.ENDC)

    # Create local data directory
    parent_dir = os.path.expanduser("~")
    path = os.path.join(parent_dir, "qumail")
    os.makedirs(path, exist_ok=True)

    # Save credentials locally
    with open(os.path.join(path, f"{unique_username}.json"), "w") as f:
        user_data = {
            "Name": name,
            "UserName": unique_username,
            "Kyber Public Key": str(base64.b64encode(public_key), encoding="utf-8"),
            "Kyber Private Key": str(base64.b64encode(private_key), encoding="utf-8"),
            "Password": user_password,
        }
        json.dump(user_data, f, indent=4)

    # Initialize local email database
    user_email.init_db()

    # Register with the server
    try:
        response = requests.post(
            "http://" + serverHost + "/qumail/register-user/",
            data={
                "name": name,
                "username": unique_username,
                "public_key": str(base64.b64encode(public_key), encoding="utf-8"),
                "password": user_password,
            },
        ).json()

        if response["Status"] == "Positive":
            print(Bcolors.OKGREEN + f"\n✓ Account created successfully!" + Bcolors.ENDC)
            print(f"  Username: {unique_username}")
            print(f"  Use 'login {unique_username}' to log in\n")
        else:
            print(Bcolors.ERROR + "Server registration failed: " + response.get("Message", "Unknown error") + Bcolors.ENDC)
    except requests.ConnectionError:
        print(Bcolors.ERROR + "Cannot connect to server" + Bcolors.ENDC)


def handle_login(username):
    parent_dir = os.path.expanduser("~")
    path = os.path.join(parent_dir, "qumail")

    user_file = os.path.join(path, f"{username}.json")
    return os.path.isfile(user_file)


def get_user_info(username):
    """Read user info from local JSON file."""
    parent_dir = os.path.expanduser("~")
    path = os.path.join(parent_dir, "qumail", f"{username}.json")
    try:
        with open(path, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def show_kyber_info():
    """Display information about the CRYSTALS-Kyber encryption scheme."""
    print(f"""
{Bcolors.BOLD}🔐 CRYSTALS-Kyber Encryption{Bcolors.ENDC}

  QuMail uses {Bcolors.OKCYAN}Kyber512{Bcolors.ENDC} — a post-quantum key encapsulation mechanism (KEM)
  standardized by NIST as {Bcolors.BOLD}ML-KEM{Bcolors.ENDC} (FIPS 203).

{Bcolors.BOLD}Parameters:{Bcolors.ENDC}
  ┌──────────────────┬────────────┐
  │ Parameter        │ Value      │
  ├──────────────────┼────────────┤
  │ n (ring dim.)    │ 256        │
  │ k (module rank)  │ 2          │
  │ q (modulus)      │ 3329       │
  │ η₁              │ 3          │
  │ η₂              │ 2          │
  │ dᵤ              │ 10         │
  │ dᵥ              │ 4          │
  └──────────────────┴────────────┘

{Bcolors.BOLD}Key Sizes:{Bcolors.ENDC}
  Public Key:     800 bytes
  Private Key:    1632 bytes
  Ciphertext:     768 bytes
  Shared Secret:  32 bytes

{Bcolors.BOLD}Security:{Bcolors.ENDC}
  Level:          NIST Level 1 (≈ AES-128)
  Basis:          Module-LWE (Learning With Errors)
  Ring:           Rq = Zq[X] / (X²⁵⁶ + 1)

{Bcolors.BOLD}How QuMail uses it:{Bcolors.ENDC}
  1. {Bcolors.OKCYAN}KeyGen{Bcolors.ENDC}          Generates a Kyber keypair at account creation
  2. {Bcolors.OKCYAN}Encapsulation{Bcolors.ENDC}   Sender creates a shared secret using receiver's public key
  3. {Bcolors.OKCYAN}AES-256{Bcolors.ENDC}         Message is encrypted with the shared secret
  4. {Bcolors.OKCYAN}Decapsulation{Bcolors.ENDC}   Receiver recovers the shared secret using their private key
  5. {Bcolors.OKCYAN}Decryption{Bcolors.ENDC}      Message is decrypted with the recovered secret
""")
