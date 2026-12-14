import socket
import signal
import sys
import argparse

SENDER_IP = "192.168.43.10"
SENDER_PORT = "5060"
RECEIVER_IP = "192.168.0.237"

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

INVITE_PACKET = INVITE_PACKET_HEADERS + INVITE_PACKET_SDP
SENDER_PORT = int(SENDER_PORT)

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
            
            if data.decode() == standard_packet:
                print("No modification detected.")
            else:
                print("Modified packet detected:")
                # print(standard_packet)
                standard_lines = standard_packet.split("\r\n")
                received_lines = data.decode(errors='ignore').split("\r\n")
                
                j =  1
                for i in range(min(len(standard_lines), len(received_lines))):
                    if standard_lines[i] != received_lines[i]:
                        print(f"Packet Modified [{j}]")
                        print(f"Standard:{standard_lines[i]}")
                        print(f"Received:{received_lines[i]}")
                        print("")
                        j += 1
        except socket.timeout:
            continue
        except KeyboardInterrupt:
            signal_handler(None, None)

def sender_mode(ip, port, standard_packet):
    print(f"Sender mode: Sending SIP packet to {ip}:{port}...")
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as invite_socket:
            invite_socket.bind(("0.0.0.0", SENDER_PORT))  # Bind to all interfaces
            invite_socket.sendto(INVITE_PACKET.encode(), (RECEIVER_IP, SENDER_PORT))  # Send to receiver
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
        sender_mode(args.ip, args.port, INVITE_PACKET)
    elif args.receiver:
        receiver_mode(args.port, INVITE_PACKET)
    else:
        print("Please specify either sender (-S) with an IP or receiver (-R) mode.")
