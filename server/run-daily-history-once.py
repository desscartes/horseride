"""One-off recovery runner: runs the daily engine's main() without taking the OS lock held by a hung instance.

Publication stays idempotent through publication.json and the shared Instagram agent lock.
"""
import importlib.util, sys, pathlib

path = pathlib.Path('D:/Apps/HorseRide/server/daily-history-engine.py')
spec = importlib.util.spec_from_file_location('daily_history_engine_once', path)
module = importlib.util.module_from_spec(spec)
sys.argv = [str(path)] + sys.argv[1:]
spec.loader.exec_module(module)
try:
    module.main()
except Exception as error:
    module.state('failed', error=type(error).__name__ + ': ' + str(error))
    raise
