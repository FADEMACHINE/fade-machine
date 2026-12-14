# TEMPORARY on analysis branch only: runs the read-only record analysis.
import runpy, os
runpy.run_path(os.path.join(os.path.dirname(__file__), "record_analysis.py"), run_name="__main__")
