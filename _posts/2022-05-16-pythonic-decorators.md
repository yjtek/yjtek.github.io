---
layout: post
title: Basic Decorator Usage in Python
categories: []
tags: []
description: 
published: true
fullview: false
comments: true
author: Yong Jian
image: /assets/images/communication-4871207.jpg
---


Was in the process of refactoring some old code, and I noticed a bunch of repetitive code blocks I previously wrote that were pretty shabbily written. Some additional Googling has threw up an elegant solution; making use of Python built in decorators for neater code. 

# Introduction

This post will discuss 3 pretty common magic methods in Python; (i) `@staticmethod`, (ii) `@classmethod`, and (iii) `@property`. 

`@staticmethod` and `@classmethod` are pretty straightforward, so I'll discuss them in the same section. At the same time, I will discuss the `@property` method in a little more depth.

# @classmethod / @staticmethod

In this section, I will provide an example of when we should use a `@classmethod` vs a `@staticmethod`.

As the name aptly shows, a `@classmethod` is a a method that takes in the class itself as the first argument. This is unlike a static method, which can be called without the instantiation of a class. Let's refer to the example below:


```python
class Handphone:
    def __init__(self, brand, number):
        self.brand = brand
        self.number = number

    @staticmethod
    def get_emergency_number():
        return '911'
    
    @classmethod
    def make_iphone(cls, number):
        iphone = cls('Apple', number)
        return iphone
```

From the basic example above, we see that a `@staticmethod` can be called without instantiating a class! Notice how the `get_emergency_number()` method is still accessible, though `Handphone` class is not assigned to any object!


```python
Handphone.get_emergency_number()
```




    '911'



A `@classmethod` indicates a method that should be called from the main class. A typical use is to apply `@classmethod`s as a kind of factory to produce specific instances of the class in question. In this case, we have implemented a basic `make_iphone()` method as a class method, which creates an instance of `Handphone` with `brand` attribute as "Apple", and takes in a phone number from the user as a input.

This is a convenience tool for creating a specific class instance, and has access to all other methods defined in the class.


```python
iphone_object = Handphone.make_iphone(123456789)
print(iphone_object.get_emergency_number())
```

    911


Note that access to the `@classmethod` is not restricted to the main class. In the example below, I can just as easily call `make_iphone` from the class instance to create a new object!


```python
iphone_from_iphone_object = iphone_object.make_iphone(234567890)
print(iphone_from_iphone_object.get_emergency_number())
print(iphone_from_iphone_object.brand)
print(iphone_from_iphone_object.number)
```

    911
    Apple
    234567890


# @property

## Basic Implementation

The `@property` decorator is a little more complex, but has many more potential uses. Let's first understand what the `@property` decorator does.

Any defined classes will come with attributes. In the example we've used so far, a `Handphone` class comes with `brand` and `number` attributes.


```python
class Handphone:
    def __init__(self, brand, number):
        self.brand = brand
        self.number = number
```

You can imagine, however, that there may be instances where the attributes passed by the user may be erroneous, or may require further manipulation before being used. For example, what happens when people pass in a number as a string instead of an integer? What happens when the brand is not specified? What happens if we wish to store the inputs in a particular format? 

The `@property` decorator enables these manipulations/checks in a Pythonic way by allowing us to specify 3 methods; a `setter`, a `getter`, and a `deleter` method. In the class object below, a basic implementation using the `@property` decorator is shown. I have commented lines where the implementation differs from the original approach.


```python
class Handphone:
    def __init__(self, brand, number):
        self.brand = brand
        self._number = number #1. Change assignment of number parameter into a hidden attribute `_number`

    @property
    def number(self):
        print('Getting number attribute...')
        return self._number #2. Define a getter method for the number attribute that returns the attribute value when it is called

    @number.setter
    def number(self, number):
        print('Setting number attribute...')
        self._number = number #3. Define a way for the attribute to be set
    
    @number.deleter
    def number(self):
        print('Deleting number attribute...')
        del self._number #3. Define a way for the attribute to be removed
```


```python
## Instantiate object
phone = Handphone('xiaomi', 12345678)
```


```python
## Get number value
phone.number
```

    Getting number attribute...





    12345678




```python
## Set number value
phone.number = 234567890
phone.number
```

    Setting number attribute...
    Getting number attribute...





    234567890




```python
## Delete number value
del phone.number
```

    Deleting number attribute...


Even though this was a fairly basic implementation, there are some fairly interesting things to note here:

1. Though the attribute value is provided by the user at the point of the object's instantiation, the `setter` and `getter` functions are not actually called until there is an explicit call to the attribute! This might be a time saver, especially if you intend to do some heavy manipulation prior to using the attribute, BUT it also means that the attribute is computed every time it is called. You might want to manage this trade off in your development work.

2. By writing the attribute inputs this way, you add an additional layer of abstraction between the end user and your manipulation. Notice how the all manipulations will be done on the hidden attribute `_number` instead of the user input `number`. 

## Uses of the `@property` decorator

### 1. Additional manipulation before setting/getting/deleting

The most obvious use is the ability to add stuff into the `setter`/`getter`/`deleter` methods of every attribute. This is immediately obvious in the implementation of `number.getter`, where a basic print statement can be added before the value's retrieval/assignment


```python
class Handphone:
    def __init__(self, brand, number):
        self.brand = brand
        self._number = number 

    @property
    def number(self):
        print('Getting number attribute...') ## Adding a print statement in the getter function
        return self._number 
    
    ...
```

### 2. Validating Inputs

Another common use (aside from manipulation), is to perform validation prior to setting values. In the `Handphone` class defined, notice how the `number` attribute can have any value assigned to it by the user. However, let's suppose we want to make sure that the number provided is actually a number (and not some nonsensical input) before we assign the class. This can easily be done in a `try...except...` code block!


```python
class Handphone:
    def __init__(self, brand, number):
        self.brand = brand
        self._number = number 

    @property
    def number(self):
        print('Getting number attribute...') ## Adding a print statement in the getter function
        return self._number 
    
    @number.setter
    def number(self, number):
        print('Setting number attribute...')
        try: 
            int_num = int(number)
            self._number = int_num
            print('Number validated!')
        except:
            raise ValueError("Phone number provided must be a number")
    
    ...

```

### 3. Lazy evaluation of computed attributes

As mentioned in the previous section, `@property` attributes are not computed until they are explicitly called. If a `@property` is (i) exepensive to compute, and (ii) not used often, it might make sense to declare it as a `@property` to save on computation at the point of object instantiation. Note that there is a pretty big downside to this, because it also means that the computation must take place EVERY TIME the property is called. So there is a trade off in this use case.

In the example shown below, instantiating a class instance takes only a fraction of a second, but accessing the attribute takes 5 seconds (due to the `sleep()` in the getter class)


```python
import time
import datetime
class Handphone:
    def __init__(self, brand, number):
        self.brand = brand
        self._number = number 

    @property
    def number(self):
        print('Getting number attribute...') 
        time.sleep(5) #simulate some expensive computation
        return self._number 
    ...

t1 = datetime.datetime.now()
hp = Handphone('xiaomi', 12345)
print(f'Time taken to instantiate class: {datetime.datetime.now() - t1}')

t1 = datetime.datetime.now()
hp.number
print(f'Time taken to call number attribute: {datetime.datetime.now() - t1}')
```

    Time taken to instantiate class: 0:00:00.000085
    Getting number attribute...
    Time taken to call number attribute: 0:00:05.002206


### 4. Creating read-only/write-only attributes

By not creating a setter/getter class, we can restrict user access to specific attributes! This is particularly powerful when we know that some attributes should remain hidden. In the example below, we show that when we set a getter class without a corresponding setter, we are only able to retrieve a value, but cannot reassign the value


```python
import time
import datetime
class Handphone:
    def __init__(self, brand, number):
        self.brand = brand
        self._number = number 

    @property
    def number(self): ##Only a getter class defined
        print('Getting number attribute...') 
        return self._number 
    
    ...
```


```python
## Can get the attribute...
hp = Handphone('xiaomi', 12345)
hp.number
```

    Getting number attribute...





    12345




```python
## ...but cannot set an attribute
hp.number = 23456
```


    ---------------------------------------------------------------------------

    AttributeError                            Traceback (most recent call last)

    /var/folders/sz/cgf6qmyj36bcgkz0rn5dphyw0000gr/T/ipykernel_18440/2291002149.py in <module>
          1 ## ...but cannot set an attribute
    ----> 2 hp.number = 23456
    

    AttributeError: can't set attribute


### 5. Backward compatible API classes

Let's suppose the telco of the country decides to arbitrarily do away with pre-defined phone numbers. Instead, it randomly generates a number based on some hash of phone brand and the previous phone number. <br><br> Without the arbitrary attribute setter method, we would be forced to change the API of the class to do away with `brand` and `number`, and fill in some `hashed_number` attribute instead, which will break the backward compatibility of the code. However, with this `@property` decorator, we can simply put the hashing function in the `setter` method. This keeps the attributes the same, which allows us to maintain backward compatibility with older code.


```python
## Without @property
class Handphone:
    def __init__(self, hashed_number):
        #self.brand = brand
        #self._number = number #1. Change assignment of number parameter into a hidden attribute `_number`
        self.hashed_number = hashed_number

    ...
```


```python
## With @property
class Handphone:
    def __init__(self, brand, number):
        self.brand = brand
        self._number = number #1. Change assignment of number parameter into a hidden attribute `_number`

    def _some_hash_fn(number):
        return number

    @property
    def number(self):
        print('Getting number attribute...')
        return self._number #2. Define a getter method for the number attribute that returns the attribute value when it is called

    @number.setter
    def number(self, number):
        print('Setting number attribute...')
        new_number = self.some_hash_fn(number)
        self._number = new_number #3. Define a way for the attribute to be set
    
    ...
```

# Conclusion

Decorators are an interesting set of tools to make your existing code a lot more Pythonic, simply by abstracting a lot of the coding away from the main class. While only 3 have been covered here, I hope this inspired some ideas for how your code could be made cleaner and more maintainable by incorporating this design mechanism.

*Adapted from [Lynn Kwong](https://betterprogramming.pub/how-to-use-the-magical-staticmethod-classmethod-and-property-decorators-in-python-e42dd74e51e7) and [realpython](https://realpython.com/python-property/#putting-pythons-property-into-action)*