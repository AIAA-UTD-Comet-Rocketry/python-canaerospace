# Features
* mjs513/CANaerospace Compatible API (WIP)
* Hardware-agnostic CAN (Standard and FD)
* Built-in support for redundant CAN bus (TODO)
* CANAS 1.7 DataTypes, packing, and unpacking
* Argument subscription (WIP)
* Argument Advertisement (WIP)
* Service polls (WIP)
* Built-in filter support
* Modular Identifier Directory support
* Driver (WIP)
* Support for virtual can (python-can), socket-can (python-can), MQTT (libraryName)
* Service Support (WIP)
* Message Types
* Transmission Intervals and message scheduling
* Support for units through Pint

## API Support Roadmap

## Argument subscription Roadmap

## Identifier Directory Roadmap

## Driver Roadmap

## ECU Roadmap

## Services Roadmap

1. [ ] IDS
2. [ ] NNS
3. [ ] DDS
4. [ ] DUS
5. [ ] SCS
6. [ ] TIS
7. [ ] FPS
8. [ ] STS
9. [ ] FSS
10. [ ] TCS
11. [ ] BSS
12. [ ] NIS
13. [ ] MIS
14. [ ] MCS
15. [ ] CSS
16. [ ] DIS
17. [ ] XSS
18. [ ] UDF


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

## Coverage
1. DataTypes:
2. Directory:
3. ECU:
4. Test Frame
5. Services
6. Transmission
7. Units
8. Virtual CANbus

## Development

## Linting
Pre-commit hooks for linting enabled. More info at https://pre-commit.com/
