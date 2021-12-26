---
layout: post
title: Managing multiple python environments
categories: []
tags: []
description: Managing multiple python environments using pyenv
published: true
fullview: false
comments: true
author: Yong Jian
image: /assets/images/communication-4871207.jpg
---


One of the more annoying issues to deal with when juggling several projects is the need to deal with version dependencies. This is a huge issue because the more distinct packages you deal with, the more tangled the dependencies become. And this grows and coalesces into a Gordian knot-esque situation, until you finally wreck your python installation and potentially your OS along with it.

Which, obviously, is not a great situation.

This is where environment management tools like `pyenv` come in, and this post will serve as a cheat sheet for using `pyenv` to manage multiple environments

### Using `pyenv`

First, we see what python version we're currently using, and where it is located in our system


```bash
!python -V
```

```
> Python 3.8.5
```

Having determined what version of python we are working with, we next want to know what other installations are available as options.


```bash
!pyenv install --list | grep "3.9"
```
```
> 3.9.0
> 3.9-dev
> 3.9.1
> 3.9.2
> 3.9.3
> 3.9.4
> 3.9.5
> miniconda-3.9.1
> miniconda3-3.9.1
> miniconda3-3.9-4.9.2
```

Let's try installing the latest 2 versions, Python 3.9.4 and 3.9.5


```bash
!pyenv install 3.9.4 --f
!pyenv install 3.9.5 --f
```
```
> python-build: use openssl@1.1 from homebrew
> python-build: use readline from homebrew
> Downloading Python-3.9.4.tar.xz...
> -> https://www.python.org/ftp/python/3.9.4/Python-3.9.4.tar.xz
> Installing Python-3.9.4...
> python-build: use readline from homebrew
> python-build: use zlib from xcode sdk
> Installed Python-3.9.4 to /Users/yongjian.tek/.pyenv/versions/3.9.4
> 
> python-build: use openssl@1.1 from homebrew
> python-build: use readline from homebrew
> Installing Python-3.9.5...
> python-build: use readline from homebrew
> python-build: use zlib from xcode sdk
> Installed Python-3.9.5 to /Users/yongjian.tek/.pyenv/versions/3.9.5
``` 

```python
# !ls ~/.pyenv/versions/
!pyenv versions
```
```
> system
> * 3.8.5 (set by /Users/yongjian.tek/Desktop/.python-version)
> 3.9.4
> 3.9.5
```

As with installation, removing versions is also trivial. There are 2 ways of doing this, though using the `pyenv uninstall` approach will almost certainly save you the grief of removing something accidentally.

```bash
# !rm -rf ~/.pyenv/versions/3.9.4
!pyenv uninstall 3.9.4
```

You can set the global default for Python using pyenv. In most cases, you will want to use the latest version anyway, so you can set this as the default. 

Beyond this default, `pyenv` also allows you to specify if you wish to use a specific version of python locally, or simply for a specific shell session


```bash
!pyenv global 3.9.5
# !pyenv local 3.9.5
# !pyenv shell 3.9.5
```

### Set up virtual environments with `pyenv` and `virtualenv`

Of course, the strength of pyenv goes beyond being able to download multiple versions of python. It is the ability to create isolated instances of Python that is insulated from all other instances, or a **virtual environment**. This is going to be very helpful when working with multiple repos, because you can simply create an environment within the repo and activate/deactivate it as needed, without inteference from any other installation you may have!

Notice how, although the default global python version is 3.9.5, we are able to create a 3.8.5 specific environment in just 1 line!


```bash
!pyenv versions
```
```
> system
> 3.8.5
> 3.9.4
> * 3.9.5 (set by /Users/yongjian.tek/Desktop/yjtek.github.io/_jupyter/.python-version)
```


```bash
!pyenv virtualenv 3.8.5 some_older_project
```

```
> Looking in links: /var/folders/14/t3c5f7js5zg7c3c7fh9lbgmm0000gr/T/tmpj1joryw0
> Requirement already satisfied: setuptools in /Users/yongjian.tek/.pyenv/versions/3.8.5/envs/some_older_project/lib/python3.8/site-packages (47.1.0)
> Requirement already satisfied: pip in /Users/yongjian.tek/.pyenv/versions/3.8.5/envs/some_older_project/lib/python3.8/site-packages (20.1.1)
```


```bash
!pyenv versions
```

```
> system
> 3.8.5
> 3.8.5/envs/some_older_project
> 3.9.4
> * 3.9.5 (set by /Users/yongjian.tek/Desktop/yjtek.github.io/_jupyter/.python-version)
> some_older_project
```

Activating the new environment is trivial, and you can then do the usual `pip install` commands without fear of messing up external dependencies!


```bash
!pyenv activate some_older_project
!pyenv deactivate
```

### Conclusion

This was a relatively short post after a long hiatus, but this hope this will be helpful to anyone who has run into the same issues as I have juggling multiple environments and dependencies! 

*Reference: [realpython article](https://realpython.com/intro-to-pyenv/#virtual-environments-and-pyenv)*
