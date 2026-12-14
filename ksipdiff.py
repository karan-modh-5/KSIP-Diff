import socket
import signal
import sys
import argparse

def signal_handler(sig, frame):
    print("\nStopping script...")
    sys.exit(0)

def receiver_mode(port, standard_packet):
    print(f"Receiver mode: Listening for SIP packets on UDP port {port}...")
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("", port))
    sock.settimeout(1.0)  # Set timeout to allow periodic checks for Ctrl+C
    
    signal.signal(signal.SIGINT, signal_handler)
    
    while True:
        try:
            data, addr = sock.recvfrom(65535)
            print("\n--- New SIP Packet Captured ---")
            print(f"Source IP: {addr[0]} -> Destination Port: {port}")
            
            if data == standard_packet:
                print("No modification detected.")
            else:
                print("Modified packet detected:")
                standard_lines = standard_packet.decode(errors='ignore').split("\r\n")
                received_lines = data.decode(errors='ignore').split("\r\n")
                
                for i in range(min(len(standard_lines), len(received_lines))):
                    if standard_lines[i] != received_lines[i]:
                        print(f"Modified: {standard_lines[i]} --> {received_lines[i]}")
        except socket.timeout:
            continue
        except KeyboardInterrupt:
            signal_handler(None, None)

def sender_mode(ip, port, standard_packet):
    print(f"Sender mode: Sending SIP packet to {ip}:{port}...")
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    try:
        sock.sendto(standard_packet, (ip, port))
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
    
    # Load the standard SIP INVITE packet
    file_path = "K:/Users/Karan/Downloads/Invite.bin"
    with open(file_path, "rb") as f:
        standard_packet = f.read()
    
    args = parser.parse_args()
    
    if args.sender and args.ip:
        sender_mode(args.ip, args.port, standard_packet)
    elif args.receiver:
        receiver_mode(args.port, standard_packet)
    else:
        print("Please specify either sender (-S) with an IP or receiver (-R) mode.")
