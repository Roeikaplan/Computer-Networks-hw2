from functools import reduce
import re
import numpy as np
from numpy.polynomial.polynomial import polydiv

class ECC_FAILURE(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)

class ECC:
    def __init__(self, *args):
        pass

    def encode(self, message: bytes) -> bytes:
        pass

    def extract_raw_data(self, codeword: bytes) -> bytes:
        pass
    
    def verify(self, codeword: bytes) -> bool:
        pass
    
    def correct_and_decode(self, codeword: bytes) -> bytes:
        pass

class IDENTITY_ECC(ECC):
    def __init__(self, *args):
        super().__init__(*args)

    def encode(self, message: bytes) -> bytes:
        return message

    def extract_raw_data(self, codeword: bytes) -> bytes:
        return codeword
    
    def verify(self, codeword: bytes) -> bool:
        return True
    
    def correct_and_decode(self, codeword: bytes) -> bytes:
        return codeword

class Parity_2D_8x8(ECC):
    def __init__(self, *args):
        super().__init__(*args)
        # TODO expand if necessary

    def encode(self, message: bytes) -> bytes:
        pass # TODO implement this
    
    def extract_raw_data(self, codeword: bytes) -> bytes:
        pass # TODO implement this
    
    def verify(self, codeword: bytes) -> bool:
        pass # TODO implement this
        
    def correct_and_decode(self, codeword: bytes) -> bytes:
        pass # TODO implement this

class CRC(ECC):
    def __init__(self, *args):
        super().__init__(*args)
        # TODO expand if necessary

    def encode(self, message: bytes) -> bytes:
        pass # TODO implement this

    def extract_raw_data(self, codeword: bytes) -> bytes:
        pass # TODO implement this

    def verify(self, codeword: bytes) -> bool:
        pass # TODO implement this

    def correct_and_decode(self, codeword: bytes) -> bytes:
        pass # TODO implement this

###############################
### Do not touch below here ###
###############################

CODES: dict[str, type[ECC]] = {
    "id": IDENTITY_ECC,
    "parity2d": Parity_2D_8x8,
    "crc": CRC,
}

CODE_HELP = """Available codes:
  id         Identity (no parameters). Default if --code is omitted.
  parity2d   8x8 2D parity (no parameters)
  crc        CRC; requires a generator polynomial of degree 8, 16, ...
             with no spaces (e.g. --code crc x^8+x^2+x+1)"""