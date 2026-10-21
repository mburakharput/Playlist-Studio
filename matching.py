import re
def norm(s):
 s=(s or "").casefold().replace("&"," ve ").translate(str.maketrans("çğıöşüâîû","cgiosuaiu")); return re.sub(r"[^a-z0-9]+"," ",s).strip()
def sim(a,b):
 import difflib; return difflib.SequenceMatcher(None,norm(a),norm(b)).ratio()

def title_key(title):
 # Ignore mastering metadata, but retain live/remix/medley/part information.
 title=re.sub(r"\s*[\(\[][^\)\]]*\bremaster(?:ed)?\b[^\)\]]*[\)\]]", "",title or "",flags=re.I)
 title=re.sub(r"\s*[-–—]\s*(?:\d{4}\s+)?remaster(?:ed)?(?:\s+\d{4})?\s*$", "",title,flags=re.I)
 return norm(title)

def match_quality(artist,title,track):
 if not track or track.get("type","track")!="track" or not str(track.get("uri","")).startswith("spotify:track:"):return None
 wanted=norm(artist);target=title_key(title);found=title_key(track.get("name",""))
 if not wanted or not target or not found:return None
 names=[norm(a.get("name","")) for a in track.get("artists",[]) if a]
 artist_score=max((sim(wanted,a) for a in names),default=0)
 # Separate credited artists: extra collaborators do not lower an exact match.
 exact_artist=wanted in names
 if not exact_artist and artist_score<.90:return None
 title_score=sim(target,found)
 if target==found:
  title_score=1
 else:
  left=set(target.split());right=set(found.split());shared=left & right
  # Short unrelated names and medleys with an incidental shared word are rejected.
  prefix=(target.startswith(found+" ") or found.startswith(target+" "))
  coverage=len(shared)/max(len(left),len(right))
  if prefix and min(len(target),len(found))>=6 and title_score>=.55:
   title_score=max(title_score,.80)
  elif title_score<.86 or coverage<.5:return None
 strong=exact_artist and target==found
 return (.65*title_score+.35*artist_score,strong)

def best_match(artist,title,candidates):
 accepted=[]
 for track in candidates:
  quality=match_quality(artist,title,track)
  if quality:accepted.append((track,quality[0],quality[1]))
 return max(accepted,key=lambda x:(x[2],x[1]),default=None)

