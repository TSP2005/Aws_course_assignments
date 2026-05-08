l=[1,1,3,2,3,2,3,2,2]
dict={}
for i in l:
    if i in dict.keys():
        dict[i]+=1
    else:
        dict[i]=1
print(dict)