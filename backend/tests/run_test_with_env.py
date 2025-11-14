"""
Wrapper to run tests with environment variables set.
This avoids pydantic-settings validation errors during import.
"""
import os
import sys
from pathlib import Path

# Set environment variables BEFORE any app imports
os.environ['DATABASE_URL'] = 'postgresql://postgres:Welcome2ppms1@localhost:5432/credentialmate'
os.environ['SECRET_KEY'] = 'dev-secret-key-for-testing-min-32-chars-required-here'

# Now run the actual test
if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python run_test_with_env.py <test_script.py>")
        sys.exit(1)

    test_script = sys.argv[1]

    # Set up path (same as test scripts do)
    sys.path.insert(0, str(Path(__file__).parent.parent))

    # Execute the test script in the current environment
    with open(test_script, 'r', encoding='utf-8') as f:
        code = compile(f.read(), test_script, 'exec')
        # Provide proper globals with __file__ set to the test script path
        globals_dict = {
            '__file__': str(Path(__file__).parent / test_script),
            '__name__': '__main__',
            '__builtins__': __builtins__
        }
        exec(code, globals_dict)
