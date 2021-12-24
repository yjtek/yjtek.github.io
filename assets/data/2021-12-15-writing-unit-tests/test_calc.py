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
