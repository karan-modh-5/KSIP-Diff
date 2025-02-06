import socket
import signal
import sys
import argparse
import ipaddress
import os
import difflib
import os
import re
import time

version = "1.0.7" # Version of the script

# Variables for storing input parameters
SENDER_IP = ""
SENDER_PORT = ""
RECEIVER_IP = ""
RECEIVER_PORT = ""
loading_time = 0.01 # Time delay for the loading effect

# Function to check if input is valid port
def is_valid_port(input_str):
    input_numeric = re.match(r"^\d{2,}$", input_str) is not None
    try:
        if 1024 < int(input_str) < 65535:
            return True
        else:
            return False
    except:
        return False

# Function to validate if the input is a valid IP address
def is_valid_ip(ip):
    ip_pattern = re.compile(r"^(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
                            r"(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
                            r"(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
                            r"(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$") # Regular expression for IPv4
    return bool(ip_pattern.match(ip))  # Return True if valid, False otherwise    

# Function to validate subnet mask input
def is_valid_subnet_mask(subnet_mask):
    try:
        subnet = ipaddress.IPv4Network(f"0.0.0.0/{subnet_mask}", strict=False)  # Parse subnet mask
        return not subnet.with_prefixlen.endswith('/0')  # Ensure the subnet is valid
    except ValueError:
        return False

parser = argparse.ArgumentParser(description="SIP Packet Sender/Receiver")
parser.add_argument("-S", "--sender", help="Run in sender mode", action="store_true")
parser.add_argument("-R", "--receiver", help="Run in receiver mode", action="store_true")
parser.add_argument("-si", help="Sender IP address (for sender mode)")
parser.add_argument("-sp", type=str, default="5060", help="Sender Port number")
parser.add_argument("-ri", help="Receiver IP address (for sender mode)")
parser.add_argument("-rp", type=str, default="5060", help="Receiver Port number")
parser.add_argument("-v", action="store_true", help="Print version info")

args = parser.parse_args()

if args.si:
    if is_valid_ip(args.si):
        SENDER_IP = args.si

if args.ri:
    if is_valid_ip(args.ri):
        RECEIVER_IP = args.ri

if args.sp:
    if is_valid_port(args.sp):
        SENDER_PORT = int(args.sp)

if args.rp:
    if is_valid_port(args.rp):
        RECEIVER_PORT = int(args.rp)

def detect_cmd():
    if os.name == "nt" and "WT_SESSION" not in os.environ:
        print("Warning: You are running this script in Command Prompt. Colors may not display correctly.")
        print("Consider using Windows Terminal or PowerShell for better output.")
        return True
    else:
        return False

is_cmd = detect_cmd()

# Function to display a progress bar
def progress_bar(progress, total):
    percent = 100 * (progress / float(total))
    terminal_width, _ = shutil.get_terminal_size()
    if terminal_width > 80:
        terminal_width = 80

    bar_width = int((terminal_width - 10) * (percent / 100))
    bar = '>' * bar_width + ' ' * (terminal_width - 10 - bar_width)

    print(f"\r[{bar}] {percent:.2f}%", end="\r")

# ASCII logo used in the script
logo = [
"                                                                                                  ",
"                                                                                                  ",
" █████   ████  █████████  █████ ███████████             ██████████   █████ ███████████ ███████████",
"░░███   ███░  ███░░░░░███░░███ ░░███░░░░░███           ░░███░░░░███ ░░███ ░░███░░░░░░█░░███░░░░░░█",
" ░███  ███   ░███    ░░░  ░███  ░███    ░███            ░███   ░░███ ░███  ░███   █ ░  ░███   █ ░ ",
" ░███████    ░░█████████  ░███  ░██████████  ██████████ ░███    ░███ ░███  ░███████    ░███████   ",
" ░███░░███    ░░░░░░░░███ ░███  ░███░░░░░░  ░░░░░░░░░░  ░███    ░███ ░███  ░███░░░█    ░███░░░█   ",
" ░███ ░░███   ███    ░███ ░███  ░███                    ░███    ███  ░███  ░███  ░     ░███  ░    ",
" █████ ░░████░░█████████  █████ █████                   ██████████   █████ █████       █████      ",
"░░░░░   ░░░░  ░░░░░░░░░  ░░░░░ ░░░░░                   ░░░░░░░░░░   ░░░░░ ░░░░░       ░░░░░       ",
"                                                                                                  ",
"                                                                                                  ",
"==================================================================================================",
]

color_logo = [
    "                                                                                                  ",
    "                                                                                                  ",
    " \033[1;32;6m█████   ████  █████████  █████ ███████████             \033[1;31m██████████   █████ ███████████ ███████████\033[0m",
    "\033[1;32;6m░░███   ███░  ███░░░░░███░░███ ░░███░░░░░███           \033[1;31m░░███░░░░███ ░░███ ░░███░░░░░░█░░███░░░░░░█\033[0m",
    "\033[1;32;6m ░███  ███   ░███    ░░░  ░███  ░███    ░███            \033[1;31m░███   ░░███ ░███  ░███   █ ░  ░███   █ ░ \033[0m",
    "\033[1;32;6m ░███████    ░░█████████  ░███  ░██████████  \033[0m\033[1;6m██████████ \033[1;31;6m░███    ░███ ░███  ░███████    ░███████   \033[0m",
    "\033[1;32;6m ░███░░███    ░░░░░░░░███ ░███  ░███░░░░░░  \033[0m\033[1;6m░░░░░░░░░░  \033[1;31;6m░███    ░███ ░███  ░███░░░█    ░███░░░█   \033[0m",
    "\033[1;32;6m ░███ ░░███   ███    ░███ ░███  ░███                    \033[1;31m░███    ███  ░███  ░███  ░     ░███  ░    \033[0m",
    "\033[1;32;6m █████ ░░████░░█████████  █████ █████                   \033[1;31m██████████   █████ █████       █████      \033[0m",
    "\033[1;32;6m░░░░░   ░░░░  ░░░░░░░░░  ░░░░░ ░░░░░                   \033[1;31m░░░░░░░░░░   ░░░░░ ░░░░░       ░░░░░       \033[0m",
    "                                                                                                  ",
    "                                                                                                  ",
    "==================================================================================================",
    ]

# Function to display the loading logo
def slow_print_logo(logo, delay):
    for line in logo:
        print(line)
        time.sleep(delay)  # Add delay between each line

def logo_loading():
    if is_cmd == True:
        slow_print_logo(logo, delay=loading_time+0.01)  # Adjust delay for slower/faster printing
    else:
        slow_print_logo(color_logo, delay=loading_time+0.01)  # Adjust delay for slower/faster printing

# Function to clear the terminal screen
def clear():
    os.system('cls' if os.name == 'nt' else 'clear')  # Clear screen for Windows ('cls') or Unix/Linux ('clear')

# Main function for running the loading effect
def loading():
    #clear()  # Clear the terminal screen
    logo_loading()  # Show the ASCII logo with a loading effect

def get_ip_addresses():
    interfaces = {}
    result = os.popen('ipconfig').read()

    current_interface = None
    for line in result.split('\n'):
        if "adapter" in line:
            current_interface = line.split("adapter")[1].strip(" :\r")
        elif "IPv4 Address" in line:
            if current_interface:
                ip = line.split(":")[1].strip()
                interfaces[current_interface] = ip

    return interfaces

def display_interfaces(interfaces):
    for index, (interface, ip) in enumerate(interfaces.items(), start=1):
        print(f"{index}. Interface: {interface}, IP Address: {ip}")

def choose_interface(interfaces):
    while True:
        display_interfaces(interfaces)
        try:
            choice = int(input("Choose network interface by entering the corresponding number: "))
            if 1 <= choice <= len(interfaces):
                chosen_interface = list(interfaces.items())[choice - 1]
                return chosen_interface
            else:
                print("Invalid number. Please enter a number corresponding to the listed interfaces.")
        except ValueError:
            print("Invalid input. Please enter a number.")

def highlight_differences(original, modified):
    diff = difflib.ndiff(original, modified)
    added_result = []
    removed_result = []

    for char in diff:
        if char.startswith(" "):
            added_result.append(char[2])  # Unchanged character
            removed_result.append(char[2])
        elif char.startswith("+"):
            added_result.append(f"\033[1;32m{char[2]}\033[0m\033[1m")
        elif char.startswith("-"):
            removed_result.append(f"\033[1;31m{char[2]}\033[0m\033[1m")

    return "".join(removed_result), "".join(added_result)

def build_invite_packet(SENDER_IP,SENDER_PORT,RECEIVER_IP,RECEIVER_PORT):

    INVITE_PACKET_SDP = (
        f"v=0\r\n"
        f"o=- 283339917 283339917 IN IP4 {SENDER_IP}\r\n"
        f"s=Asterisk\r\n"
        f"c=IN IP4 {SENDER_IP}\r\n"
        f"t=0 0\r\n"
        f"m=audio 18152 RTP/AVP 0 8 18 101\r\n"
        f"a=rtpmap:0 PCMU/8000\r\n"
        f"a=rtpmap:8 PCMA/8000\r\n"
        f"a=rtpmap:18 G729/8000\r\n"
        f"a=fmtp:18 annexb=no\r\n"
        f"a=rtpmap:101 telephone-event/8000\r\n"
        f"a=fmtp:101 0-15\r\n"
        f"a=ptime:20\r\n"
        f"a=sendrecv\r\n"
        f"a=ssrc:1961300798 cname:2f555be9-5d56-40f8-bc80-7277005a5698\r\n"
        f"a=ssrc:1961300798 msid:trunk_1_2162-audio audio\r\n"
        f"a=rtcp:18153 IN IP4 {SENDER_IP}\r\n"
        f"a=record-time:1738325341\r\n"
        f"a=record:on\r\n"
        f"a=msid:trunk_1_2162-audio audio\r\n"
        f"a=mid:0\r\n"
        )

    BODY_LENGTH = (len(INVITE_PACKET_SDP))

    INVITE_PACKET_HEADERS = (
        f"INVITE sip:201@{RECEIVER_IP} SIP/2.0\r\n"
        f"Via: SIP/2.0/UDP {SENDER_IP}:{SENDER_PORT};rport;branch=z9hG4bKPj34c99472-79e7-44e2-8242-c22e24788d7c\r\n"
        f"From: \"111\" <sip:111@{SENDER_IP}>;tag=bc20a55f-98b5-49ba-80f5-7ec78b60b394\r\n"
        f"To: <sip:201@{RECEIVER_IP}>\r\nContact: \"111\" <sip:111@{SENDER_IP}:{SENDER_PORT}>\r\n"
        f"Call-ID: 3b9ac263-2e7b-4a9f-95e7-9a818fbeee9a\r\nCSeq: 16022 INVITE\r\n"
        f"Allow: OPTIONS, REGISTER, SUBSCRIBE, NOTIFY, PUBLISH, INVITE, ACK, BYE, CANCEL, UPDATE, PRACK, REFER, MESSAGE\r\n"
        f"Supported: 100rel, timer, replaces, norefersub, whiteboard, x-gs-state\r\nSession-Expires: 1800\r\n"
        f"Min-SE: 90\r\n"
        f"X-GS-Trunk: yes\r\n"
        f"Remote-Party-ID: \"111\" <sip:111@{SENDER_IP}>;party=calling;privacy=off;screen=no\r\n"
        f"Max-Forwards: 70\r\n"
        f"User-Agent: Grandstream UCM6300AV1.1A 1.0.25.10\r\n"
        f"Content-Type: application/sdp\r\n"
        f"Content-Length: {BODY_LENGTH}\r\n"
        f"\r\n"
        )
    return INVITE_PACKET_HEADERS + INVITE_PACKET_SDP

def signal_handler(sig, frame):
    sys.exit(0)

def receiver_mode(SENDER_IP,SENDER_PORT,RECEIVER_IP,RECEIVER_PORT):
    if SENDER_IP == "":
        while True:
            SENDER_IP = input("Enter the Sender IP address > ")
            if is_valid_ip(SENDER_IP):
                if is_valid_subnet_mask(SENDER_IP):
                    print("Entered value is Subnet Mask not IP Addresss")
                    continue
                else:
                    break
            else:
                print("Invalid IP address. Please enter a valid IPv4 address.")
    if SENDER_PORT == "":
        while True:
            SENDER_PORT = input("Source SIP Port(default = 5060): ") or "5060"
            if is_valid_port(SENDER_PORT):
                SENDER_PORT = int(SENDER_PORT)
                break
    SENDER_PORT = int(SENDER_PORT)
    interfaces = get_ip_addresses()
    interface, RECEIVER_IP = choose_interface(interfaces)
    print(f"You have chosen Interface: {interface}, IP Address: {RECEIVER_IP}")
    if RECEIVER_PORT == "":
        while True:
            RECEIVER_PORT = input("Destination SIP Port(default = 5060): ") or "5060"
            if is_valid_port(RECEIVER_PORT):
                RECEIVER_PORT = int(RECEIVER_PORT)
                break

    RECEIVER_PORT = int(RECEIVER_PORT)

    INVITE_PACKET = build_invite_packet(SENDER_IP,SENDER_PORT,RECEIVER_IP,RECEIVER_PORT)

    print(f"Receiver mode: Listening for SIP packets on UDP port {RECEIVER_PORT}...")
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("", RECEIVER_PORT))
    sock.settimeout(1.0)  # Set timeout to allow periodic checks for Ctrl+C
    
    signal.signal(signal.SIGINT, signal_handler)
    
    while True:
        try:
            data, addr = sock.recvfrom(65535)
            print("\n--- New SIP Packet Captured ---")

            print(f"Source IP: {addr[0]} Source Port: {addr[1]} -> Destination Port: {RECEIVER_PORT}")

            if is_cmd == True:
                if SENDER_IP != addr[0]:
                    print(f"Source IP is modified. Received packet from IP Address {addr[0]} instead of {SENDER_IP}")
                if SENDER_PORT != addr[1]:
                    print(f"Source PORT is modified. Received packet from port {addr[1]} instead of {SENDER_PORT}")
                    print("")
                if data.decode() == INVITE_PACKET:
                    print("----- No modification detected -----")
                else:
                    print("----- SIP Packet Tampering Detected -----")
                    print("")
                    INVITE_PACKET_LINES = INVITE_PACKET.split("\r\n")
                    received_lines = data.decode(errors='ignore').split("\r\n")
                    j =  1
                    for i in range(min(len(INVITE_PACKET_LINES), len(received_lines))):
                        if INVITE_PACKET_LINES[i] != received_lines[i]:
                            print(f"Packet Modified [{j}]")
                            print(f"Standard:{INVITE_PACKET_LINES[i]}")
                            print(f"Received:{received_lines[i]}")
                            print("")
                            j += 1
            else:
                if SENDER_IP != addr[0]:
                    print(f"\033[1mSource IP is modified. Received packet from IP Address \033[1;31m{addr[0]}\033[0m\033[1m instead of \033[1;32m{SENDER_IP}\033[0m")
                if SENDER_PORT != addr[1]:
                    print(f"\033[1mSource PORT is modified. Received packet from port \033[1;31m{addr[1]}\033[0m\033[1m instead of \033[1;32m{SENDER_PORT}\033[0m")
                    print("")
                if data.decode() == INVITE_PACKET:
                    print("\033[1;32m----- No modification detected -----\033[0m")
                else:
                    print("\033[1;31m----- SIP Packet Tampering Detected -----\033[0m")
                    print("")
                    INVITE_PACKET_LINES = INVITE_PACKET.split("\r\n")
                    received_lines = data.decode(errors='ignore').split("\r\n")

                    for i in range(max(len(INVITE_PACKET_LINES), len(received_lines))):
                        std_line = INVITE_PACKET_LINES[i] if i < len(INVITE_PACKET_LINES) else ""
                        recv_line = received_lines[i] if i < len(received_lines) else ""
                        
                        if std_line == recv_line:
                            print(f"\033[1;37mOrignal:\033[0m  {recv_line}")
                        else:
                            removed_highlight, added_highlight = highlight_differences(std_line, recv_line)
                            # print(colored(std_line, 'white'))  # Print original line in white
                            print(f"\033[1;31mModified:\033[0m\033[1m {removed_highlight}")  # Print removed characters in red
                            print(f"\033[1;32mOrignal:\033[0m\033[1m  {added_highlight}")  # Print added characters in green

        except socket.timeout:
            continue
        except KeyboardInterrupt:
            signal_handler(None, None)

def sender_mode(SENDER_IP,SENDER_PORT,RECEIVER_IP,RECEIVER_PORT):
    print(f"Sender mode: Sending SIP packet to {SENDER_IP}:{SENDER_PORT}...")

    interfaces = get_ip_addresses()
    interface, SENDER_IP = choose_interface(interfaces)
    print(f"You have chosen Interface: {interface}, IP Address: {SENDER_IP}")

    if SENDER_PORT == "":
        while True:
            SENDER_PORT = input("Source SIP Port(default = 5060): ") or "5060"
            if is_valid_port(SENDER_PORT):
                SENDER_PORT = int(SENDER_PORT)
                break
    SENDER_PORT = int(SENDER_PORT)
    if RECEIVER_IP == "":
        while True:
            RECEIVER_IP = input("Enter the Receiver IP address > ")
            if is_valid_ip(RECEIVER_IP):
                if is_valid_subnet_mask(RECEIVER_IP):
                    print("Entered value is Subnet Mask not IP Addresss")
                    continue
                else:
                    break
            else:
                print("Invalid IP address. Please enter a valid IPv4 address.")
    if RECEIVER_PORT == "":
        while True:
            RECEIVER_PORT = input("Destination SIP Port(default = 5060): ") or "5060"
            if is_valid_port(RECEIVER_PORT):
                RECEIVER_PORT = int(RECEIVER_PORT)
                break

    RECEIVER_PORT = int(RECEIVER_PORT)

    INVITE_PACKET = build_invite_packet(SENDER_IP,SENDER_PORT,RECEIVER_IP,RECEIVER_PORT)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as invite_socket:
            invite_socket.bind(("0.0.0.0", SENDER_PORT))  # Bind to all interfaces
            invite_socket.sendto(INVITE_PACKET.encode(), (RECEIVER_IP, RECEIVER_PORT))  # Send to receiver
        print("Packet sent successfully.")
    except Exception as e:
        print(f"Error sending packet: {e}")
    finally:
        sock.close()

def main():
    loading()
    total_steps = 100
    print()

    if args.sender:
        sender_mode(SENDER_IP,SENDER_PORT,RECEIVER_IP,RECEIVER_PORT)
    elif args.receiver:
        receiver_mode(SENDER_IP,SENDER_PORT,RECEIVER_IP,RECEIVER_PORT)
    else:
        print("Please specify either sender (-S) with an IP or receiver (-R) mode.")

try:
    if __name__ == "__main__":
        main()
except:
   print("\nkgzcaps Stop Running.")

finally:
    print("\n[ksipdiff_v{}]:".format(version))
