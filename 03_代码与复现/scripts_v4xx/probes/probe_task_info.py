import inspect
import robosuite as suite
from robosuite.environments.manipulation.manipulation_env import ManipulationEnv

print(inspect.getsource(ManipulationEnv._check_grasp))
