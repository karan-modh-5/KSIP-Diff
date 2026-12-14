import socket
import signal
import sys
import argparse
import ipaddress
import os
from termcolor import colored
import difflib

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
            # added_result.append(colored(char[2], 'green', attrs=['bold']))  # Added character in green
            added_result.append(f"\033[1;32m{char[2]}\033[0m\033[1m")
        elif char.startswith("-"):
            removed_result.append(f"\033[1;31m{char[2]}\033[0m\033[1m")
            # removed_result.append(colored(char[2], 'red', attrs=['bold']))  # Removed character in red
    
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
    print("\nStopping script...")
    sys.exit(0)

def receiver_mode():
    SENDER_IP = input("Sender IP Address: ") 
    SENDER_PORT = input("Source SIP Port(default = 5060): ") or "5060"
    SENDER_PORT = int(SENDER_PORT)
    interfaces = get_ip_addresses()
    interface, RECEIVER_IP = choose_interface(interfaces)
    print(f"You have chosen Interface: {interface}, IP Address: {RECEIVER_IP}")
    RECEIVER_PORT = input("Destination SIP Port(default = 5060): ") or "5060" 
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
            
            if SENDER_IP != addr[0]:
                print(f"Source IP is modified. Received packet from IP Address {addr[0]} instead of {SENDER_IP}")
            
            if SENDER_PORT != addr[1]:
                print(f"Source PORT is modified. Received packet from port {addr[1]} instead of {SENDER_PORT}")
                print("")
            
            if data.decode() == INVITE_PACKET:
                print("No modification detected.")
            else:
                print("Modified packet detected:")
                # print(INVITE_PACKET)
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

def sender_mode(ip, port):
    print(f"Sender mode: Sending SIP packet to {ip}:{port}...")

    interfaces = get_ip_addresses()
    interface, SENDER_IP = choose_interface(interfaces)
    print(f"You have chosen Interface: {interface}, IP Address: {SENDER_IP}")
    SENDER_PORT = input("Source SIP Port(default = 5060): ") or "5060"
    SENDER_PORT = int(SENDER_PORT)
    RECEIVER_IP = input("Receiver IP Address: ") 
    RECEIVER_PORT = input("Destination SIP Port(default = 5060): ") or "5060" 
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

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SIP Packet Sender/Receiver")
    parser.add_argument("-S", "--sender", help="Run in sender mode", action="store_true")
    parser.add_argument("-R", "--receiver", help="Run in receiver mode", action="store_true")
    parser.add_argument("-ip", help="Receiver IP address (for sender mode)")
    parser.add_argument("-p", "--port", type=int, default=5060, help="Port number")
    
    args = parser.parse_args()
    
    if args.sender and args.ip:
        sender_mode(args.ip, args.port)
    elif args.receiver:
        receiver_mode()
    else:
        print("Please specify either sender (-S) with an IP or receiver (-R) mode.")
