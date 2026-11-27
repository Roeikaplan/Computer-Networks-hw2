import argparse
import socket
import struct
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
        # Get input from user
        data = input("Enter two unsigned integers separated by a space: ")
        try:
            a, b = map(int, data.split())
        except ValueError:
            print("Invalid input")
            continue
        if a < 0 or b < 0:
            print("Invalid input")
            continue
        local_result = a * b
        
        # Send data to remote
        data = struct.pack("!II", a, b)
        s.send(error_checker.encode(data))
        
        # Receive response from remote
        response_codeword = s.recv(1024)
        if not response_codeword:
            print("Disconnected from Noisy Medium")
            s.close()
            return
        
        remote_result_raw = struct.unpack("!Q", error_checker.extract_raw_data(response_codeword))[0]
        if error_checker.verify(response_codeword):
            remote_result_final = remote_result_raw
        else:
            print("Error detected in response")
            try:
                # Attempt to correct response
                decoded_response_data = error_checker.correct_and_decode(response_codeword)
                remote_result_final = struct.unpack("!Q", decoded_response_data)[0]
            except ECC_FAILURE as e:
                print(f"Error correcting response: {e.message}")
                remote_result_final = ERROR_VALUE
        print("\nResults:")
        print(f"\tLocal: {local_result}")
        print(f"\tRemote pre-correction: {remote_result_raw}")
        if remote_result_final != ERROR_VALUE:
            print(f"\tRemote post-correction: {remote_result_final}")
        else:
            print("\tRemote response could not be corrected")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Client that sends multiplication queries over a noisy medium.",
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