"""Report the sizes of the two finite instruction strings, without building tables."""
from pathlib import Path
from runpy import run_path
from hashlib import sha256

for name in ("order", "walls"):
    base = Path(__file__).resolve().parent / name
    compiler = run_path(str(base / "compiler_vm.py"))["compile_rule"]
    integer, program, registers, _, depth = compiler(base / "rule.py")
    packed = integer.to_bytes(16 * len(program), "little")
    print(name, len(program), len(registers), depth, integer.bit_length())
    print(sha256(packed).hexdigest())
