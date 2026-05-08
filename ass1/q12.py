class AtomicList:
    def __init__(self, values):
        self.values = values

    def apply(self, func):
        try:
            result = func(self.values)
            return result
        except Exception as e:
            raise Exception(f"Function application failed: {str(e)}")

atomic_list = AtomicList([1, 2, 3, 4])
result = atomic_list.apply(lambda x: sum(x))
print(result)

try:
    result = atomic_list.apply(lambda x: x[5])
except Exception as e:
    print(e)
