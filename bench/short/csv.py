# name,number lines -> sum, mean, largest, names by number
rows=[]
for line in open("people.csv",encoding="utf8"):
    who,_,n=line.rstrip("\n").partition(",")
    try: n=int(n)
    except ValueError: continue
    if who: rows.append((n,who))
rows.sort(key=lambda r:r[0])
numbers=[n for n,_ in rows]
with open("report_py.txt","w",encoding="utf8",newline="\n") as f:
    f.write(f"sum {sum(numbers)}\nmean {sum(numbers)//len(rows)}\nlargest {max(numbers)}\n")
    for _,who in rows: f.write(who+"\n")
print(len(rows),"good")
