"""Run one verification: python -I run_one.py <board> <instance> <artifact.json>. Prints one JSON line."""
import json
import os
import sys
import traceback

def _limits():
    try:
        import resource
        cpu = int(os.environ.get("QARENA_CPU", "0"))
        mem = int(os.environ.get("QARENA_MEM_MB", "0"))
        if cpu:
            resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 30))
        if mem and sys.platform.startswith("linux"):
            resource.setrlimit(resource.RLIMIT_AS, (mem * 2 ** 20, mem * 2 ** 20))
        os.nice(10)
    except (ImportError, OSError, ValueError):
        pass


_limits()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Reject, load_artifact  # noqa: E402

BOARDS = ("tcount", "andcount", "stabrank", "qldpc", "tnc", "emitter", "ftprep", "constadd", "catldpc", "qldpcopen", "mcz", "qrom", "fermion",
          "flagcheck", "distill", "ecdlp", "pnet", "decoder", "pcover", "qcells", "croute", "secp", "energy", "rotbank", "catldpck", "ebit",
          "logicdec", "opi", "aes", "aessamp")
MAX_BYTES = {"distill": 64 * 1024, "pnet": 16_777_216, "pcover": 262_144,  # per-board file caps (SPEC_v5 s.1, SPEC_v6 s.2-3); pnet: 16 MiB max, the six old instances keep 2 MiB via boards.json instance_max_artifact_bytes
             "ebit": 16_384,
             "qcells": 2_097_152,  # SPEC_v8 s.3
             "croute": 8_388_608,  # SPEC_v6 s.6
             "rotbank": 262_144,   # 256 KiB: a compact file at the 4,096-operation cap is at most 50 KB (review F2); also boards.json
             "opi": 16_384,        # SPEC_w2b_opi: 1,024 coefficients of at most four digits fit with room for whitespace
             "secp": 64 * 2 ** 20,  # secp256k1-pointadd: 64 MiB JSON (review_v8_fable S4), above load_artifact's 20 MiB default
             "aes": 64 * 2 ** 20,   # aes-oracle: 64 MiB JSON (SPEC_w3_aes s2)
             "aessamp": 64 * 2 ** 20}
# shape caps checked on the raw bytes before json.loads (macOS enforces no memory limit)
MAX_CONTAINERS = {"croute": 65_555,    # every legal croute file: 65,536 operations + up to 16 layer lists + placement + top level
                  "secp": 4,           # a legal secp file is one object {"format": ..., "payload": ...}
                  "rotbank": 4_098,    # one object, the ops list and 4,096 operation lists
                  "andcount": 4,       # one object and the U, V, W lists (SPEC_w2a s.3)
                  "tcount": 2,         # one object and the columns list
                  "opi": 2,            # one object and the coeffs list
                  "aes": 1_250_000,    # SPEC_w3_aes s2 caps before JSON decoding (containers, quotation marks, commas)
                  "aessamp": 1_250_000}
MAX_QUOTES = {"croute": 131_100,       # every legal croute file: 2 per operation name + the two keys (131,076)
              "secp": 16,              # 8 in a legal secp file
              "rotbank": 8_196,        # 2 per operation name (4,096 operations) + the two keys
              "andcount": 320_934,     # mult-283 at r = m^2: 2 x (2 x 80,089 + 283) strings + 5 keys + "hex-v1"
              "tcount": 332_888,       # 2 per column: at most 166,440 hex columns fit 20 MiB (126 bytes each at m = 163) + 3 keys + "hex-v1"
              "opi": 2,                # the one key "coeffs"
              "aes": 2_500_000, "aessamp": 2_500_000}
# per-instance shape caps (qa_w4_caps): croute grids with more operations than the board default; pcover instances whose file
# cap is above 256 KiB
MAX_CONTAINERS_BY_INSTANCE = {("croute", "cr1024-grid32"): 262_163,    # ops_max 262,144 + 16 layer lists + placement + 2
                              ("croute", "cr4096-grid64"): 1_048_595,   # ops_max 1,048,576 + 19, as for the board default
                              ("pcover", "pc2-n1000"): 2,     # a legal pcover file is one object and the settings list;
                              ("pcover", "pc2-n10000"): 2}    # lists nested in a 4 MiB file cost 212 MiB (cost_pcover nest4194304)
MAX_QUOTES_BY_INSTANCE = {("croute", "cr1024-grid32"): 524_316,         # 2 per operation name + the two keys + 24 spare
                          ("croute", "cr4096-grid64"): 2_097_180}
MAX_COMMAS = {"secp": 4,               # 1 in a legal secp file
              "rotbank": 12_288,       # 4,096 CX operations: 2 each + 4,095 between operations + 1 between the keys
              "andcount": 160_462,     # mult-283 at r = m^2: (r - 1) + (r - 1) + (m - 1) in the lists + 4 between the keys
              "tcount": 166_442,       # at most 166,440 columns: 166,439 in the list + 2 between the keys
              "opi": 1_023,            # at most 1,024 coefficients (p2153-n1024)
              "aes": 8_000_000, "aessamp": 8_000_000}


def main():
    board, inst, path = sys.argv[1:4]
    if board not in BOARDS:
        raise SystemExit("unknown board")
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "boards.json"), encoding="utf-8") as f:
        conf = json.load(f)["boards"][board]
    if inst not in conf["instances"]:
        raise SystemExit("unknown instance")
    try:
        caps = {k: d[board] for k, d in (("max_containers", MAX_CONTAINERS), ("max_quotes", MAX_QUOTES),
                                         ("max_commas", MAX_COMMAS)) if board in d}
        caps.update({k: d[board, inst] for k, d in (("max_containers", MAX_CONTAINERS_BY_INSTANCE),
                                                    ("max_quotes", MAX_QUOTES_BY_INSTANCE)) if (board, inst) in d})
        cap = conf.get("instance_max_artifact_bytes", {}).get(inst) or conf.get("max_artifact_bytes", MAX_BYTES.get(board, 20 * 1024 * 1024))
        art = load_artifact(path, cap, **caps)
        mod = __import__(board)
        res = mod.verify(inst, art)
    except Reject as e:
        res = {"status": "rejected", "detail": {"reason": str(e)[:2000]}}
    except RecursionError:
        res = {"status": "rejected", "detail": {"reason": "artifact nesting too deep"}}
    except MemoryError:
        res = {"status": "error", "detail": {"reason": "verifier memory limit reached"}}
    except Exception:
        res = {"status": "error", "detail": {"reason": "verifier internal error", "trace": traceback.format_exc()[-2000:]}}
    print(json.dumps(res))


if __name__ == "__main__":
    main()
