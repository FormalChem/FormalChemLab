"""FormalChemLab exact arithmetic, contracts and verification bridges."""

from .assumptions import AssumptionLedger
from .bridge import (ChemlibCatalog, canonical_pair_id, emit_discovery_feedback,
                     reconcile_system_ref_with_protocol)
from .bridge.formalchemgen_sidecar import (emit_assumption_ledger, read_assumption_ledger,
                                           read_discovery_feedback)
from .contracts import (SchemaRegistry, migrate_v1_to_v2, recover_v1, sha256_anchor,
                        validate_contract)
from .core import canonical_rat, obj_to_rat
from .core.intervals import Interval
from .engines.dispatch import compile_dispatch_package, load_bench_capability
from .engines.protocols import electrochem_cell, reactor_thermal, synthesis_xdl
from .engines.wetlab import (falsify_wetlab_observations, ingest_wetlab_return_bundle,
                             rank_wetlab_designs, validate_wetlab_return_bundle)

__version__ = "2.0.0"
compile_electrochem_protocol = electrochem_cell.compile_protocol
compile_fixed_bed_protocol = reactor_thermal.compile_fixed_bed_protocol

__all__ = [
    "__version__", "Interval", "canonical_rat", "obj_to_rat",
    "SchemaRegistry", "validate_contract", "migrate_v1_to_v2", "recover_v1", "sha256_anchor",
    "AssumptionLedger", "ChemlibCatalog", "reconcile_system_ref_with_protocol", "canonical_pair_id",
    "emit_assumption_ledger", "read_assumption_ledger", "emit_discovery_feedback", "read_discovery_feedback",
    "electrochem_cell", "reactor_thermal", "synthesis_xdl",
    "compile_electrochem_protocol", "compile_fixed_bed_protocol",
    "load_bench_capability", "compile_dispatch_package",
    "validate_wetlab_return_bundle", "ingest_wetlab_return_bundle",
    "falsify_wetlab_observations", "rank_wetlab_designs",
]
