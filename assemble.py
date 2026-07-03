import argparse
import colorama
import sys

parser = argparse.ArgumentParser()
parser.add_argument("file", help = "The asm file to compile")

args = parser.parse_args()

with open(args.file, 'r') as f:
    origText = f.readlines()


def padByte(value: bytes, paddingBytes: int = 8, paddingValue: bytes = b'\x00') -> bytearray:
    return bytearray(value.rjust(paddingBytes, paddingValue))

def validateRegisterStr(v: str) -> None:
    if not v.startswith("r"):
        tip = ""
        if v.isnumeric():
            tip = f" Did you mean: r{v}?"
        printStderr("ERROR", f"Failed to parse value of type REGISTER: '{v}'.{tip}")
        raise ValueError(f"Expected register, recieved: {v}")
    
def printStderr(t: str, v: str):
    print(f"{colorama.Fore.RED}{t.upper().ljust(8)}  {v}{colorama.Fore.RESET}", file=sys.stderr)

class Symbol:
    def __init__(self, name: str) -> None:
        if not isinstance(name, str):
            name = str(name)

        self.name = name

INSTRUCTIONS = {
    "ADD": [padByte(b'\x01'), "reg", "reg", "reg"],
    "JMP": [padByte(b'\x02'), "sym"]
}

symbol_table = {}

# Step 1: Compilation

stage1BuildOutput = []

byte_counter = 0
for line in origText:
    print(f"Building... [{byte_counter} bytes outputted, {len(list(symbol_table.keys()))} symbols created]", end='\r')
    if not line.strip():
        continue

    line = line.strip()

    if line.endswith(":"):
        if symbol_table.get(line[:-1].strip()) is not None:
            printStderr("WARNING", f"Duplicate symbol `{line[:-1].strip()}`. Originally found at byte {int.from_bytes(symbol_table.get(line[:-1].strip()))}, found again at byte {byte_counter}. The previous entry will be overwritten.")

        symbol_table[line[:-1].strip()] = byte_counter.to_bytes(8, "little")
    else:
        tokens = line.strip().split(" ")
        compinstr = INSTRUCTIONS[tokens[0]]
        token_no = 1
        for instr in compinstr:
            if isinstance(instr, bytearray):
                stage1BuildOutput.append(instr)
                byte_counter += len(instr)
            elif instr == "reg":
                validateRegisterStr(tokens[token_no])
                reg = tokens[token_no].removeprefix("r")
                reg = int(reg)
                reg = reg.to_bytes(1, 'little')
                stage1BuildOutput.append(reg)
                byte_counter += len(reg)
                token_no += 1
            elif instr == "sym":
                sym = Symbol(tokens[token_no])
                stage1BuildOutput.append(sym)
                byte_counter += 8
                token_no += 1

print(f"Building... [{byte_counter} bytes outputted, {len(list(symbol_table.keys()))} symbols created]", end='\n\n')

# Step 2: Internal Linking

stage2BuildOutput = stage1BuildOutput.copy()

bytes_to_process = byte_counter
byte_counter = 0
syms_processed = 0
for i, value in enumerate(stage2BuildOutput):
    print(f"Linking...  [{byte_counter}/{bytes_to_process} bytes processed, {syms_processed} symbols replaced]", end='\r')
    if isinstance(value, Symbol):
        stage2BuildOutput[i] = symbol_table[value.name]
        byte_counter += len(symbol_table[value.name])
        syms_processed += 1
    else:
        byte_counter += len(value)

print(f"Linking...  [{byte_counter}/{bytes_to_process} bytes processed, {syms_processed} symbols replaced]", end='\n\n')
