#script (python)
import constraint_handler

def main(ctrl):
    ctrl.configuration.solve.enum_mode = "cautious"
    constraint_handler.add_to_control(ctrl)
    ctrl.ground()
    ctrl.solve()
#end.
