"""Explainable proposals from available audio metadata; never guess missing data.

No audio is downloaded, and no Spotify content is sent to an AI model.
All playlist mutations are confined to the separate accept_group action.
"""
import math
import time
import uuid
import urllib.parse
from library import unique, valid_uri, artists
from matching import norm
from spotify import SpotifyError

PRESETS={
    'Dengeli':{'moving_energy':.60,'moving_tempo':108,'slow_energy':.42,'slow_tempo':105},
    'Belirgin ayrım':{'moving_energy':.72,'moving_tempo':115,'slow_energy':.33,'slow_tempo':95},
}


def number(value,low,high):
    if isinstance(value,bool):return None
    try:value=float(value)
    except (ValueError,TypeError):return None
    return value if math.isfinite(value) and low<=value<=high else None


def classify(features,preset='Dengeli'):
    p=PRESETS[preset]
    features=features or {}
    tempo=number(features.get('tempo'),1,350)
    energy=number(features.get('energy'),0,1)
    dance=number(features.get('danceability'),0,1)
    if tempo is None or energy is None:
        return {'category':'Belirsiz','reason':'Geçerli tempo ve enerji verisi yok.','strength':'Veri yok'}
    values='%.0f BPM · enerji %.2f'%(tempo,energy)
    # A fast BPM alone must never turn a low-energy recording into dance music.
    if energy<=.22 or (energy<=p['slow_energy'] and tempo<=p['slow_tempo']):
        return {'category':'Slow','reason':values+' · düşük yoğunluk','strength':'Öneri'}
    if energy>=p['moving_energy'] and (tempo>=p['moving_tempo'] or dance is not None and dance>=.65):
        return {'category':'Hareketli','reason':values+' · yüksek yoğunluk ve ritim','strength':'Öneri'}
    return {'category':'Arada','reason':values+' · kesin ayrım için inceleyin','strength':'Kontrol et'}


def name_category(name):
    words=set(norm(name).split())
    moving=bool(words & {'hareketli','enerjik','dance','party','dans','workout'})
    slow=bool(words & {'slow','sakin','chill','ballad','ballads','dinlenme'})
    if moving==slow:return None
    return 'Hareketli' if moving else 'Slow'


class Organizer:
    def __init__(self,library):
        self.lib=library;self.store=library.store;self.api=library.api

    def proposal(self,track,features,preset,unavailable=''):
        label=self.lib.label(track['uri'])
        if label.get('category','Belirsiz')!='Belirsiz' and label.get('source','manual')=='manual':
            return {'track':track,'category':label['category'],'reason':'Önceden kaydettiğiniz kişisel tercihiniz','strength':'Sizin seçiminiz','manual':True}
        result=classify(features,preset)
        if result['category']=='Belirsiz' and unavailable:result['reason']=unavailable
        return {'track':track,**result,'manual':False}

    def scan(self,pid,preset='Dengeli',progress=lambda *args:None):
        if preset not in PRESETS:raise ValueError('Geçersiz ayrım ayarı.')
        report={'id':uuid.uuid4().hex,'source':pid,'preset':preset,'name':'Otomatik ayrım','rows':[],'status':'Taranıyor','notice':'','account':self.store.account}
        self.store.put('organizer-report',report['id'],report)
        try:
            tracks=unique(self.api.tracks(pid));report['total']=len(tracks)
            self.store.put('tracks',pid,tracks)
            blocked=False
            for i in range(0,len(tracks),100):
                self.api.control.check();batch=tracks[i:i+100];features={};missing=[]
                for track in batch:
                    saved=self.store.get('audio-feature',track['uri'],{})
                    if saved.get('expires_at',0)>time.time():features[track['uri']]=saved
                    else:
                        label=self.lib.label(track['uri'])
                        if label.get('category','Belirsiz')=='Belirsiz' or label.get('source','manual')!='manual':missing.append(track)
                if missing and not blocked:
                    try:
                        ids=','.join(t['uri'].split(':')[-1] for t in missing)
                        data=self.api.request('/audio-features?'+urllib.parse.urlencode({'ids':ids}))
                        requested={t['uri'] for t in missing}
                        for item in data.get('audio_features') or []:
                            if not isinstance(item,dict):continue
                            uri=item.get('uri') or 'spotify:track:'+str(item.get('id',''))
                            if uri not in requested:continue
                            value={key:item.get(key) for key in ('tempo','energy','danceability')}
                            value['expires_at']=time.time()+86400
                            features[uri]=value;self.store.put('audio-feature',uri,value)
                    except SpotifyError as exc:
                        if exc.status not in (403,404,410):raise
                        blocked=True
                        report['notice']='Spotify bu uygulamaya tempo/enerji verisi sağlamıyor. Otomatik ayrım yapılamayan parçalar Belirsiz bırakıldı; kişisel etiketleriniz korundu.'
                for track in batch:
                    report['rows'].append(self.proposal(track,features.get(track['uri']),preset,report['notice']))
                self.store.put('organizer-report',report['id'],report);progress(len(report['rows']),len(tracks))
            report['status']='Tamamlandı';return report
        except Exception:
            report['status']='Durdu; tamamlanan sonuçlar korundu';raise
        finally:self.store.put('organizer-report',report['id'],report)

    def recommendations(self,report,category,playlists):
        if report.get('account')!=self.store.account:raise ValueError('Bu tarama başka hesaba ait.')
        group=[r['track'] for r in report['rows'] if r['category']==category]
        if not group:return []
        source_artists={norm(a.get('name','')) for t in group for a in t.get('artists',[]) if a}
        result=[]
        for playlist in playlists:
            pid=playlist['id']
            if pid==report['source']:continue
            owner=(playlist.get('owner') or {}).get('id')
            user_id=getattr(self.api,'user_id',None)
            if owner and user_id and owner!=user_id and not playlist.get('collaborative'):continue
            expected=self.lib.expected(pid)
            if expected not in ('Belirsiz',category):continue
            score=0;reasons=[]
            if expected==category:score=100;reasons.append('Kaydettiğiniz playlist kategorisi')
            guessed=name_category(playlist.get('name',''))
            if guessed==category:score=max(score,55);reasons.append('Playlist adındaki kategori ipucu')
            cached=self.store.get('tracks',pid,[])
            labels=[self.lib.label(t.get('uri','')).get('category','Belirsiz') for t in cached]
            known=[c for c in labels if c in ('Hareketli','Slow')]
            if len(known)>=3:
                purity=known.count(category)/len(known)
                if purity<.6:continue
                if purity>=.8:score=max(score,85);reasons.append('Önceden etiketlenmiş parçalardaki uyum')
            if not score:continue
            target_artists={norm(a.get('name','')) for t in cached for a in t.get('artists',[]) if a}
            if source_artists & target_artists:score+=10;reasons.append('Ortak sanatçılar')
            result.append({'playlist':playlist,'score':score,'reason':' · '.join(reasons)})
        return sorted(result,key=lambda r:(-r['score'],r['playlist'].get('name','').casefold()))

    def save_labels(self,report,rows):
        if report.get('account')!=self.store.account:raise ValueError('Tarama hesabı değişti.')
        count=0
        for row in rows:
            uri=row['track']['uri'];category=row['category']
            if category not in ('Hareketli','Slow','Arada'):continue
            previous=self.lib.label(uri)
            if previous.get('source','manual')=='manual' and previous.get('category','Belirsiz')!='Belirsiz':
                if previous['category']==category:continue
                if not row.get('manual'):raise ValueError('Kişisel etiketiniz taramadan sonra değişti. Yeniden tarayın.')
            previous.update(category=category,source='manual' if row.get('manual') else 'auto',classification_reason=row['reason'])
            self.store.put('label',uri,previous);count+=1
        return count

    def accept_group(self,report,category,target=None,new_name=None,move=False):
        rows=[r for r in report['rows'] if r['category']==category]
        if category not in ('Hareketli','Slow','Arada') or not rows:raise ValueError('Aktarılacak sınıflandırılmış parça yok.')
        if bool(target)==bool(new_name):raise ValueError('Mevcut hedef veya yeni liste adı seçin.')
        if new_name and not new_name.strip():raise ValueError('Yeni liste adı boş olamaz.')
        if target==report['source']:raise ValueError('Kaynak ve hedef aynı olamaz.')
        self.save_labels(report,rows)
        if new_name:
            created=self.api.create(new_name.strip(),category+' · Playlist Studio ile onaylanan ayrım')
            target=created['id'];self.store.put('playlist-meta',target,{'category':category})
        result=self.lib.transfer(report['source'],target,[r['track'] for r in rows],move)
        report.setdefault('applied',[]).append({'category':category,'target':target,'move':move,'operation':result['id']})
        self.store.put('organizer-report',report['id'],report)
        return result
