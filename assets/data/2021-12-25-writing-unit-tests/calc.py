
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
