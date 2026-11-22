import inspect
import robosuite as suite
from robosuite.environments.manipulation.two_arm_handover import TwoArmHandover

print(inspect.getsource(TwoArmHandover._hammer_angle.fget))
