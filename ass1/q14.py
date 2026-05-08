from functools import reduce
def multiply(x, y):
    return x * y
def product(l1):
    return reduce(multiply, l1)

l1=input("Enter 1st array:")
l1=list(map(int,l1.split(" ")))
print(product(l1))
