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
    """
    2D parity code on 8x8 bits, without the corner bit.

    The 8 data bytes are arranged as a grid: byte i is row i, and bit j
    (counting from the left) is column j. Two bytes are added after the data:
      R - one parity bit for each row
      C - one parity bit for each column (this is just the XOR of all data bytes)
    So 8 bytes of data become 10 bytes. Longer messages (16, 24, ... bytes)
    are split into 8-byte blocks and each block is encoded separately.
    """
    DATA_LEN = 8
    BLOCK_LEN = DATA_LEN + 2

    def __init__(self, *args):
        super().__init__(*args)

    @staticmethod
    def _row_parity(data: bytes) -> int:
        r = 0
        for i, b in enumerate(data):
            if bin(b).count("1") & 1:
                r |= 0x80 >> i
        return r

    @staticmethod
    def _col_parity(data: bytes) -> int:
        return reduce(lambda a, b: a ^ b, data, 0)

    def _blocks(self, codeword: bytes) -> list[tuple[bytes, int, int]]:
        """Split the codeword into 10-byte blocks, returned as (data, R, C)."""
        if len(codeword) % self.BLOCK_LEN != 0:
            raise ECC_FAILURE(
                f"Codeword length {len(codeword)} is not a multiple of {self.BLOCK_LEN}")
        blocks = []
        for k in range(0, len(codeword), self.BLOCK_LEN):
            chunk = codeword[k:k + self.BLOCK_LEN]
            blocks.append((chunk[:self.DATA_LEN], chunk[self.DATA_LEN], chunk[self.DATA_LEN + 1]))
        return blocks

    def _syndrome(self, data: bytes, r: int, c: int) -> tuple[int, int]:
        # Recompute R and C and compare with the received ones.
        # A 1 bit in the result means that row/column doesn't match.
        return self._row_parity(data) ^ r, self._col_parity(data) ^ c

    def encode(self, message: bytes) -> bytes:
        if len(message) % self.DATA_LEN != 0:
            raise ValueError(f"Message length must be a multiple of {self.DATA_LEN} bytes")
        out = bytearray()
        for k in range(0, len(message), self.DATA_LEN):
            block = message[k:k + self.DATA_LEN]
            out += block
            out.append(self._row_parity(block))
            out.append(self._col_parity(block))
        return bytes(out)

    def extract_raw_data(self, codeword: bytes) -> bytes:
        return b"".join(codeword[k:k + self.DATA_LEN]
                        for k in range(0, len(codeword), self.BLOCK_LEN))

    def verify(self, codeword: bytes) -> bool:
        try:
            blocks = self._blocks(codeword)
        except ECC_FAILURE:
            return False
        return all(self._syndrome(d, r, c) == (0, 0) for d, r, c in blocks)

    def correct_and_decode(self, codeword: bytes) -> bytes:
        out = bytearray()
        for d, r, c in self._blocks(codeword):
            data = bytearray(d)
            row_syn, col_syn = self._syndrome(data, r, c)
            row_errs, col_errs = bin(row_syn).count("1"), bin(col_syn).count("1")
            if row_errs == 1 and col_errs == 1:
                # One bad row and one bad column: the data bit where they
                # cross is wrong, so flip it back.
                i = 7 - (row_syn.bit_length() - 1)
                data[i] ^= col_syn
            elif (row_errs, col_errs) in ((0, 0), (1, 0), (0, 1)):
                # No error, or only a parity bit (in R or C) was flipped,
                # so the data itself is fine.
                # Note: some 2-bit errors also look like this, and then
                # wrong data is returned without an error.
                pass
            else:
                raise ECC_FAILURE(
                    f"Uncorrectable error: {row_errs} row(s) and {col_errs} column(s) mismatch")
            out += data
        return bytes(out)

class CRC(ECC):
    """
    CRC code. Detects errors only, it doesn't correct them.

    Polynomials are stored as ints: bit k is the coefficient of x^k.
    The CRC is the remainder of (message * x^degree) / generator,
    and it is added to the end of the message.
    """
    TERM_RE = re.compile(r"x\^(\d+)|x|1")

    def __init__(self, *args):
        super().__init__(*args)
        if not args:
            raise ValueError("CRC requires a generator polynomial, e.g. x^8+x^2+x+1")
        self.generator = self._parse_polynomial("".join(args))
        self.degree = self.generator.bit_length() - 1
        if self.degree <= 0 or self.degree % 8 != 0:
            raise ValueError(f"Generator degree must be a positive multiple of 8, got {self.degree}")
        self.crc_len = self.degree // 8

    @classmethod
    def _parse_polynomial(cls, text: str) -> int:
        """Turn a string like 'x^8+x^2+x+1' into an int (bit k is set for each x^k)."""
        poly = 0
        for term in text.replace(" ", "").lower().split("+"):
            match = cls.TERM_RE.fullmatch(term)
            if not match:
                raise ValueError(f"Invalid polynomial term {term!r} in {text!r}")
            if match.group(1) is not None:
                exp = int(match.group(1))
            else:
                exp = 1 if term == "x" else 0
            if poly >> exp & 1:
                raise ValueError(f"Term x^{exp} appears twice in {text!r}")
            poly |= 1 << exp
        return poly

    def _mod(self, value: int) -> int:
        """Remainder of value / generator, using mod-2 long division (subtracting is XOR)."""
        for i in range(value.bit_length() - 1, self.degree - 1, -1):
            if value >> i & 1:
                value ^= self.generator << (i - self.degree)
        return value

    def encode(self, message: bytes) -> bytes:
        remainder = self._mod(int.from_bytes(message, "big") << self.degree)
        return message + remainder.to_bytes(self.crc_len, "big")

    def extract_raw_data(self, codeword: bytes) -> bytes:
        return codeword[:-self.crc_len]

    def verify(self, codeword: bytes) -> bool:
        if len(codeword) <= self.crc_len:
            return False
        return self._mod(int.from_bytes(codeword, "big")) == 0

    def correct_and_decode(self, codeword: bytes) -> bytes:
        if not self.verify(codeword):
            raise ECC_FAILURE("CRC mismatch: error detected, CRC cannot correct")
        return self.extract_raw_data(codeword)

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