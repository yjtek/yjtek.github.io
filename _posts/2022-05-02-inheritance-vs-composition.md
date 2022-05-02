---
layout: post
title: Composition, Inheritance, and Code Design
categories: []
tags: []
description: Difference between Composition and Inheritance in OOP
published: true
fullview: false
comments: true
author: Yong Jian
image: /assets/images/communication-4871207.jpg
---

*Adapted from https://realpython.com/inheritance-composition-python/*

Just past the 1 year mark, I am starting to run into problems with the software design decisions I've made. When looking through old code, a lot of the stuff I've written is very poorly designed, making things either (i) not understandable, and/or (ii) not reusable, which heavily hampers productivity. This is particularly significant for me, because many things in day to day DS work is repeated, and abstracting this away (or at least making it easier to reuse components) would make iterations significantly easier and faster. 

It is in this spirit that I am writing this post on software design, comparing composition and inheritance in OOP.

## Composition and Inheritance: Semantic Intuition

"Best practise" in software engineering is basically trying to cut your code into the most convenient possible shapes to facilitate re-use. For re-use to be possible, code must be (i) as modular as possible, so simple changes don't cause catastraphic cascades, and (ii) as understandable as possible, so people will actually know how to re-use components. Though this is fairly simple for small applications (turn blocks of code into functions, group related functions into classes), it starts to get VERY complicated once your code base gets large, and you have to manage relationships between classes. 

Let's discuss the intuition behind the two concepts before we dive into any practical code. Suppose you have 2 classes, X and Y. These can relate to each other in 2 ways; either X is a Y (i.e. a dog is an animal), or X has a Y (i.e. a dog has 4 legs). For an `is a` relationship, we rely on inheritance; for a `has a` relationship, we use composition.

Right off the bat, notice that the semantic meaning of `is a` implies a much stronger relationship than `has a`. If X is a Y, it means that all attributes and methods that Y may have must apply to X. For example, if a dog is an animal, and all animals have 4 legs and can eat leaves, then a dog MUST have 4 legs (unless overwritten), and must be able to eat leaves (unless overwritten). 

## Inheritance creates unnecessary coupling

This tight semantic link between 2 concepts creates problems if used without due consideration. Let's suppose there are 2 classes; `square` and `rectangle`. At first glance, it may seem obvious that a `square` is simply a special case of `rectangle` where the sides are equal


```python
class Rectangle:
  def __init__(self, length, breadth):
    self.length=length
    self.breadth=breadth
  
  def area(self):
    return self.length * self.breadth

class Square(Rectangle):
  def __init__(self, length):
    super().__init__(length = length, breadth = length)
  
print(f'Square Area: {Square(5).area()}, Rectangle Area: {Rectangle(5, 5).area()}')
```

    Square Area: 25, Rectangle Area: 25


What happens when we want to extend the functionality of rectangle to support resizing? Notice that the property of square (that all sides must be equal) is not respected in the implementation! Of course, you can simply override the method in `Square` (as shown in the commented code below). The point, however, is that the tight coupling of the classes through inheritance may not actually be the best design! This was easy to catch given the simplicity of the example; but in much larger code bases, it might not be so obvious that the issue arises because square must have equal sides!!


```python
class Rectangle:
  def __init__(self, length, breadth):
    self.length=length
    self.breadth=breadth
  
  def area(self):
    return self.length * self.breadth

  def resize(self, new_length, new_breadth):
    self.length = new_length
    self.breadth = new_breadth
    return self

class Square(Rectangle):
  def __init__(self, length):
    super().__init__(length = length, breadth = length)

  # def resize(self, new_length, new_breadth):
  #   if new_length != new_breadth:
  #     raise ValueError('Square cannot have different side lengths')
  #   else:
  #     self.length = new_length
  #     self.breadth = new_breadth
    
  #   return self
    
rect = Rectangle(5,3)
print(f'Area of Rectangle with sides (5,3): {rect.area()}')

adj_rect = rect.resize(4,2)
print(f'Area of Rectangle resized to sides (4,2): {adj_rect.area()}')

square = Square(5)
print(f'Area of Square with side 5: {square.area()}')

adj_square = square.resize(4,4)
print(f'Area of Square resized to sides (4,2): {adj_square.area()}')
```

    Area of Rectangle with sides (5,3): 15
    Area of Rectangle resized to sides (4,2): 8
    Area of Square with side 5: 25
    Area of Square resized to sides (4,2): 16


Let's reimplement this using composition instead of inheritance. Instead of having classes `Rectangle` and `Square` with one inheriting from the other, we'll refactor the code base into orthogonal components; `Area`, `Resize`, `Rectangle`, and `Square`.

Notice how we can specify the inheritance more precisely. Both Rectangle and Square will inherit from the Area class because they both share the area attribute. But with the resize, we let Square inherit from `ResizeEqual` instead of `Resize`, while exposing the same method name


```python
class Area:
  def area(self):
    return self.length * self.breadth

class Resize:
  def resize(self, length, breadth):
    self.length=length
    self.breadth=breadth
    return self

class ResizeEqual:
  def resize(self, length):
    self.length=length
    self.breadth=length
    return self

class Rectangle(Area, Resize):
  def __init__(self, length, breadth):
    self.length=length
    self.breadth=breadth

class Square(Area, ResizeEqual):
  def __init__(self, length):
    self.length=length
    self.breadth=length

rect = Rectangle(5,3)
print(f'Area of Rectangle with sides (5,3): {rect.area()}')

adj_rect = rect.resize(4,2)
print(f'Area of Rectangle resized to sides (4,2): {adj_rect.area()}')

square = Square(5)
print(f'Area of Square with side 5: {square.area()}')

adj_square = square.resize(4)
print(f'Area of Square resized to sides (4): {adj_square.area()}')
```

    Area of Rectangle with sides (5,3): 15
    Area of Rectangle resized to sides (4,2): 8
    Area of Square with side 5: 25
    Area of Square resized to sides (4): 16


## Inheritance causes class explosion

Extending the example, let's say we now want to add another method to the 2 classes that prints its colour. For this example, let's assume that all `Rectangles` are red, and all squares are `Blue`. In such a case, you can simply inherit RedRectangle from the Rectangle class, and BlueSquare from the Square class.

However, imagine what happens when the world changes, and now green, black, orange rectangles become viable. You now need to create a new class for each colour! Now imagine you need to crossJoin colour by shape. You can see how this quickly becomes unmanageable.


```python
class Rectangle:
  def __init__(self, length, breadth):
    self.length=length
    self.breadth=breadth
  
  def area(self):
    return self.length * self.breadth

class Square(Rectangle):
  def __init__(self, length):
    super().__init__(length = length, breadth = length)
  
print(f'Square Area: {Square(5).area()}, Rectangle Area: {Rectangle(5, 5).area()}')

class RedRectangle(Rectangle):
  def print_colour(self):
    print('Object is red rectangle')

class BlueSquare(Square):
  def print_colour(self):
    print('Object is blue square')

## Combinatorially impossible
# class BlueRectangle(Rectangle):
#   def print_colour(self):
#     print('Object is blue rectangle')

```

    Square Area: 25, Rectangle Area: 25


## Conclusion 

This was a brief introduction to some interesting ideas to consider when designing a codebase. The TL;DR for this post is basically to avoid coupling classes that have no reason to be coupled, else you will have to pay the price down the line.
