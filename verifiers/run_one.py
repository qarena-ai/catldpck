"""Run one verification: python -I run_one.py <board> <instance> <artifact.json>. Prints one JSON line."""
import json
import os
import re
import sys
import traceback

# Boards whose verifier caps memory by resident size (a cgroup per stage) instead of address space: Lean reserves far more address
# space than it uses (lean-qprog's arcsin check maps 25 to 40 GB to use about 6 GB), so RLIMIT_AS stays off.
# Their verifier also keeps the time budget itself (QARENA_CPU as its deadline), so RLIMIT_CPU stays off too: inherited by every
# stage, it would stop a four-thread Lean stage at QARENA_CPU CPU seconds, before the deadline.
LEAN_RSS_BOARDS = ("leanqprog", "rsasplit")


def _limits():
    try:
        import resource
        cpu = int(os.environ.get("QARENA_CPU", "0"))
        mem = int(os.environ.get("QARENA_MEM_MB", "0"))
        lean_rss = len(sys.argv) > 1 and sys.argv[1] in LEAN_RSS_BOARDS
        if cpu and not lean_rss:
            resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 30))
        if mem and sys.platform.startswith("linux") and not lean_rss:
            resource.setrlimit(resource.RLIMIT_AS, (mem * 2 ** 20, mem * 2 ** 20))
        os.nice(10)
    except (ImportError, OSError, ValueError):
        pass


if __name__ == "__main__" or not os.environ.get("QARENA_RUN_ONE_LOADER_ONLY"):
    # the limits (and the nice) apply when this file runs as the site's entry point and, as before, when it is imported;
    # a secpsplit run driver that imports it for board_load alone says so and gets none of them
    _limits()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Reject, load_artifact  # noqa: E402

BOARDS = ("tcount", "andcount", "stabrank", "qldpc", "tnc", "emitter", "ftprep", "constadd", "catldpc", "qldpcopen", "mcz", "qrom", "fermion", "cubict",
          "flagcheck", "distill", "ecdlp", "pnet", "decoder", "pcover", "qcells", "croute", "secp", "energy", "rotbank", "catldpck", "ebit",
          "logicdec", "opi", "aes", "aessamp", "resest", "bbcycle", "bbcycleown", "ecdfail", "zoned", "fusion", "intsqrt", "mlnand",
          "erasure", "rslocator", "hamevo", "magicprep", "purify", "fibcnot", "mub", "transt", "asin", "bloss", "lightop", "pis", "qreuse", "lstiles", "qccd", "bbdcirc", "bicycle", "simlayout", "chipmem", "sciup", "secpsplit", "codetable", "mldplan", "stackwire", "codeprep", "eocnot", "cczpulse", "pnetvol", "factorymove", "blockwidth", "leanfactor", "rsaladder", "chemcx", "crystalsu3", "f3subsetsum", "hlfdepth", "hlfdepthlb", "leanqprog", "rsasplit", "chemfactor", "chemlower", "chemtrotter", "finpayoff", "lossdec")
MAX_BYTES = {"distill": 64 * 1024, "cubict": 65_536, "pnet": 16_777_216, "pcover": 262_144,  # per-board file caps; pnet: 16 MiB max, the six old instances keep 2 MiB via boards.json instance_max_artifact_bytes
             "ebit": 16_384,
             "bloss": 1_048_576,   # bosonic-loss: 1 MiB (also boards.json)
             "erasure": 8_192,     # 8 KiB (a valid [[20,4]] file is about 400 bytes); no shape caps needed at this size
             "pis": 65_536,         # 64 KiB (a full 128-vector basis at n = 128 is about 4.5 KB); also boards.json
             "purify": 1_048_576,   # bell-purify: 1 MiB (weighted entries; the largest compact legal file, every entry weighted with 78-digit integers, is 730,688 bytes; 128 KiB before); also boards.json
             "mub": 1_048_576,     # 1 MiB (36 matrices of 36 x 36 three-digit entries are about 200 KB); also boards.json
             "bbcycle": 262_144,   # 256 KiB (the IBM two-gross cycle is 33 KB)
             "bbcycleown": 2_097_152,   # decoder-format predictions (two-gross cell: 266,668 bytes)
             "qcells": 2_097_152,  # the board's specification
             "croute": 8_388_608,  # the board's specification
             "rotbank": 262_144,   # 256 KiB: a compact file at the 4,096-operation cap is at most 50 KB; also boards.json
             "resest": 4 * 2 ** 20,   # 4 MiB, 10,000 components
             "opi": 16_384,        # 1,024 coefficients of at most four digits fit with room for whitespace
             "secp": 64 * 2 ** 20,  # secp256k1-pointadd: 64 MiB JSON, above load_artifact's 20 MiB default
             "aes": 64 * 2 ** 20,   # aes-oracle: 64 MiB JSON
             "aessamp": 64 * 2 ** 20,
             "ecdfail": 64 * 2 ** 20 + 4096,  # base64 of a 48 MiB ops.bin is exactly 64 MiB, plus the envelope
             "zoned": 4 * 2 ** 20,  # zoned-transport: 4 MiB
             "fusion": 4_194_304,  # fusion-policy: the board's specification table
             "intsqrt": 4_194_304,  # integer-sqrt: 4 MiB
             "mlnand": 2_097_152,   # ml-nand: 2 MiB (65,536 gates take about 1 MB)
             "rslocator": 262_144,   # rs-locator: 256 KiB
             "hamevo": 6 * 2 ** 20,  # hamiltonian-evolution: 6 MiB (2^16 rotations with the largest integers take 4.0 MB)
             "asin": 4_194_304,       # arcsin-kernel: 4 MiB (Harvard's 58,970-op port takes 1.2 MB)
             "magicprep": 65_536,    # ft-magicprep: 64 KiB (Comb's 372-op circuit takes 4,180 bytes); also boards.json
             "fibcnot": 4_096,       # fib-cnot: 4 KiB (a 128-letter word takes about 400 bytes); also boards.json
             "transt": 65_536,  # transversal-t: 64 KiB (128 rows of 128 characters are about 17 KB); also boards.json
             "lightop": 131_072,   # light-logical: 128 KiB (a support of all 9,216 qubits takes about 55 KB)
             "bbdcirc": 65_536,     # bb-dcirc: 64 KiB (a schedule of 2 x 45 rows of six layers is about 1.3 KB); also boards.json
             "chipmem": 4_194_304,   # chip-memory: 4 MiB (the house file takes 42 KB); also boards.json
             "factorymove": 1_048_576,   # factory-move: 1 MiB (a legal file has at most 2,000 jobs and 20,000 moves, about 0.3 MB compact; the converted release takes 36 KB); also boards.json
             "blockwidth": 8 * 2 ** 20,   # block-width: 8 MiB (a compact q102-lw3 file, 43,769 rows of 102 characters, takes 4.6 MB); also boards.json
             "cczpulse": 1_048_576,   # ccz-pulse: 1 MiB (the largest legal file, 972 rows of at most 484 characters, is about 0.47 MB; Haah-Hastings's [[109,19,3]] takes 26 KB); also boards.json
             "eocnot": 2_097_152,   # eo-cnot: 2 MiB (the largest legal content, 4,131 numbers of at most 402 characters, is about 1.7 MB; the published sequence takes 2.5 KB); also boards.json
             "stackwire": 4_194_304,   # stack-wiring: 4 MiB (the house files take 0.2 and 0.5 MB); also boards.json
             "simlayout": 1_048_576,  # sim-layout: 1 MiB (the house plans take 2 to 53 KB); also boards.json
             "secpsplit": 67_112_960,  # secp256k1-split: secp's 64 MiB plus 4 KiB for the plan; also boards.json
             "qccd": 4 * 2 ** 20,  # qccd-schedule: 4 MiB (the house schedules take 13 to 60 KB); also boards.json
             "qreuse": 1_048_576,   # qubit-reuse: 1 MiB (the house files take 24 KB at n = 400 and 49 KB at n = 800); also boards.json
             "lstiles": 8 * 2 ** 20,   # ls-tiles: 8 MiB (the 4,000,000-tile cap is not reachable in 8 MiB); also boards.json
             "bicycle": 64 * 2 ** 20,   # bicycle-isa: 64 MiB (the house multiplier takes 5.9 MB); also boards.json
             "codetable": 65_536,   # code-table: 64 KiB (64 rows of 252 letters are about 16 KB); also boards.json
             "codeprep": 4_194_304,   # code-prep: 4 MiB (QECirc's 1,081-CX encoder takes 18 KB); also boards.json
             "pnetvol": 4 * 2 ** 20,   # pauli-network-volume: 4 MiB (200,000 operations of at most 17 bytes each are 3.4 MB; the house file takes 66 KB); also boards.json
             "f3subsetsum": 65_536,   # f3-subsetsum: 64 KiB (the largest legal file, all 2,145 indices of f3-n64-easy, takes 9,627 bytes compact and 28,944 indented by four spaces, one index per line); also boards.json
             "leanfactor": 8 * 2 ** 20,   # lean-factor: 8 MiB of JSON around a Lean source of at most 4 MiB (the verifier caps the source); also boards.json
             "leanqprog": 32 * 2 ** 20,   # lean-qprog: 32 MiB of JSON around at most 16 MiB of Lean sources (the verifier caps the sources); also boards.json
             "rsaladder": 4_096,   # rsa-ladder: 4 KiB (a legal file is one key and at most 700 digits, about 720 bytes compact); also boards.json
             "crystalsu3": 32 * 2 ** 20,   # crystal-su3: 32 MiB (2^20 ops per gate at most; the house rows take 6 KB and 1.5 MB); also boards.json
             "mldplan": 8 * 2 ** 20,   # mld-plan: 8 MiB (the house plans take 0.35 and 1.1 MB); also boards.json
             "finpayoff": 16 * 2 ** 20}  # finpayoff: 16 MiB (largest verified literature artifact is 3.65 MB); also boards.json
# shape caps checked on the raw bytes before json.loads (macOS enforces no memory limit)
MAX_CONTAINERS = {"bloss": 4_096,     # the board's specification raw caps: 4,096 arrays and objects, 16,384 quotation marks, 8,192 commas
                  "cubict": 128,       # the board's specification raw caps (a legal file has 2 containers, at most 40 quotation marks and 16 commas)
                  "croute": 77_843,    # every legal croute file: 65,536 operations + up to 16 layer lists + placement + top level,
                                       # + 8 per target edge (1,536 on cr256-grid16): a parity file's RZ terms, at most 4 per
                                       # edge, each a list, and each RZ its terms list
                  "secp": 4,           # a legal secp file is one object {"format": ..., "payload": ...}
                  "ecdfail": 4,        # the same envelope as secp
                  "rotbank": 131_072,  # the 256 KiB byte cap allows at most 131,072 "[]" (IF,
                                       # success and recovery nest lists; the old 4,098 encoded 4,096 flat ops)
                  "andcount": 4,       # one object and the U, V, W lists
                  "tcount": 2,         # one object and the columns list
                  "tnc": 131_072,      # tnc: a legal file has T + 2 (the object, the two lists, one pair per step):
                                       # 1,651 at T = 1,649 (syc-20), 100,082 for cost_tnc's 1e5-tensor network; room for slips
                  "resest": 30_200,    # 10,000 components of at most 3 containers + program + 128 schedule entries
                  "opi": 2,            # one object and the coeffs list
                  "aes": 1_250_000,    # the board's specification caps before JSON decoding (containers, quotation marks, commas)
                  "aessamp": 2_250_000,  # an outer PZ / PCZ holds a record list, so a legal file has
                                         # up to 2 per outer record (2,000,000), block ops with their lists (200,000), 8,192
                                         # mapping lists and under 100 more: 2,208,293 (before: aes's 1,250,000)
                  "zoned": 65_639,     # object + initial + 100 pairs + ops + 16,384 operations of at most 4 lists each
                  "fusion": 1_884_162,  # 2 + 512 states x (8 + 3,160 edge pairs) + 131,072 operations x 2 (op list, KEEP list): exact for a legal file
                  "intsqrt": 131_074,  # G_max + 2 (every op, the ops list, the top level)
                  "mlnand": 65_538,    # exact for a legal file (object, gates list, 65,536 gates)
                  "rslocator": 4_098,  # G_max + 2 (every op, the ops list, the top level)
                  "hamevo": 65_538,    # the object, the list and 65,536 rotation lists (the legal maximum)
                  "asin": 131_074,     # arcsin-kernel: G_max + 2 (every op, the ops list, the top level); -mx cells below
                  "magicprep": 1_026,  # ft-magicprep: ops_max + 2 (every op, the ops list, the top level), exact for a legal file
                  "fibcnot": 2,        # the object and the word list (exact for a legal file); no other caps needed at 4 KiB
                  "transt": 3,         # the object and the two lists (x_stabilizers, t_powers), exact for a legal file
                  "lightop": 4,         # at most 4 (a legal file has 2: the object and the support list)
                  "bbdcirc": 93,        # bb-dcirc: the object, sx and sz, and 2 x 45 rows (bb90-d7; bb72-d7 has 75): exact for a legal file
                  "chipmem": 68_407,    # chip-memory: object + 3 qubit lists + layers list, <= 400 layers, <= 60,000 ops, 2 detector lists of <= 4,000: exact for a legal file
                  "simlayout": 106_500,  # sim-layout: 4 + ops_max x (2 + 11): the object, node, net, ops, and per op its list, payload and at most n - L <= 11 pairs
                  "sciup": 4,            # sci-upper: the object and its three lists
                  "secpsplit": 5,      # secp256k1-split: the object, adder, plan and the two window lists (exact for a legal file)
                  "qreuse": 4_402,     # qubit-reuse: exact for a legal file of the largest cell (object, events list, n + gates = 4,400 events at n = 800)
                  "qccd": 200_063,     # qccd-schedule: exact for a legal file (object, initial, at most 60 trap lists, events, 100,000 events and their paths)
                  "bicycle": 2_449_155,  # bicycle-isa (bi-mult45-m5): exact legal maximum 3 + 3 x 16,384 blocks + 4 x 600,000 instructions (IF with a COPY body)
                  "codeprep": 131_074,   # code-prep: the object, the gates list and 131,072 gates, exact for a legal file
                  "codetable": 2,        # the object and the stabilizers list, exact for a legal file
                  "finpayoff": 4_500_000}  # finpayoff: flat ops + compositional blocks/stages up to 2,000,000 expanded gates
MAX_QUOTES = {"bloss": 16_384,
              "cubict": 512,
              "croute": 131_100,       # every legal croute file: 2 per operation name + the two keys (131,076)
              "secp": 16,              # 8 in a legal secp file
              "ecdfail": 16,           # 8 in a legal ecdfail file
              "rotbank": 262_144,      # the byte cap (before: 2 per name of 4,096 flat ops + keys)
              "andcount": 320_934,     # mult-283 at r = m^2: 2 x (2 x 80,089 + 283) strings + 5 keys + "hex-v1"
              "tcount": 332_888,       # 2 per column: at most 166,440 hex columns fit 20 MiB (126 bytes each at m = 163) + 3 keys + "hex-v1"
              "tnc": 4_096,            # a legal tnc file has 4 (the two keys); room for extra or misspelled keys, whose message stays
              "resest": 450_000,       # at most 44 quotation marks per component (4 keys, id, template, 16 use entries)
              "opi": 2,                # the one key "coeffs"
              "aes": 2_500_000, "aessamp": 2_500_000,
              "zoned": 32_772,         # the two keys + one tag per operation (16,384)
              "fusion": 272_386,      # 2 per key: "states" + 10 keys per fusion state x 512, + 2 per operation name x 131,072 (512 x 256): exact for a legal file
              "intsqrt": 262_148,     # 2 G_max + 4 (every op name, the two keys)
              "mlnand": 4,             # exactly the 4 of the keys "gates" and "output" in every legal file
              "rslocator": 8_196,     # 2 G_max + 4 (every op name, the two keys)
              "hamevo": 131_074,       # the key + one Pauli string per rotation (65,536)
              "transt": 264,           # the four keys (8) + at most n - 1 = 127 rows (254) + logical_x (2): the legal maximum
              "asin": 262_148,         # arcsin-kernel: 2 G_max + 4 (every op name, the two keys)
              "magicprep": 2_056,    # ft-magicprep: 2 ops_max + 8 (every op name, the three keys, the target ray's name)
              "qreuse": 8_804,        # qubit-reuse: the two keys (4) + one tag per event (2 x 4,400 at n = 800): exact for a legal file
              "bbdcirc": 8,           # bb-dcirc: the three keys and the instance id, exact for a legal file
              "bicycle": 4_931_076,    # bicycle-isa (bi-mult45-m5): exact legal maximum 4 + 8 x 16,384 blocks + 8 x 600,000 instructions (IF with a JM body)
              "chipmem": 120_016,      # chip-memory: the seven keys (14), the instance id (2) and one gate name per op (2 x 60,000): exact for a legal file
              "simlayout": 16_390,     # sim-layout: the three keys (6) + one tag per operation (2 x 8,192)
              "sciup": 10,             # sci-upper: the four keys and the instance id
              "secpsplit": 28,         # secp256k1-split: 14 strings (keys and values) in every legal file
              "codetable": 130,       # code-table: the key (2) + at most rows_max = 64 strings (128): the legal maximum
              "codeprep": 262_146,     # code-prep: the key (2) + one gate name per gate (2 x 131,072), exact for a legal file
              "mldplan": 6,            # mld-plan: the keys "slices", "path" and the optional "split", exact for a legal file
              "finpayoff": 5_000_000}  # finpayoff: gate names and stage keys up to 2,000,000 expanded gates
# per-instance shape caps: croute grids with more operations than the board default; pcover instances whose file
# cap is above 256 KiB
MAX_CONTAINERS_BY_INSTANCE = {("croute", "cr1024-grid32"): 311_315,    # ops_max 262,144 + 19 + 8 x 6,144 edges (RZ terms)
                              ("croute", "cr4096-grid64"): 1_245_203,   # ops_max 1,048,576 + 19 + 8 x 24,576 edges
                              ("pcover", "pc2-n1000"): 2,     # a legal pcover file is one object and the settings list;
                              ("pcover", "pc2-n10000"): 2,    # lists nested in a 4 MiB file cost 212 MiB (cost_pcover nest4194304)
                              ("intsqrt", "isqrt-n16-a16-mx"): 262_146,
                              ("intsqrt", "isqrt-n16-a64-mx"): 262_146,
                              ("intsqrt", "isqrt-n20-a20-mx"): 262_146,
                              ("intsqrt", "isqrt-n20-a80-mx"): 262_146,  # integer-sqrt -mx twins: 2 G_max + 2 (an op and its PZ record list)
                              # rs-locator measurement twins: 2 G_max + 2 (a PZ op holds its record list; FORMAT.md s.6)
                              ("rslocator", "rs-q16-t2-a64-mx"): 8_194, ("rslocator", "rs-q32-t2-a96-mx"): 8_194,
                              # rs-locator t = 3 cells: G_max + 2 = 8,194 and 2 G_max + 2 = 16,386
                              ("rslocator", "rs-q16-t3-a160"): 8_194, ("rslocator", "rs-q16-t3-a160-mx"): 16_386,
                              ("bicycle", "bi-adder28-m3"): 172_291,   # bicycle-isa adder: 3 + 3 x 4,096 + 4 x 40,000 (exact legal maximum)
                              # mld-plan: 4T + 2G + 3, exact for the largest legal file of the cell (a split
                              # network of 2T tensors with all G groups listed: the object, slices, path and its 2T - 1 pairs, split,
                              # 2 per entry, one per tensor; T = 22,284 / 67,503 tensors, G = 5,254 / 10,029 groups)
                              ("mldplan", "mld-surface5-si1000-p2e-3"): 99_647, ("mldplan", "mld-color5-uniform-p1p5e-3"): 290_073}
MAX_QUOTES_BY_INSTANCE = {("croute", "cr1024-grid32"): 524_316,         # 2 per operation name + the two keys + 24 spare
                          ("croute", "cr4096-grid64"): 2_097_180,
                          ("rslocator", "rs-q16-t3-a160"): 16_388, ("rslocator", "rs-q16-t3-a160-mx"): 16_388,   # 2 G_max + 4
                          ("bicycle", "bi-adder28-m3"): 352_772}   # bicycle-isa adder: 4 + 8 x 4,096 + 8 x 40,000 (exact legal maximum)
# integer-sqrt -mx twins: 5 G_max + phase_refs_max (a PCZ has 4 commas plus one per reference after the first, plus
# the separator; before PCZ, 4 G_max + phase_refs_max = 655,360)
MAX_COMMAS_BY_INSTANCE = {("intsqrt", m): 786_432 for m in ("isqrt-n16-a16-mx", "isqrt-n16-a64-mx", "isqrt-n20-a20-mx",
                                                          "isqrt-n20-a80-mx")}
MAX_COMMAS = {"bloss": 8_192,
              "cubict": 512,
              "secp": 4,               # 1 in a legal secp file
              "ecdfail": 4,            # 1 in a legal ecdfail file
              "rotbank": 262_144,      # the byte cap (record lists add commas; before 12,288)
              "andcount": 160_462,     # mult-283 at r = m^2: (r - 1) + (r - 1) + (m - 1) in the lists + 4 between the keys
              "tcount": 166_442,       # at most 166,440 columns: 166,439 in the list + 2 between the keys
              "tnc": 262_144,          # a legal tnc file has 2T + S - 3 (T tensors, S >= 1 slices; 2T - 2 without): 3,359 at syc-20, 200,158 for cost_tnc's network
              "opi": 1_023,            # at most 1,024 coefficients (p2153-n1024)
              "aes": 8_000_000, "aessamp": 32 * 2 ** 20,   # aessamp: the byte cap's own bound:
                                       # a JSON text of B bytes has fewer than B / 2 commas. Record lists in
                                       # block definitions are bounded only by the byte cap (MAX_REFS counts the expanded
                                       # circuit), so the earlier 12,000,000 (and 8,000,000 before)
                                       # refused legal files. At 64 MiB the worst shape for json.loads, 22.4 million values
                                       # -9 (3 bytes, a new int each), peaks at 996 MiB of the 2,048 MiB in 0.8 s
              "intsqrt": 524_288,     # 4 G_max (3 inside a CCX, 1 between ops)
              "mlnand": 131_072,       # 65,536 gates: one inside each, 65,535 between them, one between the two keys
              "rslocator": 16_384,    # 4 G_max (3 inside each op + the separators + 1 between the keys)
              "hamevo": 196_607,       # 2 per rotation + 65,535 between rotations (the legal maximum)
              "transt": 256,           # 3 between the keys + at most 126 between rows + at most 127 between powers (n <= 128)
              "asin": 524_288,         # arcsin-kernel: 4 G_max (3 inside a CCX, 1 between ops)
              "lightop": 9_217,        # at most 9,217 (a support of all 9,216 qubits has 9,215, plus one between the keys)
              "magicprep": 2_369,    # ft-magicprep: 2 between the three keys + 1,023 between ops + 2 in each of 320 CX + 1 in each of 704 others
              "qreuse": 9_600,        # qubit-reuse: 1 between the keys + 4,399 between events + 2 per P (800) + 1 per G (3,600) at n = 800: exact
              "bbdcirc": 540,         # bb-dcirc: 2 between the keys + 2 x (44 between rows + 45 x 5 inside rows) (bb90-d7; bb72-d7 has 432)
              "chipmem": 692_592,      # chip-memory: 6 between keys + 3 x 63 in the qubit lists + 399 between layers + 59,999 between ops + 2 per op (120,000) + 2 x (3,999 + 4,000 x 63) in the detectors
              "simlayout": 196_574,    # sim-layout: 2 + 2 + 8 (keys, node, net) + 8,191 between ops + 8,192 x (1 + 21) inside ops + 6,147 gate indices
              "sciup": 393_216,        # sci-upper: 3 x 131,072 entries (3 L - 3 inside the lists + 3 between the keys)
              "secpsplit": 604,        # secp256k1-split: 6 between keys + at most 598 between the window sizes (600 windows)
              "codeprep": 393_215,     # code-prep: 131,071 between gates + 2 inside each of 131,072 two-qubit gates, exact for a legal file
              "codetable": 63,         # code-table: at most rows_max - 1 = 63 between the strings (one key, no other comma)
              "finpayoff": 12_000_000}  # finpayoff: operands and phase record lists within the 16 MiB byte cap
# rs-locator -mx twins: 5 G_max + phase_refs_max (a PCZ has 4 commas plus one per reference after the first, plus the
# separator; before PCZ, 4 G_max + phase_refs_max: 32,768 at t = 2 and 36,864 at t = 3); the reversible t = 3 cell keeps 4 G_max
MAX_COMMAS_BY_INSTANCE.update({("rslocator", "rs-q16-t2-a64-mx"): 36_864,   # 5 x 4,096 + 16,384
                                ("rslocator", "rs-q32-t2-a96-mx"): 36_864,
                                ("rslocator", "rs-q16-t3-a160"): 32_768,      # t = 3 cells: 4 G_max, and 5 G_max + phase_refs_max
                                ("rslocator", "rs-q16-t3-a160-mx"): 45_056})
# arcsin-kernel measurement cells: a PZ / PCZ op holds its record list (2 G_max + 2 containers); a PCZ has 4 commas plus one per
# reference after the first, plus the separator (5 G_max + phase_refs_max commas)
MAX_CONTAINERS_BY_INSTANCE.update({("asin", "asin-hhl21-mx"): 262_146, ("asin", "asin-hhl9-mx"): 32_770})
MAX_COMMAS_BY_INSTANCE.update({("asin", "asin-hhl21-mx"): 786_432, ("asin", "asin-hhl9-mx"): 98_304})
# mld-plan: 8T + K - G + 61, exact for the largest legal file of the cell: 2 between the three keys,
# 63 between 64 slices, 2T' - 3 in a path of T' = 2T tensors, and in the split G - 1 between entries, one inside each entry,
# R - G between tensors and K + R - 2G inside the R = 2T listed tensors (a tree over k legs with n tensors has k + n - 2 commas
# inside its tensors); K = the outer legs summed over the groups (31,183 / 86,475)
MAX_COMMAS_BY_INSTANCE.update({("mldplan", "mld-surface5-si1000-p2e-3"): 204_262, ("mldplan", "mld-color5-uniform-p1p5e-3"): 616_531})
# secp256k1-split v2 files: the caps above are the exact counts of a legal v1 file
# and refuse every qecc-split-v2 file. A file the v1 caps refuse gets these caps instead when its raw bytes declare format
# qecc-split-v2, and keeps the v1 rejection if the parsed object is not a v2 file, so every v1 verdict is unchanged. Bound:
# the board's byte cap; 2^23 arrays and objects, 2^20 quotation marks, 2^24 commas (submission #2's final build: 2,274,324 / 3,110 /
# 4,510,866).
V2_RAW_CAPS = {"secpsplit": {"max_containers": 1 << 23, "max_quotes": 1 << 20, "max_commas": 1 << 24}}
V2_FORMAT = re.compile(rb'"format"\s*:\s*"qecc-split-v2"')
# a qecc-split-v4 file gets the same caps on the same terms (its tables and digit lists are v2's size)
def _json_spelling(s):
    """A bytes pattern for every JSON spelling of the string s: each character literal or as a \\u escape, its hexadecimal
    digits in either case (FORMAT_V4 section 16)."""
    out = b""
    for ch in s:
        hx = "".join("[%s%s]" % (c.lower(), c.upper()) if c.isalpha() else c for c in "%04x" % ord(ch))
        out += b"(?:" + re.escape(ch.encode()) + rb"|\\u" + hx.encode() + b")"
    return out


# any JSON spelling of the key and the value (a legal file that wrote "qecc-split-v\u0034" had
# matched no pattern and was refused under v1's container cap)
V4_FORMAT = re.compile(rb'"' + _json_spelling("format") + rb'"\s*:\s*"' + _json_spelling("qecc-split-v4") + rb'"')
# FORMAT_V4 section 16: a file whose raw bytes and top level declare qecc-split-v4 is
# loaded with the byte cap alone (strict JSON, no count of arrays, objects, quotation marks or commas), so every file
# within the board's byte cap that the format allows loads: v2's raw caps refuse legal v4 files (2^16 steps in each of 16
# programs need about 15 million quotation marks), and the heaviest files within the cap parse within the v4 lane (16,000 MB):
# 64 MiB of one-element lists peak at 1.94 GB in 1.8 s, 6 million distinct keys take 4.3 s and 1.62 GB, and nesting deeper
# than the interpreter's limit is refused by main (RecursionError). The v1 and v2 paths are unchanged.
V4_RAW_CAPS = {"secpsplit": {"max_containers": 1 << 62, "max_quotes": None, "max_commas": None}}


def _declares_v2(path):
    """The formats the raw bytes declare: qecc-split-v2 by V2_FORMAT and qecc-split-v4 by
    V4_FORMAT. A parsed file keeps the larger caps only for a format its own pattern matched, so a v1 or v2 file is
    treated exactly as before."""
    with open(path, "rb") as f:
        data = f.read()
    return {fm for fm, rx in (("qecc-split-v2", V2_FORMAT), ("qecc-split-v4", V4_FORMAT)) if rx.search(data) is not None}

# stack-wiring, exact for a legal file of n qubits and m couplers: containers 3 + n + m (the object, the two
# lists, one per position and one per route); quotes 4 + 2 m (the two keys and one moves string per route); commas 2 n + 5 m - 1
# (1 between the keys, n - 1 between positions and 1 inside each, m - 1 between routes and 4 inside each)
for _i, _n, _m in (("sw-gross-144", 288, 864), ("sw-twogross-288", 576, 1728)):
    MAX_CONTAINERS_BY_INSTANCE[("stackwire", _i)] = 3 + _n + _m
    MAX_QUOTES_BY_INSTANCE[("stackwire", _i)] = 4 + 2 * _m
    MAX_COMMAS_BY_INSTANCE[("stackwire", _i)] = 2 * _n + 5 * _m - 1

# sci-basis, exact for a legal file of L <= 131,072 entries in norb = n
# orbitals: containers 9 + 2 n (the object, the three lists, basis, its two spin objects, the two M lists and their 2 n rows);
# quotes 24 (the five keys, the instance id, alpha and beta in basis, D and M twice); commas 3 L + 2 n^2 + 2 (3 (L - 1) inside
# the three lists, 4 between the five keys, 1 between the spins, 1 inside each spin object, n^2 - 1 inside each matrix)
for _i, _n, _L in (("sci-basis-fe4s4-m16", 36, 131_072),):
    MAX_CONTAINERS_BY_INSTANCE[("sciup", _i)] = 9 + 2 * _n
    MAX_QUOTES_BY_INSTANCE[("sciup", _i)] = 24
    MAX_COMMAS_BY_INSTANCE[("sciup", _i)] = 3 * _L + 2 * _n * _n + 2
# The molecular cells take the same optional basis, so the same caps with their n and L (36 and 131,072;
# 54 and 131,072; 10 and 32,768), written out per cell so that every other board's view of this module stays the same
# (tools/verifier_history.py). A file without a basis that the board's caps above refused is now refused by rule 1 (format)
# instead, still rejected.
MAX_CONTAINERS_BY_INSTANCE.update({("sciup", "sci-fe4s4-m16"): 9 + 2 * 36, ("sciup", "sci-femoco54-m16"): 9 + 2 * 54,
                                   ("sciup", "sci-n2-sto3g"): 9 + 2 * 10})
MAX_QUOTES_BY_INSTANCE.update({("sciup", "sci-fe4s4-m16"): 24, ("sciup", "sci-femoco54-m16"): 24, ("sciup", "sci-n2-sto3g"): 24})
MAX_COMMAS_BY_INSTANCE.update({("sciup", "sci-fe4s4-m16"): 3 * 131_072 + 2 * 36 * 36 + 2,
                               ("sciup", "sci-femoco54-m16"): 3 * 131_072 + 2 * 54 * 54 + 2,
                               ("sciup", "sci-n2-sto3g"): 3 * 32_768 + 2 * 10 * 10 + 2})
# The Hubbard cells take the same optional basis: the same counts with n = 64, L = 131,072 (sci-hubbard8-m16) and
# n = 16, L = 512 (sci-hubbard4-m8). sci-hubbard4-m8 keeps the board's comma cap (393,216), which is above its exact count (2,050),
# so that every file without a basis meets the same comma cap as before.
MAX_CONTAINERS_BY_INSTANCE.update({("sciup", "sci-hubbard8-m16"): 9 + 2 * 64, ("sciup", "sci-hubbard4-m8"): 9 + 2 * 16})
MAX_QUOTES_BY_INSTANCE.update({("sciup", "sci-hubbard8-m16"): 24, ("sciup", "sci-hubbard4-m8"): 24})
MAX_COMMAS_BY_INSTANCE.update({("sciup", "sci-hubbard8-m16"): 3 * 131_072 + 2 * 64 * 64 + 2})
# The molecular cells sci-p450-m16, sci-ru-xviii-m16 and sci-fe2s2-m16 take the same optional basis: the same counts with
# n = 58, 56 and 20 and L = 131,072, written out per cell as above. Unregistered, a cell would get the board's caps (4
# containers), which refuse every file with a basis.
MAX_CONTAINERS_BY_INSTANCE.update({("sciup", "sci-p450-m16"): 9 + 2 * 58, ("sciup", "sci-ru-xviii-m16"): 9 + 2 * 56,
                                   ("sciup", "sci-fe2s2-m16"): 9 + 2 * 20})
MAX_QUOTES_BY_INSTANCE.update({("sciup", "sci-p450-m16"): 24, ("sciup", "sci-ru-xviii-m16"): 24, ("sciup", "sci-fe2s2-m16"): 24})
MAX_COMMAS_BY_INSTANCE.update({("sciup", "sci-p450-m16"): 3 * 131_072 + 2 * 58 * 58 + 2,
                               ("sciup", "sci-ru-xviii-m16"): 3 * 131_072 + 2 * 56 * 56 + 2,
                               ("sciup", "sci-fe2s2-m16"): 3 * 131_072 + 2 * 20 * 20 + 2})


# eo-cnot, exact for a legal file of P pulses over a field of degree n (the instance caps P <= 64, n <= 32;
# test_eocnot checks the numbers against the instance): containers 5 + 4 P (the object, field, poly, interval and pulses; per pulse its
# object and the edge, re and im lists); quotes 14 + 2 n + P (10 + 4 n) (the keys field, pulses, poly and interval, n + 1
# coefficients and two endpoints; per pulse three keys, two spin names and at most 2 n numbers); commas 2 + n + P (2 n + 2)
EOCNOT_CAPS = (64, 32)
MAX_CONTAINERS["eocnot"] = 5 + 4 * EOCNOT_CAPS[0]
MAX_QUOTES["eocnot"] = 14 + 2 * EOCNOT_CAPS[1] + EOCNOT_CAPS[0] * (10 + 4 * EOCNOT_CAPS[1])
MAX_COMMAS["eocnot"] = 2 + EOCNOT_CAPS[1] + EOCNOT_CAPS[0] * (2 * EOCNOT_CAPS[1] + 2)


# ccz-pulse, exact for a legal file (the board's rules: n1 + n2 + n3 <= 486, at most n rows
# in S and n in L per block, at most 162 triples): containers 12 + 162 (the object, blocks, three block objects, three S and three L
# lists, triples, one list per triple); quotes 4 + 18 + 2 x 972 (the keys blocks and triples, n S L per block, two per row); commas
# 9 + 969 + 485 (the object, blocks and block objects; at most 972 rows in at least three non-empty lists; 3 T - 1 for T = 162 triples)
MAX_CONTAINERS["cczpulse"] = 12 + 162
MAX_QUOTES["cczpulse"] = 4 + 18 + 2 * 972
MAX_COMMAS["cczpulse"] = 9 + 969 + 485

# pauli-network-volume, exact for a legal file of G <= 200,000 operations (pnetvol.OPS_MAX): containers
# G + 2 (the object, the ops list, one list per operation); quotes 2 + 2 G (the key ops, one name per operation); commas 4 G - 1
# (G - 1 between operations, at most 3 inside one: R has four entries)
MAX_CONTAINERS["pnetvol"] = 200_000 + 2
MAX_QUOTES["pnetvol"] = 2 + 2 * 200_000
MAX_COMMAS["pnetvol"] = 4 * 200_000 - 1
# factory-move, exact for a legal file (the board's rules: at most J = 2,000 jobs
# and M = 20,000 moves): containers 3 + 2 J + M (the object, pulses and jobs; per job its object and moves list; one list per
# move); quotes 6 + 6 J (the keys pulses, readout, jobs; aod, start, moves per job); commas 2 + 10 + (J - 1) + sum over jobs of
# (2 + (m - 1) + m) = 11 + 2 J + 2 M. With the optional key assign (G = 1,188 gates in 11
# instance pulses, at most G pulses): containers + 12 (assign and its 11 lists), quotes + 2 (its key), commas 3 + (G - 1) +
# (10 + G - 11) + (J - 1) + J + 2 M = 2 G + 2 J + 2 M (keys, pulses, assign, jobs)
MAX_CONTAINERS["factorymove"] = 15 + 2 * 2000 + 20000
MAX_QUOTES["factorymove"] = 8 + 6 * 2000
MAX_COMMAS["factorymove"] = 2 * 1188 + 2 * 2000 + 2 * 20000
# f3-subsetsum, exact for a legal file: containers 2 (the object and the subset list); quotes 2 (the key
# subset); commas at most m - 1 = 2,144 (the largest cell, f3-n64-easy, has m = 2,145 vectors and a legal list has distinct entries)
MAX_CONTAINERS["f3subsetsum"] = 2
MAX_QUOTES["f3subsetsum"] = 2
MAX_COMMAS["f3subsetsum"] = 2144

# block-width, exact for a legal file (the board's rules: the object and three lists;
# 2k + N row strings and three keys; commas 2 between the keys, k - 1 in x and in z, N - 1 in reps)
MAX_CONTAINERS["blockwidth"] = 4
for _i, (_k, _N) in {"q102-lw3": (22, 43_725), "q70-lw6": (6, 4_095)}.items():
    MAX_QUOTES_BY_INSTANCE[("blockwidth", _i)] = 6 + 2 * (2 * _k + _N)
    MAX_COMMAS_BY_INSTANCE[("blockwidth", _i)] = 2 * _k + _N - 1

# rsa-ladder, exact for a legal file: containers 1 (the object); quotes 4 (the key "factor" or "k" and the
# digit string); no comma (one key). Raw counts include characters inside strings, which a legal file never has (digits only).
MAX_CONTAINERS["rsaladder"] = 1
MAX_QUOTES["rsaladder"] = 4
MAX_COMMAS["rsaladder"] = 0
# Boards whose refused files are withheld while the verdict's report is public (rsa-ladder): the strict JSON
# loader's messages must not quote the file either (verifiers/common.py load_artifact, echo=False).
NO_ECHO = {"rsaladder"}
# crystal-su3, exact for a legal file of G <= 2^20 ops per gate and N <= 1,080 elements: containers 6 + 2 G (the
# object, code, mul, mul.ops, inv, inv.ops, one list per op); quotes 14 + 4 G (seven keys, one gate name per op); commas
# N + 1 + 8 G (2 between the keys, N - 1 in code, 1 in each gate object, G - 1 between the ops of a gate and at most 3 inside one)
# measured gate lists: a PZ / PCZ op is two containers (the op and its record list) and up to
# five commas plus one per record reference after the first (at most 2^20 references per list, crystalsu3.REFS_MAX)
MAX_CONTAINERS["crystalsu3"] = 6 + 4 * 2 ** 20
MAX_QUOTES["crystalsu3"] = 14 + 4 * 2 ** 20
MAX_COMMAS["crystalsu3"] = 1080 + 1 + 12 * 2 ** 20
# chem-cx, exact for a legal file of G <= 262,144 gates (chemcx gates_max): containers G + 2 (the object, the
# gates list, one list per gate); quotes 2 + 4 G (the key gates; per gate its name and, for a rotation, its angle string); commas
# 3 G - 1 (G - 1 between gates, 2 inside one). The 24 MiB file cap is boards.json max_artifact_bytes.
MAX_CONTAINERS["chemcx"] = 262_144 + 2
MAX_QUOTES["chemcx"] = 2 + 4 * 262_144
MAX_COMMAS["chemcx"] = 3 * 262_144 - 1
# hlf-depth, exact for a legal file of G <= 65,536 gates and n <= 9 outputs: containers G + 3 (the object, the gates
# list, one list per gate, the outputs list); quotes 4 + 2 G (the two keys, one table string per gate); commas 3 G + 8 (one between
# the keys, G - 1 between gates, 2 inside each, at most 8 in outputs). The 2 MiB file cap is boards.json max_artifact_bytes.
MAX_BYTES["hlfdepth"] = 2 * 2 ** 20
MAX_CONTAINERS["hlfdepth"] = 65_536 + 3
MAX_QUOTES["hlfdepth"] = 4 + 2 * 65_536
MAX_COMMAS["hlfdepth"] = 3 * 65_536 + 8
# hlf-depth-lb, exact for a legal file: containers 2 (the object and the rows list); quotes 8 (three keys and the
# base64 string, whose alphabet has no quotation mark, comma or bracket); commas 2 + (rows - 1) <= 65,537 (rows <= 65,536).
MAX_BYTES["hlfdepthlb"] = 64 * 2 ** 20
MAX_CONTAINERS["hlfdepthlb"] = 2
MAX_QUOTES["hlfdepthlb"] = 8
MAX_COMMAS["hlfdepthlb"] = 2 + 65_535
# rsa-split-v1: loaded under the 64 MiB byte cap alone (the verifier enforces its own container, nesting, and aggregate RSS caps)
MAX_BYTES["rsasplit"] = 67_112_960
MAX_CONTAINERS["rsasplit"] = 1 << 62
# chem-factor: 32 MiB; containers 3 + (2*1711)*(3 + 58) = 208,745 on chem-p450; quotes/commas bounded by byte cap
MAX_BYTES["chemfactor"] = 33_554_432
MAX_CONTAINERS["chemfactor"] = 208_745
MAX_QUOTES["chemfactor"] = 16_777_216
MAX_COMMAS["chemfactor"] = 8_388_608
# chem-lower: 32 MiB max (per-instance tiers in boards.json); exact legal max 57,429 containers, 147,788 quotes, <= 3,000,000 commas
MAX_BYTES["chemlower"] = 33_554_432
MAX_CONTAINERS["chemlower"] = 65_536
MAX_QUOTES["chemlower"] = 160_000
MAX_COMMAS["chemlower"] = 3_000_000
# chem-trotter: 32 MiB; covers dense and sparse Cayley CSA/DF fragment lists up to M = 1,800
MAX_BYTES["chemtrotter"] = 33_554_432
MAX_CONTAINERS["chemtrotter"] = 2_000_000
MAX_QUOTES["chemtrotter"] = 6_500_000
MAX_COMMAS["chemtrotter"] = 6_500_000

def load_board_artifact(board, path, cap, caps):
    """The artifact as the board loads it: the board's caps, then for secpsplit the larger caps of a format the raw bytes
    declare (qecc-split-v2: V2_RAW_CAPS; qecc-split-v4: the byte cap alone)."""
    try:
        return load_artifact(path, cap, **caps)
    except Reject as e:
        declared = _declares_v2(path) if board in V2_RAW_CAPS else set()
        if not declared:
            raise
        if "qecc-split-v4" in declared:
            try:
                art4 = load_artifact(path, cap, **V4_RAW_CAPS[board])
            except Reject:
                art4 = None
            if isinstance(art4, dict) and art4.get("format") == "qecc-split-v4":
                return art4            # a v4 file loads within the byte cap alone
            if "qecc-split-v2" not in declared:
                raise e                # declared v4 only, and not a v4 file: the v1 caps' rejection, as before
            art4 = None
        try:
            art = load_artifact(path, cap, **V2_RAW_CAPS[board])
        except Reject:
            if "qecc-split-v2" not in declared:
                raise e                # declared v4 only: the v1 caps' rejection, as before that
            raise
        if art.get("format") not in declared:
            raise e
        return art


def main():
    board, inst, path = sys.argv[1:4]
    if board not in BOARDS:
        raise SystemExit("unknown board")
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "boards.json"), encoding="utf-8") as f:
        conf = json.load(f)["boards"][board]
    if inst not in conf["instances"]:
        raise SystemExit("unknown instance")
    if board == "secpsplit" and hasattr(sys, "set_int_max_str_digits"):
        # (FORMAT_V4 16, "Integer strings"): the board sets Python's integer-string limit to its
        # default, 4,300 digits, before the first byte is read, so no host setting changes how the file parses
        sys.set_int_max_str_digits(4300)
    if board == "secpsplit":
        # (FORMAT_V4 16, "The supervisor"): every secpsplit file is
        # read and verified in a child process, the verifying process, under secpsplit_v4_super, which alone prints the
        # result. A v4 file's result is printed only after the child exited cleanly, left no process and the tree's CPU
        # time is within the v4 budget; any other file's result is printed as the child made it (v1 and v2 unchanged)
        # loaded by name, as the board's own module is (__import__(board) below): the shared run_one.py that every board's
        # bundle carries imports no board module statically (tests/test_registry.py)
        S = __import__("secpsplit_v4_super")
        per, tree, _ = S.board_limits()

        def job():
            res, v4 = _verify(board, inst, path, conf)
            if not v4:
                res["_supervise"] = {"plain": True}
            return res
        print(json.dumps(S.run(job, per, tree)))
        return
    print(json.dumps(_verify(board, inst, path, conf)[0]))


def board_load(board, inst, path, conf):
    """The artifact as the site loads it for (board, instance): the board's byte cap and its container, quote and comma
    caps (one function, which the secpsplit run drivers call too)."""
    caps = {k: d[board] for k, d in (("max_containers", MAX_CONTAINERS), ("max_quotes", MAX_QUOTES),
                                     ("max_commas", MAX_COMMAS)) if board in d}
    caps.update({k: d[board, inst] for k, d in (("max_containers", MAX_CONTAINERS_BY_INSTANCE),
                                                ("max_quotes", MAX_QUOTES_BY_INSTANCE),
                                                ("max_commas", MAX_COMMAS_BY_INSTANCE)) if (board, inst) in d})
    if board in NO_ECHO:
        caps["echo"] = False
    cap = conf.get("instance_max_artifact_bytes", {}).get(inst) or conf.get("max_artifact_bytes", MAX_BYTES.get(board, 20 * 1024 * 1024))
    return load_board_artifact(board, path, cap, caps)


def _verify(board, inst, path, conf):
    """Load and verify one file: (the result, whether the loaded file is a qecc-split-v4 file)."""
    art = None
    try:
        art = board_load(board, inst, path, conf)
        mod = __import__(board)
        res = mod.verify(inst, art)
    except Reject as e:
        res = {"status": "rejected", "detail": {"reason": str(e)[:2000]}}
    except RecursionError:
        res = {"status": "rejected", "detail": {"reason": "artifact nesting too deep"}}
    except MemoryError:
        res = {"status": "error", "detail": {"reason": "verifier memory limit reached"}}
        if board == "secpsplit":
            # (FORMAT_V4 16, "The whole verification"): the report names the host resource
            res["resource"] = "memory"
    except Exception:
        res = {"status": "error", "detail": {"reason": "verifier internal error", "trace": traceback.format_exc()[-2000:]}}
    v4 = isinstance(art, dict) and art.get("format") == "qecc-split-v4"
    if art is None and board == "secpsplit":
        # (FORMAT_V4 16): a file whose raw bytes declare qecc-split-v4 and that the loader
        # refused is a v4 verification too, so its refusal gets the supervisor's checks and record
        try:
            v4 = "qecc-split-v4" in _declares_v2(path)
        except (OSError, MemoryError):
            v4 = True
    return res, v4


if __name__ == "__main__":
    main()
