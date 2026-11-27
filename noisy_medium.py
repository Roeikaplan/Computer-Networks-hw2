import argparse
import socket
import select
import random

DEFAULT_PORT = 50151
NOISE_PROBABILITY = 0.005

def add_noise(data: bytes) -> bytes:
    """Flip each bit independently with probability 1%."""
    noisy = bytearray(data)
    for i in range(len(noisy)):
        for bit in range(8):
            if random.random() < NOISE_PROBABILITY:
                noisy[i] ^= 1 << bit
    return bytes(noisy)


def main(port: int):
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind(("0.0.0.0", port))
    print(f"Noisy Medium running on port {port}")
    print(f"Adding noise with probability {NOISE_PROBABILITY*100}%")
    server_socket.listen(2)
    clients = []
    clients_data = {}
    while True:
        recv_ready, send_ready, _ = select.select(clients + [server_socket], clients, [], 0)
        for r in recv_ready:
            if r is server_socket:
                client_socket, _ = server_socket.accept()
                print(f"New client connected: {client_socket.getpeername()}")
                if len(clients) >= 2:
                    print("Too many clients, closing connection")
                    client_socket.close()
                    continue
                elif len(clients) == 1:
                    print("Two connections established!")
                clients.append(client_socket)
                clients_data[client_socket] = b''
            else:
                data = r.recv(1024)
                if not data:
                    print(f"{r.getpeername()} disconnected")
                    clients.remove(r)
                    clients_data.pop(r)
                    r.close()
                    continue
                clients_data[r] += add_noise(data)
        
        if len(clients) == 2:
            for w in send_ready:
                other = clients[1-clients.index(w)]
                data = clients_data[other]
                if data:
                    sent_bytes = w.send(data)
                    clients_data[other] = data[sent_bytes:]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Noisy medium that relays traffic between two clients, flipping bits at random.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Port to listen on (default: {DEFAULT_PORT})",
    )
    args = parser.parse_args()
    main(args.port)
