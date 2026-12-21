import re,json,time,collections
src=open('tools/fetch_feeds.py').read(); exec(src[:src.index('# archive URLs')].replace('Path(__file__)','Path("tools/x")'))
G="https://news.google.com/rss/search?q=%s+when:2d&hl=en-US&gl=US&ceid=US:en"
C={
'BoiseDev':'https://boisedev.com/feed/','Idaho Ed News':'https://www.idahoednews.org/feed/','East Idaho News':'https://www.eastidahonews.com/feed/',
'Idaho Business Review':'https://idahobusinessreview.com/feed/','Idaho Dispatch':'https://idahodispatch.com/feed/','Idaho Reports':'https://blog.idahoreports.idahoptv.org/feed/',
'CBS2':'https://idahonews.com/news/local.rss','CBS2b':'https://idahonews.com/feed','KTVB':'https://www.ktvb.com/feeds/syndication/rss/news/local','KTVB idaho':'https://www.ktvb.com/feeds/syndication/rss/news/local/idaho',
'KIVI':'https://www.kivitv.com/index.rss','KIVI local':'https://www.kivitv.com/news/local-news.rss','KIVI b':'https://www.kivitv.com/news.rss',
'BSPR':'https://www.boisestatepublicradio.org/index.rss','BSPR news':'https://www.boisestatepublicradio.org/news.rss','BSPR pol':'https://www.boisestatepublicradio.org/politics-government.rss','BSPR env':'https://www.boisestatepublicradio.org/environment.rss',
'Capital Sun':'https://idahocapitalsun.com/feed/','Statesman':'https://www.idahostatesman.com/news/local/?widgetName=rssfeed&widgetContentId=712015&getXmlFeed=true',
'Boise State News':'https://www.boisestate.edu/news/feed/','Spokesman Idaho':'https://www.spokesman.com/feeds/stories/','Idaho Mountain Express':'https://www.mtexpress.com/search/?f=rss&t=article&c=news&l=25&s=start_time&sd=desc',
'Idaho State Journal':'https://www.idahostatejournal.com/search/?f=rss&t=article&c=news&l=25&s=start_time&sd=desc','KMVT':'https://www.kmvt.com/arc/outboundfeeds/rss/?outputType=xml','Idaho Freedom of info':'https://www.boisestatepublicradio.org/tags/idaho.rss',
'Idaho Fish and Game':'https://idfg.idaho.gov/rss.xml','City of Boise':'https://www.cityofboise.org/news/feed/','Boise Weekly':'https://www.idahopress.com/boiseweekly/search/?f=rss&t=article&l=25',
'G Statesman':G%'site:idahostatesman.com','G Idaho Press':G%'site:idahopress.com','G BSPR':G%'site:boisestatepublicradio.org','G KTVB':G%'site:ktvb.com','G CBS2':G%'site:idahonews.com','G BoiseDev':G%'site:boisedev.com','G Boise':G%'Boise+Idaho','G Meridian Nampa':G%'(Nampa+OR+Meridian+OR+Caldwell)+Idaho'}
for n,u in C.items():
    try: root_=ET.fromstring(http(u,timeout=20).read().lstrip())
    except Exception as e: print(f'## {n}: FAIL {type(e).__name__} {getattr(e,"code","")}',flush=True); continue
    its=[];tot=0
    for it in [e for e in root_.iter() if e.tag.split('}')[-1] in('item','entry')]:
        tot+=1
        le=tag(it,'link'); link=((le.text or le.get('href') or '') if le is not None else '').strip(); de=tag(it,'pubDate','published','updated')
        try:
            d=parsedate_to_datetime(de.text) if ',' in de.text else datetime.fromisoformat(de.text.replace('Z','+00:00'))
            if d.tzinfo is None: d=d.replace(tzinfo=timezone.utc)
        except Exception: continue
        if d>=cutoff: its.append((d,clean(tag(it,'title').text,120),link))
    its.sort(reverse=True); kw=sum(any(k in t.lower() for k in KEYWORDS) for _,t,_ in its)
    print(f'## {n}: {tot} items, {len(its)} recent, {kw} with keyword',flush=True)
    for d,t,l in its[:5]:
        if 'news.google.com' in l: l=resolve_google(l) or ''; time.sleep(.6)
        x,s=get_text(l) if l else (None,'google link not resolved')
        print('  ',d.strftime('%d %H:%M'),s,len(x or ''),'|',t[:80],'|',urllib.parse.urlsplit(l).netloc,flush=True); time.sleep(.4)
