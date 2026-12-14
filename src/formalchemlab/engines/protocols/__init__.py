"""Dataset-independent verification engines."""

import formalchemlab.engines.protocols.chemsop_ir as chemsop_ir
import formalchemlab.engines.protocols.reactor_thermal as reactor_thermal
import formalchemlab.engines.protocols.rulebase as rulebase
import formalchemlab.engines.protocols.synthesis_xdl as synthesis_xdl
import formalchemlab.engines.protocols.electrochem_cell as electrochem_cell
import formalchemlab.engines.protocols.lean_emitter as lean_emitter

__all__ = ['chemsop_ir', 'reactor_thermal', 'rulebase', 'synthesis_xdl', 'electrochem_cell', 'lean_emitter']


def compile_protocol(primitive_pack, *args, **kwargs):
    """Dispatch to a built-in pack or a caller-supplied compiler."""
    packs = {"synthesis_xdl": synthesis_xdl, "reactor_thermal": reactor_thermal,
             "electrochem_cell": electrochem_cell}
    if isinstance(primitive_pack, str):
        if primitive_pack not in packs:
            raise ValueError("unknown protocol primitive pack")
        primitive_pack = packs[primitive_pack]
    return primitive_pack.compile_protocol(*args, **kwargs)


__all__.append("compile_protocol")
