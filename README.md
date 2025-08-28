# Unit Testing
Using python's built in unittest. Preferred Object oriented form

# Structure
```text
ROOT/tests/conftest.py  # Global configuration, helper functions, fixtures, etc
ROOT/tests/test_{YOUR_AREA}.py
```

## Example

```python
import unittest
# Valid but not encouraged. 
def test_my_thang():
    _par = None
    assert len([]) == 0

def test_for_raises():
    with unittest.assertRaises(KeyError | ValueError):
        execute_method_that_raises_error()
        #  if unittest reaches here, the test fails otherwise it passes
        
```
```python
import unittest

# Instead, use classes (Either unittest.TestCase or unittest.TestSuite)
# A TestSuite is a collection of test cases related to similar functionality but still self contained

class MyTest(unittest.TestCase):

    def setUp(self):
        """ Before each tests, this function will be executed. Perform instantiation of lists and global data """
        self.my_obj = Obj()  # self.my_obj will be set anew before each test
    
    def tearDown(self):
        """ Revert the setUp persistent changes (such as in memory or remote test DBs transactions)"""
        self.my_persistance_database.clear()
        
    def test_method(self):
        # self.setUp() will automatically populate our self instance
        self.my_obj.do_thang()
        # self.tearDown executed automatically before returning

    @unittest.expectedFailure
    def test_for_raises_printing_failure(self):
        # The error trace is printed
        execute_method_that_raises_error()

    def test_for_raises_silent(self):
        with unittest.assertRaises(PackingError):
            execute_method_that_raises_error()
            # The trace will be hidden in this case. 
```

