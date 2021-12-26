---
layout: post
title: Basic unit testing
categories: []
tags: []
description: Basics of unit testing with unittest
published: true
fullview: false
comments: true
author: Yong Jian
image: /assets/images/communication-4871207.jpg
---


While production ML bears a close resemblance to the issues faced in traditional software engineering, there are 2 additional variables when dealing with ML systems; 1) your data, and 2) your model. Not only does your software layer need to work, you also need to deal with external variability from the domain where you deploy your model.

A major part of making ML reliable is simply to incorporate unit tests as part of your production pipeline, so as to ensure edge cases do not derail the model. In this post, I will describe a basic unit testing process using python's built in `unittest` which helped me understand the testing process a little better.

### Using `unittest` to test functions

Let's first look at the basics of testing the behaviour of individual functions. In the cell below, we first write a file `calc.py` containing the 4 basic arithmetic functions. 


```python
%%writefile ../assets/data/2021-12-15-writing-unit-tests/calc.py

def add(x,y):
  '''Add two numbers'''
  return(x+y)

def subtract(x,y):
  '''Subtract y from x'''
  return(x-y)

def multiply(x,y):
  '''Multiply x and y'''
  return(x*y)

def divide(x,y):
  '''Divide x by y'''
  if y == 0:
    raise ValueError('Cannot divide by 0')
  return(x/y)
```
```
> Overwriting ../assets/data/2021-12-15-writing-unit-tests/calc.py
```

We want to write a .py script that can be used to test each of these functions; and this is included below. We use the `unittest` module to help us with our testing.

Let's break down the noteworthy points of the script:

- To write a testing script, we subclass the `unittest.TestCase` class
- Note that each testing method in your testing class **must** have the `test_` prefix, or it will not be regarded as a test
- unittest has multiple assert statements built in, and an easy cheat sheet can be found [here](https://kapeli.com/cheat_sheets/Python_unittest_Assertions.docset/Contents/Resources/Documents/index)


```python
%%writefile ../assets/data/2021-12-15-writing-unit-tests/test_calc.py
import unittest
import calc

class test_calc(unittest.TestCase):
  
  def test_add(self):
    self.assertEqual(calc.add(10, 5), 15)
    self.assertEqual(calc.add(-5, 3), -2)
    self.assertEqual(calc.add(-5, -5), -10)

  def test_subtract(self):
    self.assertEqual(calc.subtract(5, 3), 2)
    self.assertEqual(calc.subtract(5, -3), 8)
    self.assertEqual(calc.subtract(-5, -3), -2)

  def test_multiply(self):
    self.assertEqual(calc.multiply(5, 3), 15)
    self.assertEqual(calc.multiply(5, -3), -15)
    self.assertEqual(calc.multiply(-5, -3), 15)

  def test_divide(self):
    self.assertEqual(calc.divide(9, 3), 3)
    self.assertEqual(calc.divide(9, -3), -3)
    self.assertEqual(calc.divide(-9, -3), 3)

    self.assertEqual(calc.divide(10, 3), 10/3)

    self.assertRaises(ValueError, calc.divide, 9, 0)

if __name__ == '__main__':
    unittest.main()
```
```
> Writing ../assets/data/2021-12-15-writing-unit-tests/test_calc.py
```


```python
!python ../assets/data/2021-12-15-writing-unit-tests/test_calc.py
```
```
> ....
> ----------------------------------------------------------------------
> Ran 4 tests in 0.000s
> 
> OK
```

### Conclusion

This was a super basic example of how unit testing in python works for current reference. I'll follow up with another post specific to testing ML models as soon as I rustle up the time.

*Reference: [Python Unit Testing Github](https://github.com/CoreyMSchafer/code_snippets/tree/master/Python-Unit-Testing)*
