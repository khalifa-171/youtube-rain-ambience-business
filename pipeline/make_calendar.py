import csv,json,datetime as D
S=[ # cat, name, concept, title, secs, status
('A','S01','Mug and candle on a sill, city lights through wet glass','Rain on a Candlelit Window at Night 🌧️ Cozy Rain Sounds',15,'window'),
('B','S02','Mist crossing a pine lake, rings spreading on the water','Quiet Rain on a Misty Pine Lake 🌲 Soft Rain Sounds',15,'lake'),
('C','S03','Empty neon street, wet road doubling every sign','Neon Street After Midnight, Rain Falling 🌃',15,'city'),
('D','S04','A huge moon over black water, drops breaking its reflection','What If the Moon Sat Just Above the Rain? 🌕',15,'moon'),
('A','S05','Attic skylight, rain running down toward the viewer','Lying Under an Attic Skylight in Heavy Rain',45,''),
('C','S06','Tin-roofed night market stall, steam and one lamp, far thunder','Heavy Rain on a Tin Market Roof ⛈️ Distant Thunder',45,''),
('B','S07','Fern leaf close-up, single drops bending the tip','One Fern, Steady Rain 🌿 Close-Up',15,''),
('A','S08','Train window at dusk, countryside lights sliding past','Night Train in the Rain 🚆 Window Seat',15,''),
('D','S09','Lanterns floating on a flooded courtyard','Paper Lanterns on Rainwater 🏮',15,''),
('C','S10','Bus shelter, one flickering tube light, nobody coming','Last Bus Shelter, Pouring Rain',45,''),
('B','S11','Tent opening on a dark forest, rain on canvas','Rain on a Tent in the Forest 🏕️ Dry Inside',45,''),
('A','S12','Greenhouse at night, glass roof, hanging bulbs','Greenhouse at Night in the Rain 🌱',15,''),
('D','S13','Rain drops turning to light where they land','Every Raindrop Lights Up Where It Lands ✨',15,''),
('C','S14','Rooftop view over a foggy skyline, red beacons pulsing','Rooftop Rain Over a Foggy City 🌫️',15,''),
('B','S15','Bamboo grove, rain and slow sway','Bamboo Grove Rain 🎋 Soft and Steady',45,''),
('A','S16','Library alcove, green lamp, tall rain-streaked window','Rainy Night in an Old Library 📚',45,''),
('D','S17','Rain falling on a still desert lake under stars','Rain in a Desert Under the Stars 🌌',15,''),
('C','S18','Canal bridge, lamp reflections stretching in the rain','Canal Bridge at Night, Gentle Rain 🌉',15,''),
('B','S19','Mountain cabin porch, valley disappearing into cloud','Cabin Porch, Heavy Rain, Thunder Far Away ⛰️',45,''),
('A','S20','Kitchen window at 5 am, kettle steam, blue light','5 AM Kitchen, Rain Outside ☕',15,''),
('D','S21','Best-performing concept so far, new time of day','(Chosen from week 1–3 results)',15,'')]
L=[('A','L01','Candle window, 1 hour','Rain on a Candlelit Window | 1 Hour of Rain Sounds for Sleeping','1 h','window'),
('B','L02','Misty pine lake, 1 hour','Gentle Rain on a Misty Lake | 1 Hour Relaxing Rain Sounds','1 h','lake'),
('C','L03','Neon street, 3 hours','Rainy Neon Street at Night | 3 Hours of Rain for Sleep and Study','3 h',''),
('A','L04','Attic skylight, 3 hours','Heavy Rain on an Attic Skylight | 3 Hours Rain Sounds for Sleeping','3 h',''),
('B','L05','Tent in forest, 3 hours','Heavy Rain on a Tent in the Forest | 3 Hours','3 h',''),
('A','L06','Fades to black after 10 min, 3 hours','Rain Sounds Black Screen | 3 Hours, Screen Goes Dark After 10 Minutes','3 h',''),
('C','L07','Library study session, 30 min','Rainy Library Study Session | 30 Minutes','30 min',''),
('B','L08','Cabin porch with thunder, 3 hours','Heavy Rain and Distant Thunder from a Cabin Porch | 3 Hours','3 h',''),
('D','L09','Best long-form concept so far, new version','(Chosen from week 1–3 results)','3 h','')]
cat=dict(A='Rainy interiors',B='Rain in nature',C='Rainy cities',D='Experimental'); rows=[]; d=D.date(2026,12,27); s=iter(S); l=iter(L); n=0
for i in range(30):
    dd=d+D.timedelta(i); lg=dd.weekday() in (6,2); x=next(l if lg else s)
    slot='21:00' if lg else ('20:00' if n%2==0 else '02:00 (next day)'); n+=not lg
    rows.append(dict(day=i+1,date=str(dd),weekday=dd.strftime('%a'),time_dubai=slot,format='Long' if lg else 'Short',id=x[1],category=cat[x[0]],concept=x[2],title=x[3],length=x[4] if lg else f'{x[4]} s',scene=x[5]))
w=csv.DictWriter(open('docs/calendar.csv','w',encoding='utf-8-sig'),rows[0]); w.writeheader(); w.writerows(rows); json.dump(rows,open('docs/calendar.json','w'),ensure_ascii=False)
from collections import Counter; print(len(rows),Counter(r['format'] for r in rows),Counter(r['category'] for r in rows),rows[-1]['date'])
