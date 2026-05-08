def re(l):
    s=set()
    for i in l:
        if i in s:
            return i
        else:
            s.add(i)
l=input("Enter the array:")
l=list(map(int,l.split(" ")))
print(re(l))