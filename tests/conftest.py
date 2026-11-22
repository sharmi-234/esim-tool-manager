"""Keep test runs away from the user's real log and config files."""
import os
import tempfile

os.environ["ESIM_TOOL_MANAGER_HOME"] = tempfile.mkdtemp(prefix="esim_tm_tests_")
