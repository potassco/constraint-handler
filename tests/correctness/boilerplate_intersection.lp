#script (python)
import constraint_handler
from constraint_handler.reasoning_modes.reasoning_modes_propagator import ReasoningMode

def main(ctrl):
    constraint_handler.add_to_control(ctrl, reasoning_mode=ReasoningMode.INTERSECTION)
    ctrl.ground()
    ctrl.solve()
#end.
