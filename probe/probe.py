
import subprocess,json,urllib.request
r=urllib.request.Request("https://www.idahoednews.org/feed/",headers={"User-Agent":"Mozilla/5.0"})
b=urllib.request.urlopen(r).read(); print("  EDN",b[:200],b.split(b"\n")[26][:200] if b.count(b"\n")>26 else "")
subprocess.run(["python3","tools/fetch_feeds.py"])
d=json.load(open("sources/today.json")); print("## ",d["feed_status"])
for i in d["items"]:
    if i["section"]=="idaho": print("  ",i["published"],i["source"],"|",i["has_text"],"|",i.get("text_status"),"|",i["title"][:80],"|",i["url"][:60])
import collections; print("## ",collections.Counter(i["section"] for i in d["items"] if i["has_text"]))
for a in json.load(open("sources/articles/idaho.json")): print("  TEXT",a["source"],len(a["text"]),a["title"][:70])
