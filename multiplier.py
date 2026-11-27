import argparse
import socket
import struct
import select
from ecc import CODES, CODE_HELP, ECC_FAILURE

DEFAULT_ADDRESS = "127.0.0.1"
DEFAULT_PORT = 50151
ERROR_VALUE = 1<<64-1

def main(address: str, port: int, code_type: str, code_params: list[str]):
    error_checker = CODES[code_type](*code_params)
    print(f"Using code: {code_type} with params: {code_params}")

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((address, port))

    print("Connected to Noisy Medium")
    while True:
        recv_ready, _, _ = select.select([s], [], [], 0.5)
        if recv_ready:
            query_data = s.recv(1024)
            if not query_data:
                print(f"Disconnected from Noisy Medium")
                s.close()
                return
        else:
            continue
        
        received_params_raw = struct.unpack("!II", error_checker.extract_raw_data(query_data))

        if error_checker.verify(query_data):
            correct_query_params = received_params_raw
        else:
            print("Error detected in query")
            try:
                # Attempt to correct query
                decoded_query_data = error_checker.correct_and_decode(query_data)
                correct_query_params = struct.unpack("!II", decoded_query_data)
            except ECC_FAILURE as e:
                print(f"Error correcting response: {e.message}")
                correct_query_params = None

        print(f"Initially received: {received_params_raw[0]} * {received_params_raw[1]} = {received_params_raw[0] * received_params_raw[1]}")
        if correct_query_params is not None:
            result = correct_query_params[0] * correct_query_params[1]
            print(f"Corrected: {correct_query_params[0]} * {correct_query_params[1]} = {result}")
        else:
            result = ERROR_VALUE
            print("Could not correct query, sending error value")

        print(f"Sending value: {result}")
        s.send(error_checker.encode(struct.pack("!Q", result)))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Multiplier that answers queries over a noisy medium.",
        epilog=CODE_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--address",
        type=str,
        default=DEFAULT_ADDRESS,
        help=f"Optional. Address to connect to (default: {DEFAULT_ADDRESS})",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Optional. Port to connect to (default: {DEFAULT_PORT})",
    )
    parser.add_argument(
        "--code",
        nargs="+",
        default=["id"],
        metavar=("CODE", "PARAM"),
        help="Optional. Error Detection / Correction code, followed by any "
             "parameters that code requires (default: id)",
    )
    args = parser.parse_args()
    code_type, *code_params = args.code
    if code_type not in CODES:
        parser.error(f"Unknown code {code_type!r}. Choose from: {', '.join(CODES)}")
    if code_type == "crc" and not code_params:
        parser.error("crc requires a generator polynomial (e.g. --code crc x^8+x^2+x+1)")
    main(args.address, args.port, code_type, code_params)